# Venue Compatibility

Reference. Every venue this platform can reach through an API, set beside the
asset classes it serves, the shape its orders take, and whether an accumulation
bot can trade on it unchanged.

A scrum sells the excess above a dollar target. That excess is an arbitrary
fraction of the held asset, so one question decides each venue: does the
fraction survive the venue's own size rule.

The index is [README.md](README.md). The connectors behind the crypto path are
described in [13-live-evidence.md](13-live-evidence.md), the screen that adds a
venue is in [08-tabs/settings.md](../manual/08-tabs/settings.md), and the per-class
fractional reading the simulator works from is in
[08-tabs/simulator.md](../manual/08-tabs/simulator.md#which-markets-a-run-can-walk).

No venue was contacted to write this page. Every venue fact below was read from
the publisher's own page outside this repository and handed to the page on
2026-09-24. Every tree fact carries its file and line.

This page is the venue level on its own. The three nested levels an operator
walks — the sector he presses, the venues that sector reaches, and the products
each venue serves under it — are in
[16-sector-exchange-product-tree.md](16-sector-exchange-product-tree.md). That
page also marks which of the venues listed here this platform has actually
reached, and which are research rather than connections.

## What a scrum asks of a venue

A scrum computes a size and submits it. Two steps stand between that size and
the venue: one truncates it to the venue's decimal places and refuses a size
under the venue's minimum, and one rounds it again inside the crypto connector.

OVERTAKEN, and the sentence above is kept as written. Three steps stand between
that size and the venue. The order gate floors the size onto the venue's own
published `amount_increment`, it refuses a size that steps under the venue's
`min_amount` or that floors to nothing, and the crypto connector rounds the
result again. The flooring runs through `sized_order`, the one function the
Simulator and the Paper Trader size with.

```python
# src/trading/bot_container.py, in guarded_place_order, at the sized_order call
        _sized = sized_order(
            _amt, unit_rule(CLASS_CRYPTO, self.config.exchange_id), _rules
        )

# src/trading/bot_container.py, in guarded_place_order, at the floored-size test
        if 0.0 < _sized.units < _amt:

# src/exchange/ccxt_connector.py, in place_order
        amount = self._ex.amount_to_precision(symbol, amount)
```

Two citations in the block below quote lines
`src/trading/bot_container.py` no longer holds at any line:
`if _min_amount > 0 and _below_min:` and the docstring naming
`(min_amount, min_cost, amount_precision)`. The block above carries the lines the
file holds today.

```python
# src/trading/scrumming/execution.py, in _execute_sell
                amount=amount,

# src/trading/bot_container.py, in guarded_place_order, at the minimum refusal
        if _min_amount > 0 and _below_min:

# src/exchange/ccxt_connector.py, in place_order, at the same rounding call
        amount = self._ex.amount_to_precision(symbol, amount)
```

The minimum and the decimal places come off the market record the connector
reads, held per symbol. A lookup that fails gives no minimum and eight decimal
places, so the refusal stands down.

```python
# src/trading/bot_container.py, in _get_market_rules
        """Return ``(min_amount, min_cost, amount_precision)`` for
        ``symbol``, cached; ``(0.0, 0.0, 8)`` on any lookup failure."""
```

The broker path carries neither step. It names the size `quantity` and sends it
unchanged.

```python
# src/stocks/broker_base.py, in place_order
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float,

# src/stocks/alpaca_connector.py, in place_order
            "qty": str(quantity),
```

Nothing in the running program builds that path. Outside its own module and the
stock window's own files, the broker connector is named once, in a docstring.

```python
# src/simulator/portfolios.py, in STOCKS_VENUE
"""The ``SUPPORTED_BROKERS`` key of the one broker connector, ``AlpacaConnector``."""
```

## The venues and the classes they serve

+Exchange offers twenty-three venues across the six sectors. With nothing
recorded, the Crypto sector lists 20: the sixteen ccxt ids, Robinhood's own
connector, and Alpaca, IBKR and Webull. tastytrade is not listed under Crypto.
Its own Orders page reads "Cryptocurrency trading is currently disabled through
the API." One venue has ever traded.

Code: `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES`; `src/stocks/tastytrade_connector.py, in TastytradeConnector.SECTORS_SERVED`

The equity venue list holds nine ids for eight firms, and one of those firms, TD
Ameritrade, has no API to reach.

| Venue | Classes served | Reachable from the United States | Credential shape | Source |
| ----- | -------------- | -------------------------------- | ---------------- | ------ |
| coinbase | crypto spot; US futures products over the same API | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES`; Coinbase developer documentation, Advanced Trade US derivatives |
| kraken | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| gateio | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| mexc | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| bitfinex | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| gemini | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| bitstamp | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| cryptocom | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
| kucoin | crypto spot | no refusal recorded, 2026-08-28 | key, secret and passphrase | `src/exchange/ccxt_connector.py, in PASSPHRASE_EXCHANGES` |
| okx | crypto spot | no refusal recorded, 2026-08-28 | key, secret and passphrase | `src/exchange/ccxt_connector.py, in PASSPHRASE_EXCHANGES` |
| bitget | crypto spot | no refusal recorded, 2026-08-28 | key, secret and passphrase | `src/exchange/ccxt_connector.py, in PASSPHRASE_EXCHANGES` |
| binance | crypto spot | no, public endpoints refused a US address, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in US_IP_BLOCKED_EXCHANGES` |
| bybit | crypto spot | no, public endpoints refused a US address, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in US_IP_BLOCKED_EXCHANGES` |
| poloniex | crypto spot | no, the terms refuse a US account, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in US_ACCOUNT_RESTRICTED_EXCHANGES` |
| huobi | crypto spot | no, the terms refuse a US account, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in US_ACCOUNT_RESTRICTED_EXCHANGES` |
| Alpaca | equities and exchange-traded funds, which is every commodity row this tree carries | yes, US broker | key and secret | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Alpaca fractional trading documentation, read 2026-09-24 |
| Interactive Brokers | equities, funds, futures and 100 or more currency pairs | yes, US broker | a TWS session, shape not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Interactive Brokers TWS API documentation, read 2026-09-24 |
| Schwab | equities and options, individual accounts | yes, US broker | issued on the Schwab developer portal, shape not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Schwab Trader API developer portal, read 2026-09-24 |
| tastytrade | equities, options and futures through one API; its own Orders page reads "Cryptocurrency trading is currently disabled through the API.", read 2026-12-24 | yes, US broker | not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; tastytrade API documentation, read 2026-09-24 |
| E\*TRADE | equities | yes, US broker | not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; E\*TRADE developer documentation, read 2026-09-24 |
| Webull | equities | yes, US broker | not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; the fractional-support table TradersPost publishes for the brokers it connects, read 2026-09-24 |
| TD Ameritrade | none reachable | no, the API was discontinued on 10 May 2024 and registrations did not carry over | none | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Charles Schwab notice of the discontinuation, read 2026-09-24 |
| Fidelity | none reachable | no retail trading API is published | none | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Fidelity, read 2026-09-24 |
| OANDA | forex | yes, CFTC-registered and NFA-regulated | a v20 REST token, shape not stated by the pages read | OANDA v20 REST API documentation, read 2026-09-24 |
| FOREX.com | forex | yes, CFTC-registered and NFA-regulated | not stated by the pages read | FOREX.com, a StoneX brand, read 2026-09-24 |
| tastyfx | forex | yes, CFTC-registered and NFA-regulated | not stated by the pages read | tastyfx, the US brand of IG, read 2026-09-24 |
| Tradovate | commodity and index futures | yes, US broker | not stated by the pages read | Tradovate, read 2026-09-24 |
| NinjaTrader | commodity and index futures, with direct access to CME Group, Eurex, ICE and Coinbase Derivatives | yes, US broker | not stated by the pages read | NinjaTrader Clearing, read 2026-09-24 |

Two things in the table come from the tree rather than from a venue. The nine
equity ids name eight firms, because one firm carries two.

```python
# src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES
EQUITY_VENUES = frozenset(
    {
        "alpaca",
        "ibkr",
        "schwab",
        "tdameritrade",
        "webull",
        "tastytrade",
        "fidelity",
        "etrade",
        "interactivebrokers",
    }
)
```

OVERTAKEN, and the code block above is kept as written. `EQUITY_VENUES` no longer
names `fidelity`, and Fidelity is not offered on any tab. The section headed Not
offered on any tab, under Fidelity below, says why.

Every commodity row this tree carries is a US-listed fund share, so an equity
broker serves that class. The four spot metal rows name no venue at all, and
the fund rows name a price source rather than a place to send an order.

```
src/trading/ata_asset_maps.py, in METALS_SPOT       gold, silver, platinum and palladium,
                                                    each a spot listing quoted in dollars,
                                                    with no venue
src/trading/ata_asset_maps.py, in METALS_PHYSICAL   GLD, SLV, PPLT and PALL, each a fund
                                                    share quoted in dollars, with Yahoo as
                                                    its price source
```

OVERTAKEN, and the table and the sentences above are kept as written. The
Classes served column reads "crypto spot" for fourteen of the fifteen crypto
venues. Thirteen of those fourteen also offer a product in a second sector, and
`asset_class_surface.venue_classes` now answers it. The readings are the
venue-and-sector readiness matrix in
[../audits/2026-10-07_venue_sector_readiness_matrix/REPORT.md](../audits/2026-10-07_venue_sector_readiness_matrix/REPORT.md).

| Venue | Sectors `venue_classes` answers |
| ----- | ------------------------------- |
| coinbase | crypto, stocks, commodities, forex, indices, futures_perps |
| kraken | crypto, stocks, commodities, forex, indices, futures_perps |
| okx | crypto, stocks, commodities, indices, futures_perps |
| bitget | crypto, stocks, commodities, indices, futures_perps |
| bitfinex | crypto, commodities, indices, futures_perps |
| binance | crypto, stocks, commodities, forex, indices, futures_perps |
| kucoin | crypto, stocks, commodities, futures_perps |
| gemini | crypto, commodities, forex, futures_perps |
| gateio | crypto, stocks, commodities, forex, indices, futures_perps |
| bitstamp | crypto, commodities, forex |
| cryptocom | crypto, stocks, futures_perps |
| mexc | crypto, stocks, futures_perps |
| bybit | crypto, futures_perps |
| huobi | crypto, stocks |
| poloniex | crypto |

Poloniex is the one venue that stays in crypto alone. Its own offering outside
crypto was not fetched, so it waits on the confirmation step.

Every broker but three gains a sector as well. A broker reaches a commodity and
an index as a fund share, which sizes like a share.

| Broker | Sectors `venue_classes` answers |
| ------ | ------------------------------- |
| ibkr | crypto, stocks, commodities, forex, indices, futures_perps |
| schwab | crypto, stocks, commodities, indices, futures_perps |
| tastytrade | crypto, stocks, commodities, indices, futures_perps |
| webull | crypto, stocks, commodities, indices, futures_perps |
| alpaca | crypto, stocks, commodities, indices |
| etrade | stocks, commodities, indices |
| fidelity | stocks |
| interactivebrokers | stocks |
| tdameritrade | stocks |

Fidelity holds stocks alone because its host refused every request, the control
included. The other two ids are the rows the issue names as wrong: one is a
second id for a firm already named, and the other names a firm whose developer
host has no DNS record.

OVERTAKEN, and both tables and the paragraph above are kept as written. A venue is
now listed only under a sector where it trades a market. Read in one running
process with nothing recorded:

| Venue | Sectors `venue_classes` answers |
| ----- | ------------------------------- |
| alpaca | crypto, stocks, commodities, indices |
| binance | crypto, stocks, commodities, forex, indices, futures_perps |
| bitfinex | crypto, commodities, forex, indices, futures_perps |
| bitget | crypto, stocks, commodities, futures_perps |
| bitstamp | crypto, commodities, forex, indices, futures_perps |
| bybit | crypto, futures_perps |
| coinbase | crypto, stocks, commodities, forex, indices, futures_perps |
| cryptocom | crypto, stocks, commodities, forex, indices, futures_perps |
| etrade | stocks, commodities, indices |
| fidelity | none, not offered on any tab |
| gateio | crypto, stocks, commodities, forex, indices, futures_perps |
| gemini | crypto, commodities, forex, futures_perps |
| huobi | crypto |
| ibkr | crypto, stocks, commodities, forex, indices, futures_perps |
| interactivebrokers | none |
| kraken | crypto, stocks, commodities, forex, indices, futures_perps |
| kucoin | crypto, stocks, commodities, forex, futures_perps |
| mexc | crypto, stocks, commodities, forex, indices, futures_perps |
| okx | crypto, stocks, commodities, futures_perps |
| okxus | crypto, stocks, commodities |
| poloniex | crypto |
| robinhood | crypto, stocks, commodities, forex, indices |
| schwab | stocks, commodities, forex, indices, futures_perps |
| tastytrade | stocks, commodities, forex, indices, futures_perps |
| tdameritrade | none |
| webull | crypto, stocks, commodities, forex, indices, futures_perps |

The reason for each cell that left sits in
[16-sector-exchange-product-tree.md](16-sector-exchange-product-tree.md), under
Exchange.

### Coinbase serves three of the four classes

OVERTAKEN, and the Coinbase row above is kept as written. Its classes read
"crypto spot; US futures products over the same API". The same Advanced Trade
products endpoint also answers stocks, and it labels part of its futures list
with a commodity underlying, so Coinbase is listed under Crypto, Stock and
Commodities.

The endpoint takes a product type. Asked on 4 October 2026 with no credential
and no private route, it answered these counts.

```
product_type asked                       products answered
  (omitted)                              921, every one SPOT
  SPOT                                   921
  FUTURE                                 100, the dated contracts
  FUTURE, expiry type PERPETUAL          131
  EQUITY                                 1000
  OPTION_GROUP                           0
  FUTURE_GROUP                           0
  FOREX                                  refused, not a valid value
  COMMODITY                              refused, not a valid value
```

**There is no forex on this endpoint.** The venue refuses the word, and none of
the types it accepts answers a currency pair. Forex stays a sector with no
connected venue, and the three forex firms in the table above remain
unconnected.

**The equity list is capped and it is not stable.** One call answers at most
1,000 rows, a second page repeats the first, and two calls an instant apart
share only about a fifth of their rows. One market load records the 1,000 the
venue served that call.

**The commodity contracts are named by the venue, not by a table here.** Each
futures product carries its own asset-type label, and three of those labels name
a commodity family: metals, energy and commodities. Twenty-one products carried
one on 4 October 2026 — gold, silver, copper, platinum, natural gas and oil.

```python
# src/exchange/ccxt_connector.py
COMMODITY_FUTURES_ASSET_TYPES: frozenset = frozenset(
    {
        "FUTURES_ASSET_TYPE_COMMODITIES",
        "FUTURES_ASSET_TYPE_ENERGY",
        "FUTURES_ASSET_TYPE_METALS",
    }
)
```

**A stock whose ticker is already a crypto pair is not recorded.** Fifteen of
one equity call's thousand rows named a symbol the crypto list already held,
a crypto pair against a dollar stablecoin among them. The crypto market keeps the symbol and the equity is
left out, so no crypto market can be replaced by a stock.

| what the recording holds for Coinbase | before | after |
| ------------------------------------- | ------ | ----- |
| rows in all | 1,144 | about 2,135 |
| crypto | 1,144 | 1,123 |
| commodities | 0 | 21 |
| stocks | 0 | about 990 |
| forex | 0 | 0 |

The crypto and commodity counts are fixed. The stock count moves with the slice
the venue serves and with how many of its tickers a crypto pair already holds:
two loads minutes apart recorded 987 and 993.

The 1,144 crypto and commodity rows are the same symbols as before, carrying
the same increments, minimums and ticks. An equity row carries the four figures
an order needs, read from the venue's own product record.

```
ZBH in a dollar stablecoin     stock   amount increment 1e-05   minimum 1e-05   tick 0.01
a crypto asset in dollars      crypto  amount increment 1e-08   minimum 1e-08   tick 0.01
```

## What the platform reads from each venue

This section sets every call the platform makes against each of the 23 venues.
ccxt 4.5.97 declares each ccxt venue's capabilities for its id, and each
hand-written connector calls its own venue's paths.

Every venue answers the core calls through its own connector. The core calls
are the market load, one market's price, the order book and the balances. They
also hold an order sent, cancelled or read back, the open orders and the fills.
The market rules and the order types a venue declares complete them.

Schwab's connector refuses every order until it reads Schwab's order body. By
the connector's reading, Robinhood takes no immediate-or-cancel order and
publishes no fill path.

```
src/exchange/ccxt_connector.py, in CCXTConnector              the 16 ccxt venue ids
src/exchange/robinhood_connector.py, in RobinhoodCryptoConnector   Robinhood's crypto markets
src/stocks/broker_exchange.py, in BrokerExchange              each class BROKER_CONNECTORS names
src/stocks/schwab_connector.py, in SchwabConnector.place_order     raises ORDER_BODY_UNPUBLISHED
```

### Where the platform reads Coinbase for every venue

Some paths read Coinbase, or take Coinbase's figures and wording, whatever
venue a bot names.

| What | Where | What every other venue gets |
| --- | --- | --- |
| Position figures: cost basis, average entry, unrealized P/L | `src/exchange/ccxt_connector.py, in CCXTConnector.get_spot_positions` | none on the other ccxt venues, since ccxt declares the portfolio breakdown on Coinbase alone; each broker answers from its own positions route through `src/stocks/broker_exchange.py, in BrokerExchange.get_spot_positions` |
| The fee where a bot names none | `src/trading/otd_math.py, in DEFAULT_TRADING_FEE_PCT` | Coinbase Advanced Trade's taker maximum |
| The pace of the fill scan and of Scan All | `src/core/trade_historian.py, in PUBLISHED_FILLS_RPS` and `src/trading/ata_spm.py, in EXCHANGE_PACE_S` | Coinbase's published limits |

Coinbase documents no P/L figure for a period. Robinhood publishes no candle
path, so a Robinhood bot's candles come from the minute record of Robinhood's
own best price, and no Coinbase candle stands in
(`src/exchange/price_minutes.py, in PriceMinutes`).

The Paper Trader reads each paper bot's own venue: Coinbase's public endpoints,
a ccxt instance of the venue id that holds no key, or the connector the window
holds signed in for Robinhood or a broker. A venue that publishes no candle read
is asked for none, and no other venue's candle stands in.

```
src/exchange/public_market.py, in public_market      the reader of one venue's public market
src/exchange/public_market.py, in ConnectorMarket    Robinhood's and each broker's reads through the signed-in connector
```

The Simulator's back test, its Portfolio Battery and the Stone Tablet catch-up
read each bot's own venue through the same readers. Each venue has one candle
adapter. A size the venue does not document is refused before any request, and
a venue with no candle reader answers a refusal that names it.

```
src/trading/stone_tablets/fetcher.py, in adapter_builder      the candle adapter of one venue id
src/simulator/read_only_connector.py, in ReadOnlyConnector    the Simulator's reads of each venue, reported call by call
```

Where nothing names a venue, the platform answers no venue. The venue page names
none and asks the fleet for no bot. The bot wizard's checks say that no venue is
named and read no venue's rules, and Finish refuses. The live bot window opens
with no venue picked, and START refuses until one is picked.

```
src/gui/main_tabs/exchange_tab_surface.py, in requested_venue           the venue a page request names, empty where it names none
src/gui/main_tabs/bot_wizard_surface.py, in unnamed_venue_reason        the line each wizard check answers where no venue is picked
src/gui/main_tabs/live_bot_window_surface.py, in SELECT_EXCHANGE_TEXT   the warning START raises with no venue picked
```

A chart reads its bot's own venue at the size picked, through the shared data
pool its bots read, and a broker's chart through the same `BrokerExchange`. No
other source and no stored set of another size stands in. Where no candle is
drawn, the chart names the venue and the cause.

```
src/exchange/chart_data.py, in ChartDataFetcher.fetch    the one chart read
src/exchange/timeframes.py, in refuse_unserved           a size outside the venue's record, refused before any request
```

### The market fields and the price read each venue publishes

A market carries four fields from the venue's own market record: the step a
cash amount moves by, the session, the clearing venue and the view-only mark.
Each one is read under the key that venue's own record uses. A venue that
publishes a field under no key reads it absent, and an absent field refuses
nothing.

| venue | the step a cash amount moves by | the session | the clearing venue | the view-only mark |
| --- | --- | --- | --- | --- |
| coinbase | `quote_increment` | `fcm_trading_session_details` | `product_venue` | `view_only` |
| kraken | `cost_decimals`, in decimal places | none | `execution_venue` | none |
| binance | none | `extendedSession` and `overnightSupported`, on a tokenised-equity row | none | none |
| bybit | `quotePrecision`, under `lotSizeFilter` | none | none | none |
| huobi | `value-precision`, in decimal places | none | none | none |
| poloniex | `amountScale`, under `symbolTradeLimit`, in decimal places | none | none | none |
| kucoin | `quoteIncrement` | none | none | none |
| the other nine ccxt venues | none | none | none | none |

```
src/exchange/ccxt_connector.py, in MARKET_RECORD_KEYS   each venue's own keys
src/exchange/ccxt_connector.py, in market_rules         reads them for the market's own venue
```

The shared price read names the fleet's markets on each venue whose own ticker
page documents one read of several markets: Coinbase, Binance and Bitfinex. Each
read takes that page's form. Every other venue answers one read of every market.

| venue | the parameter | its form | most markets in one read |
| --- | --- | --- | --- |
| coinbase | `product_ids` | the parameter once for each market | as many as fit 8,000 characters |
| binance | `symbols` | one JSON list | 100 |
| bitfinex | `symbols` | one list joined by commas | as many as fit 8,000 characters |

```
src/exchange/ccxt_connector.py, in NAMED_TICKERS   each venue's documented form
```

### Candle sizes Coinbase documents

Coinbase's Get Product Candles page lists nine granularities, `FOUR_HOUR` among
them, and at most 350 candles a request. The pickers offer all nine, and the
ccxt Coinbase instance sends `FOUR_HOUR` for a 4h read.

```
src/exchange/timeframes.py, in VENUE_CANDLE_WORDS     nine Coinbase sizes, 4h read as FOUR_HOUR
src/exchange/ccxt_connector.py, in apply_candle_words  the ccxt Coinbase instance takes those words
src/exchange/public_market.py, in CoinbaseMarket      the Paper Trader's Coinbase reader takes those words
```

The record agrees with ccxt's declared sizes on the other fifteen ccxt venue
ids. Alpaca, IBKR and Webull hold their own words in it, and E*TRADE, Schwab and
tastytrade hold an empty record. Robinhood's row holds the ten sizes its minute
record builds, 1m to 1d, so a stored 1w snaps to 1d.

IBKR's words are the bar sizes its Historical Market Data pages document,
30min, 2h and 4h among them. Each read asks the shortest period of that page's
Step Size table that permits the bar and holds the bars asked, and reads each
bar's `t` as epoch milliseconds above `EPOCH_MS_FLOOR`, else epoch seconds.

```
src/stocks/ibkr_connector.py, in HISTORY_STEP_SIZES   the page's Step Size table
src/stocks/ibkr_connector.py, in history_period       the period each bar asks
src/stocks/ibkr_connector.py, in bar_moment           a bar's t as the moment the broker wing reads
```

## How an order names its size

A venue names an order's size in one of three ways: units of the base asset, a
share count, or a whole contract. The smallest step and the minimum are the two
figures that decide whether a scrum can run.

| Venue | How the size is named | Smallest step | Minimum | Source |
| ----- | --------------------- | ------------- | ------- | ------ |
| coinbase, spot | units of the base currency | the product's own increment field | the product's own minimum size field | Coinbase Create a new order and Get Product, read 2026-09-17 |
| coinbase, US futures | not stated by the pages read | not stated by the pages read | not stated by the pages read | Coinbase developer documentation, Advanced Trade US derivatives, read 2026-09-24 |
| the other fourteen crypto venues | units of the base currency | published per product by each venue, not stated by the pages read | published per product by each venue, not stated by the pages read | each venue's own product record |
| Alpaca | either a share quantity or a dollar amount, never both in one order | nine decimal places of a share | $1.00 on a buy | Alpaca fractional trading documentation, read 2026-09-24 |
| Interactive Brokers | a share or contract quantity | not stated by the pages read; a minimum price increment is published per contract | not stated by the pages read; an oversized order is refused with error 201 | Interactive Brokers TWS API order limitations and minimum increment pages, read 2026-09-24 |
| Schwab | not stated by the pages read | not stated by the pages read | not stated by the pages read | Schwab Trader API developer portal, read 2026-09-24 |
| tastytrade | not stated by the pages read | not stated by the pages read | not stated by the pages read | tastytrade API documentation, read 2026-09-24 |
| E\*TRADE | not stated by the pages read | not stated by the pages read | not stated by the pages read | E\*TRADE developer documentation, read 2026-09-24 |
| Webull | a share quantity | two decimal places of a share | not stated by the pages read | the fractional-support table TradersPost publishes for the brokers it connects, read 2026-09-24 |
| OANDA | units of the base currency | one unit, in place of a thousand-unit micro lot | one unit | OANDA v20 REST API documentation, read 2026-09-24 |
| FOREX.com, tastyfx | not stated by the pages read | not stated by the pages read | not stated by the pages read | each firm's own documentation, read 2026-09-24 |
| Tradovate, NinjaTrader | whole contracts | the contract specification of the product, not stated by the pages read | the contract specification of the product, not stated by the pages read | each product's contract specification |

A cell reading "not stated by the pages read" is a gap, not a zero. What closes
each one is named beside it: the venue's product record for a crypto step, the
firm's order specification page for a broker, and the exchange's contract
specification for a futures product.

## Whether a scrum's excess survives the size rule

A scrum's excess is an arbitrary fraction. A venue whose smallest step is
coarser than that fraction cannot carry the strategy unchanged.

Two questions decide a venue, and every row answers both with a yes or a no.
The first is whether an order can be placed over an API at all. The second is
whether the excess survives the venue's size rule. Readings taken 2026-09-24
from each venue's own published documentation, and from the fractional-support
table TradersPost publishes for the brokers it connects.

| Venue | Orders over an API | Does the excess survive | Why, and where the reading came from |
| ----- | ----------------- | ----------------------- | ------------------------------------ |
| coinbase, spot | yes | yes | nine decimal places, and the size is truncated to the product's decimal places and refused under the product's minimum before the API is called, at `src/trading/bot_container.py, in guarded_place_order`. Coinbase developer documentation, read 2026-09-24 |
| coinbase, US futures | yes | no | a futures contract is whole, so an excess under one contract cannot be sold. Coinbase developer documentation, Advanced Trade US derivatives, read 2026-09-24 |
| kraken, kucoin, okx, gateio, bitget, mexc, bitfinex, gemini, bitstamp, cryptocom | yes | yes | nine decimal places. Each venue's own documentation, read 2026-09-24 |
| binance, bybit | yes, and the address is refused from the United States | yes | nine decimal places. Each venue's own documentation, read 2026-09-24. The refusal is a tree reading dated 2026-08-28, at `src/exchange/ccxt_connector.py, in US_IP_BLOCKED_EXCHANGES` |
| poloniex, huobi | yes, and a United States account is restricted | yes | nine decimal places. Each venue's own documentation, read 2026-09-24. The restriction is a tree reading dated 2026-08-28, at `src/exchange/ccxt_connector.py, in US_ACCOUNT_RESTRICTED_EXCHANGES` |
| Alpaca | yes | yes | nine decimal places on a share quantity. The $1.00 floor is published for a buy, and the tree sends a share quantity and never a dollar amount, at `src/stocks/alpaca_connector.py, in place_order`. Alpaca fractional trading documentation, read 2026-09-24 |
| Webull | yes | yes | two decimal places on a share quantity, which is finer than one dollar on any share this fleet holds. The fractional-support table TradersPost publishes, read 2026-09-24 |
| Interactive Brokers | yes | no | a quantity order rounds down to whole shares, and a fraction is reached only by naming a cash amount. Interactive Brokers TWS API documentation, read 2026-09-24 |
| Schwab | yes | no | the Trader API places no fractional order at all. Schwab Trader API developer portal, read 2026-09-24 |
| tastytrade | yes | no | a fractional quantity is not carried for automated trading. tastytrade API documentation, read 2026-09-24 |
| E\*TRADE | yes | no | it sells no fractional share of an individual stock. E\*TRADE developer documentation, read 2026-09-24 |
| TD Ameritrade | no | no | the API closed on 10 May 2024. Charles Schwab notice of the discontinuation, read 2026-09-24 |
| Fidelity | no | no | it publishes no trading API. Fidelity, read 2026-09-24 |
| OANDA, FOREX.com, tastyfx | yes | no | they size in whole currency units, so an excess under one unit cannot be sold and an excess above it is cut to whole units. Each firm's own documentation, read 2026-09-24 |
| Tradovate, NinjaTrader | yes | no | a futures contract is whole. Each product's contract specification, read 2026-09-24 |

Two limits apply to every row of that column. The truncation and the minimum
refusal run only on the crypto path, so a broker order reaches the venue
unsized. And a market lookup that fails leaves the bot with no minimum and
eight assumed decimal places, which stands the refusal down for that symbol.

```python
# src/trading/bot_container.py, in _get_market_rules, at the fallback cache write
            fallback = (0.0, 0.0, 8)
            self._market_limits_cache[symbol] = fallback
```

### 2026-09-24 - the failed-lookup half of that paragraph is repaired

The sentence above is kept as written:

> And a market lookup that fails leaves the bot with no minimum and
> eight assumed decimal places, which stands the refusal down for that symbol.

That is what the code did. The true sentence is: a market lookup that fails
leaves the bot with no minimum, which it now holds as unknown rather than as
zero, so the refusal makes no comparison instead of silently passing every
size; the bot says so on the Console, and the failure is no longer remembered,
so the next order reads the market again.

The block quoted above is replaced by the block below. The coinbase, spot row
in the table still holds: while the lookup succeeds, the truncation and the
refusal are unchanged.

`src/trading/bot_container.py` — what a failed lookup answers now

```python
        unread = MarketRules(read=False)
        ...
            # A failure is not cached: caching it left the guard blind for the
            # container's life after one transient error.
            return unread
```

The record that replaced the tuple, and the comparison the guard now calls, are
described under
[13-live-evidence.md](13-live-evidence.md).

## Two variants cover every venue

The verdict column above falls into two groups and no more. A venue that reads
yes needs nothing new. Every venue that reads no is served by one second shape,
not by a shape of its own.

The first variant is the bot that runs today. It names a unit count, which is
the share quantity the broker connector already sends, quoted higher up this
page. It trades crypto and Alpaca unchanged.

The second variant names a cash amount instead of a unit count. Interactive
Brokers reaches a fraction that way. Alpaca carries the same field beside its
quantity. Schwab, tastytrade and E\*TRADE take the whole-share order that shape
produces. One variant covers all five.

```python
# PROPOSED, not present. The broker contract names a quantity alone.
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float | None = None,
        notional_usd: float | None = None,
        order_type: OrderType = OrderType.MARKET,
    ) -> StockOrder:
```

Futures sit under the second variant and carry one further condition. A position
small enough that its excess is under one contract cannot be scrummed at all,
which is a reading each market answers for itself.

## Cells on this page that the 2026-09-24 readings overtake

The size table above was written from what each venue's own size pages state.
The fractional readings taken on 2026-09-24 close several of its gaps. Each
earlier cell is quoted whole, and the reading that overtakes it sits beneath.

The four broker rows of the size table:

```
| Interactive Brokers | a share or contract quantity | not stated by the pages read; a minimum price increment is published per contract | not stated by the pages read; an oversized order is refused with error 201 | Interactive Brokers TWS API order limitations and minimum increment pages, read 2026-09-24 |
| Schwab | not stated by the pages read | not stated by the pages read | not stated by the pages read | Schwab Trader API developer portal, read 2026-09-24 |
| tastytrade | not stated by the pages read | not stated by the pages read | not stated by the pages read | tastytrade API documentation, read 2026-09-24 |
| E\*TRADE, Tradier, TradeStation | not stated by the pages read | not stated by the pages read | not stated by the pages read | each firm's developer documentation, read 2026-09-24 |
```

Overtaken on 2026-09-24. Each of those brokers steps in whole shares.
Interactive Brokers rounds a quantity order down and reaches a fraction only
through a cash amount. Schwab places no fractional order over the Trader API.
tastytrade does not carry a fractional quantity for automated trading. E\*TRADE
sells no fractional share of an individual stock.

The futures and currency rows of the size table:

```
| coinbase, US futures | not stated by the pages read | not stated by the pages read | not stated by the pages read | Coinbase developer documentation, Advanced Trade US derivatives, read 2026-09-24 |
| FOREX.com, tastyfx | not stated by the pages read | not stated by the pages read | not stated by the pages read | each firm's own documentation, read 2026-09-24 |
| Tradovate, NinjaTrader | whole contracts | the contract specification of the product, not stated by the pages read | the contract specification of the product, not stated by the pages read | each product's contract specification |
```

Overtaken on 2026-09-24. FOREX.com and tastyfx size in whole currency units, as
OANDA does. A futures contract is whole, at Tradovate, at NinjaTrader and on
Coinbase's US derivatives products, so one contract is the step.

The paragraph that follows the size table:

```
A cell reading "not stated by the pages read" is a gap, not a zero. What closes
each one is named beside it: the venue's product record for a crypto step, the
firm's order specification page for a broker, and the exchange's contract
specification for a futures product.
```

Overtaken on 2026-09-24 for the broker, the currency and the futures rows. The
crypto steps are the gaps that remain, and each venue's own product record still
closes one.

The row that recorded the last venue this page could not describe:

```
One id in the equity venue list has no reading behind it.

| webull | the id sits in `EQUITY_VENUES` and no page about it was read | Webull's own developer documentation: whether it publishes a trading API, its order fields, its smallest share step and its minimum |
```

Overtaken on 2026-09-24. Webull publishes a trading API, and its share quantity
carries two decimal places, so it sits in the tables above. Every id in the
equity venue list is now described.

Tradier and TradeStation are not on this page. No reading of 2026-09-24 states
whether either carries a fractional share.

The refusal quoted at the top of this page, cited there to line 226 of
`src/trading/bot_container.py`:

```
        if _min_amount > 0 and _below_min:
```

Overtaken on 2026-09-24. The guard now reads a market record rather than three
loose numbers, and the refusal it makes sits at line 236 of the same file. The
verdict table above cites the new line.

## A market answers the same question for itself

The verdict column above is per venue and was read from published pages. A
market answers the same question from the figures its own record carries, and
the Market Inspector's ticker rows draw that answer.

`src/trading/scrumming/sizing.py, in tradeable_answer` takes a market's rules, an
optional price and a scrum excess in dollars, and answers one sentence. The
excess defaults to the reference excess worked out from the assumed pair below.

### One rule, four answers

A market can be traded by the built variant when the smallest order the venue
accepts costs no more than the excess a scrum submits. The smallest order is
the venue's published minimum size, ceiled onto its own size increment, turned
into units through the contract size on a contract market, valued at the
venue's own last price, and never under its minimum order cost. That cost is
then turned into dollars at the market's quote rate, which is one for a dollar
quote.

| answer | drawn on the row | when |
| --- | --- | --- |
| yes | `can size a scrum` | the smallest order costs no more than the excess |
| no | `cannot size a scrum` | it costs more |
| unknown | `size rules not read` | no market record was obtained |
| no rate | `no dollar rate read` | the quote is not a dollar and no price of its dollar pair was read |

Unknown and no rate never fold into yes or no. `MarketRules`
carries an unpublished rule as `None` and sets `read` to False when no record
was obtained at all, so a venue that publishes nothing and a venue nobody
reached are told apart.

```python
# src/exchange/base.py, in MarketRules, at the docstring
    ``None`` is a rule the venue did not publish, never a rule of zero, and
    ``read`` is False when no market record was obtained at all.
```

### The excess the rule measures against

The excess figure is an assumption for a caller that holds no bot, and it is
not a reading of the fleet. A `cannot size a scrum` from that figure alone does
not speak for every bot, because each bot answers its own excess from its own
Target Balance and interval.

`src/trading/scrumming/sizing.py` — the assumed pair and the bot's own excess

```
the assumed Target Balance      350.0 dollars
the assumed interval            ASSUMED_SCRUMMING_INTERVAL_PCT = 5.0
the reference excess            scrumming_interval_usd of the two
bot_scrum_excess_usd            one bot's excess, from its own Target Balance and interval
```

Four readers pass the asking bot's own excess now.
`src/trading/bot_container.py, in guarded_place_order` reads it off
`self._target_balance` and the bot's own `scrumming_interval_pct`;
`src/paper/paper_run.py, in paper_scrum_excess_usd` and
`src/simulator/back_test.py, in sim_scrum_excess_usd` read it off their own
bot's grown target. `src/gui/main_tabs/market_inspector_surface.py, in
fleet_scrum_excess` labels a row before a bot exists, so it reads the largest
excess the saved fleet produces and
`src/gui/main_tabs/market_inspector_surface.py, in excess_note` names the
figure on the screen.

### Which venues this reaches today

Only the crypto connector loads a market table, so only its markets answer yes
or no. Every other row answers unknown until a broker connector is wired. That
matches the verdict column: no Coinbase spot product reads `cannot size a
scrum`, because its minimum order cost is one dollar on most products and ten
on ether, and both sit under the excess.

The whole-share brokers, the whole-unit currency dealers and the futures venues
that read no in the verdict column are the markets the `no` answer is for. None
of them is wired, so none is drawn today.

### What this entry overtakes on this page

Nothing. Every sentence above it stands as written, and this entry only adds
the per-market answer beside the per-venue verdict.

The answer is for the one variant that exists, the bot that names a unit count.
The second variant names a cash amount and nothing in the tree constructs it,
so the ticker rows answer for the built variant alone and the offered list is
narrowed by that answer. It widens when the second variant lands.

## 2026-09-25 - the price step and the fraction declaration

A venue publishes three order rules, not two. Beside the smallest size it will
accept and the step that size moves by, it publishes the step a price moves by.
Coinbase names that third one `quote_increment` on its own product record, and
the record a bot reads now carries it.

```python
# src/exchange/base.py, in MarketRules, at price_increment
    min_amount: Optional[float] = None  # base units
    min_cost: Optional[float] = None  # quote units
    amount_increment: Optional[float] = None  # base units a size steps by
    price_increment: Optional[float] = None  # quote units a price steps by
    read: bool = True
```

Read off four recorded Coinbase products: bitcoin and ether step by one cent,
TE-FOOD steps by a hundredth of a cent, and a product that publishes no step at
all carries the step as absent rather than as zero.

### The price a venue books

A venue does not book the price a bot names. It moves that price to its own
nearest step and books the result, so the money an order is worth is the size
times the stepped price. The minimum order cost is now compared against that
number.

```python
# src/trading/bot_container.py, in guarded_place_order, at the min_cost comparison
                # The venue books a price on its own tick, so min_cost is
                # compared against the notional at that price.
                _booked_px = _rules.price_on_tick(_px)
```

The refusal the operator reads on the Console names both figures, so a price
that moved and a price that did not are told apart.

```
PRE-FLIGHT REJECTED: SELL <a crypto base against the dollar> notional $0.3631 (0.0001000000 x
$3630.98000000) is below min_cost $10.0000. Priced at $3630.98000000 on a
price tick of 0.01. API not called.
```

A sub-cent market keeps its digits. A product priced at 0.0000037 dollars with a
step of a ten-millionth of a dollar reads `$0.00000370` on that line, because
every step is taken in exact decimal arithmetic and never by cutting a price to
a fixed number of places.

### Whether a market can be held in fractions

The size step already answers it, and no separate field says it again. A market
whose step is under one unit accepts a fraction of a unit; a market whose step is
a whole unit or larger takes whole units only; a market whose step the venue
never published answers neither.

```python
# src/exchange/base.py, in MarketRules, at amount_increment
    amount_increment: Optional[float] = None  # base units a size steps by
```

Read off the recorded products: bitcoin steps by a hundred-millionth and ether by
a ten-thousandth, so both take fractions. TE-FOOD and the expiring contract both
step by 1, so both take whole units only.

A field carrying the same answer a second time was written and then taken out,
because nothing in the running program read it. The reader arrives with the layer
that sizes an amount onto the step, and with the layer that picks the bot variant
a market needs. Until then the step is the answer.

### A floor of zero the venue never published

The unknown row of the answer table above is kept as written. It says the
unknown answer is drawn when no market record was obtained.

The true row is: the unknown answer is drawn when no market record was obtained,
and also when the venue published no size rule and no minimum order cost, because
the smallest order then costs an unknown amount rather than nothing.

A market that published nothing used to be offered as tradeable with a smallest
order of zero dollars. Zero is not a floor the venue gave; it is the figure left
over when no floor was read.

```python
# src/trading/scrumming/sizing.py, in smallest_order_cost
    if getattr(rules, "smallest_amount", None) is None:
        return floor if cost_published else None
```

A minimum cost the venue published **as** zero is a different thing, and it stays
a known floor of zero. Both were driven, and they answer differently.

| What the venue published | Smallest order | Answer |
| --- | --- | --- |
| nothing at all | not known | size rules not read |
| a minimum size alone | that size at the last price | yes or no |
| a size step alone | one step at the last price | yes or no |
| a minimum cost of zero, no size rule | zero dollars | yes |
| every rule | the larger of the two floors | yes or no |

Only the first row moves. Every market that published enough to answer still
answers, including a market whose venue published a minimum size and no step.
That matters for one venue Acervator offers: of 104 exchange classes in the
trading library, 102 publish a step-shaped size rule and 2 do not, and one of
those 2 is on the offered list.

Nothing else on this page is overtaken. The per-venue verdict column, the excess
figure and the two-variant reading all stand as written.

### The tuple this record replaced

The block under *What a scrum asks of a venue* is kept as written. It quotes a
docstring saying the lookup returns a minimum amount, a minimum cost and an
amount precision, cached, and zero, zero and eight on any lookup failure.

That tuple is gone. The bot reads a record instead, and the record holds an
unpublished rule as absent.

```python
# src/trading/bot_container.py
    async def _get_market_rules(self, symbol: str) -> "MarketRules":
        """Return the venue's published ``MarketRules`` for ``symbol``, cached,
        and an all-``None`` record when the lookup fails or the venue lists no
        such market."""
```

### Which step actually changes the size

The first sentence of *What a scrum asks of a venue* is kept as written. It says
two steps stand between the computed size and the venue, one of which truncates
the size.

Driven on the seven order readings above, the size the bot computes reaches the
connector unchanged in every one of them: 1234.56789 in and 1234.56789 out,
0.012345678912345 in and 0.012345678912345 out. The guard reads the market's
rules to refuse a size under the minimum and a notional under the minimum cost,
and it changes no size. The one place a size is stepped is the connector, at the
line quoted in that section. The docstring that said otherwise now carries the
true sentence beneath it.

### What the broker path still carries

Nothing. `src/stocks/broker_base.py` names no size rule, no price step and no
market record, and no code in the tree constructs a broker connector, so there
is nothing on that path for a rule to reach. The crypto record carries the
rules; the two order contracts stay separate.

OVERTAKEN, and the sentences above are kept as written. The broker path records
a market rule row for every asset record its own session reads. A session that
does not open reads no market list and leaves the rows already recorded alone.

```
src/gui/main_window.py       _connect_broker_for_bot opens the broker's session
src/gui/main_window.py       _read_broker_markets reads the asset list once a session
src/stocks/broker_base.py    open_session answers whether the session opened
src/stocks/broker_base.py    record_markets writes one row per asset record
```

## Where each venue fact was read

Each publisher's page was opened as a document outside this repository and
handed to this page on 2026-09-24. No endpoint was called, no credential was
sent, and no account page was opened. A rule a page does not state is written as
not stated rather than filled in.

```
Coinbase          Create a new order; Get Product; Advanced Trade US derivatives
Alpaca            fractional trading documentation
Interactive Brokers  TWS API order limitations; TWS API minimum increment
Schwab            Trader API developer portal; the TD Ameritrade discontinuation notice
tastytrade        API documentation
E*TRADE           developer documentation
Webull            the fractional-support table TradersPost publishes
Fidelity          the retail product pages, which publish no trading API
OANDA             v20 REST API documentation
FOREX.com         StoneX brand pages
tastyfx           IG US brand pages
Tradovate         product and API pages
NinjaTrader       NinjaTrader Clearing exchange access pages
```

The crypto venue set, the passphrase set and the two refusal sets are readings
this repository holds, dated in the file that carries them.

```python
# src/exchange/ccxt_connector.py, in VENUE_MEASUREMENT_DATE
# Date the venue facts below were last measured.
VENUE_MEASUREMENT_DATE: str = "2026-08-28"
```

## 2026-09-25 - a back-tested order obeys the venue that would execute it

The Simulator and the Paper Trader place no order and read no venue's order
rules. The Simulator's prices and candles come from Coinbase's public endpoints,
whatever venue a bot names, and the Paper Trader's come from each bot's own
venue. They sized every order from a two-row table of cited unit
rules instead, and that table carries one fact: whether fractions are allowed.
An order sized that way says nothing about whether the venue would take it.

The live connector already reads each market's record. It now writes what it
read, once per read, into a recording under the runtime home, and the Simulator
and the Paper Trader read the recording.

```python
# src/exchange/market_rules_store.py, in store_path
def store_path() -> Path:
    return Path.home() / ".acervator" / STORE_NAME
```

### What the recording changes about a back test

An order's amount is floored onto the venue's own size step, and an amount under
the venue's own minimum fills nothing. Where no recording exists for the market,
the cited table still answers, and the run says which of the two sized each
order.

```python
# src/trading/scrumming/sizing.py, in sized_order
def sized_order(units: float, rule: Optional[str], rules: Any = None) -> SizedOrder:
```

### The two figures a run reports

Every fill row on a Back Test report carries a **sized by** cell reading either
`recorded venue rules` or `cited unit rule`. Every bot row carries an **orders
refused** count, and the Trading Gate Activity names the reason behind each count.

Measured on `A34_5m_2026_coinbase`, 5,102 bars rolled to one hour, one bot at a
$350 target, sockets refused and the home redirected:

| Recorded size step | Orders filled | Orders refused | Fills on the step | Whole-unit fills |
| ------------------ | ------------- | -------------- | ----------------- | ---------------- |
| a hundredth of a unit | 21 | 710 | 21 of 21 | 0 of 21 |
| one whole unit | 20 | 709 | 20 of 20 | 20 of 20 |
| a hundredth, minimum 200 units | 0 | 25 | none to read | none to read |
| nothing recorded | 21 | 0 | not measurable | 0 of 21 |

The last row is the reading the Simulator gave before this change: amounts such
as `92.62189809510927` units, which sit on no step Coinbase publishes. The same
tape with a recorded step reads `92.61`, and with a whole-unit step reads `92`.

### Why the refusal count runs high

A fold spends what its queued tranches hold. Many of those spends buy under a
tenth of a unit, and Coinbase refuses an order that small. Those 710 orders were
previously booked as fills. A refused fold consumes no tranche, so the tranches
accumulate and a later fold fills at a legal size.

### What the recording does not yet reach

The minimum order cost is recorded and is not yet measured against a
back-tested order's notional. The live order guard already compares it, at
`src/trading/bot_container.py, in guarded_place_order`. The live path also still sizes on the cited
fractional rule and does not floor onto the step.

OVERTAKEN, and the sentence above is kept as written. The live path floors onto
the venue's published step. `src/trading/bot_container.py, in guarded_place_order` calls `sized_order` at
the one site every live order passes, so a recorded `amount_increment` floors
the amount. That same method refuses a size stepping under a recorded
`min_amount`, and refuses an amount that floors to nothing. The sized amount
reaches `exchange.send_order`, and `min_cost` is measured on it.

Driven on a bare host with the home redirected, every socket but loopback
refused, and an exchange stand-in that raises on every order call, an amount of
`92.62189809510927` units reaches the venue as `92.62` on a recorded hundredth
step and as `92.0` on a whole-unit step. The same amount reaches the venue
unchanged where the venue published no step. Of 10 amount-and-rule pairs driven,
**0** reach the venue larger than they were handed and **0** submit where they
previously refused.

A market whose venue published no step is not sized and is not refused on that
ground. `0.0 < _sized.units < _amt` guards the assignment, which refuses a larger
amount whatever answers it.

## 2026-09-25 - every venue set beside every other, and the verdict per venue

This page already answers one question per venue: does a scrum's excess survive
the venue's own size rule. That is one of five things the bot needs. This entry
adds the other four, sets all five side by side, and closes with a single yes or
no per venue.

Nothing above this heading is deleted or reworded. Two cells are overtaken and
both are quoted whole under *What this entry overtakes and what it corrects*.

### What the bot as written requires of a venue

Five requirements, each read off the tree. A venue meeting all five is traded by
the bot that exists today, with no variant.

```
1  a connector the running program constructs
   src/exchange/ccxt_connector.py, in CCXTConnector   30 importing sites
   src/stocks/broker_base.py, in BrokerBase           no caller

2  an order whose size is a count of base units
   src/exchange/base.py, in place_order   place_order(symbol, side, order_type, amount, price, ...)

3  a market order, a limit order, and a limit order carried immediate-or-cancel
   src/exchange/base.py, in OrderType   MARKET, LIMIT, IOC_LIMIT

4  a size rule the record can hold, and a smallest order under the excess
   src/trading/scrumming/sizing.py, in sized_order

5  a market record the connector can read
   src/exchange/ccxt_connector.py, in market_rules
```

OVERTAKEN for requirement 1, and the block above is kept as written. The broker
connector has a caller, and that caller opens the broker's session.

```
src/gui/main_window.py             _connect_exchange_for_bot sends a broker venue
                                   down the broker path
src/gui/main_window.py             _connect_broker_for_bot builds the connector
src/stocks/alpaca_connector.py     broker_connector_class names the class per venue
```

### Whether Acervator itself can reach a venue today

The reachability column higher up this page answers whether the venue accepts a
United States account. This one answers a different question: does the running
program hold code that submits an order there.

| Venue | Class | A connector the program constructs | What was measured |
| ----- | ----- | ---------------------------------- | ----------------- |
| the fifteen crypto ids | crypto | yes, one connector serves all fifteen | `git grep` finds 30 sites importing the crypto connector |
| Alpaca | stocks | no | the one broker connector is imported by nothing |
| Interactive Brokers, Schwab, tastytrade, E\*TRADE, Webull, TD Ameritrade, Fidelity | stocks | no | no module names any of the seven |
| OANDA, FOREX.com, tastyfx | forex | no | no venue list holds a forex id |
| Tradovate, NinjaTrader | futures | no | no venue list holds a futures id |

Two searches over the git index give that column, and the second is the control
for the first.

```
git grep -n alpaca_connector -- src/ main.py tools/
  -> src/stocks/alpaca_connector.py, its own module docstring, and nothing else

git grep -n broker_base -- src/ main.py tools/
  -> src/stocks/alpaca_connector.py, its own import of broker_base, and the module's own docstring

control, the same command on the crypto connector
git grep -n ccxt_connector -- src/ main.py tools/
  -> 30 sites, one of them importing it under an alias
```

The equities order path is a contract with no caller. A venue served only by
that path cannot be traded today whatever its own rules allow, and that is the
reason every stocks row above reads no.

OVERTAKEN for the Alpaca row and for the sentences above, and all of them are
kept as written. A Start press on a stock bot now builds the Alpaca connector,
opens its session on the broker's paper host with the stored key and secret, and
records one market rule row for every asset record the session answers. A key
stored for one host reaches that host alone. The order call is still not
reached, because a bot holds one crypto exchange and the two order contracts
name their size differently.

```
src/gui/main_window.py        _connect_exchange_for_bot, on a Start press
src/gui/main_window.py        BROKER_SESSION_PAPER, the host the session opens on
src/trading/bot_container.py  guarded_place_order, the one order call
```

### Every venue's order shape, set side by side

One order, two contracts, and the differences are visible in one table. The
crypto contract names an amount and hands it to the trading library, which
translates to each venue's own endpoint. The broker contract names a quantity
and posts it as JSON.

| | Crypto, the fifteen ids | Alpaca, the one broker | Interactive Brokers, Schwab, tastytrade, E\*TRADE | OANDA, FOREX.com, tastyfx | Tradovate, NinjaTrader |
| --- | --- | --- | --- | --- | --- |
| What an order must carry | symbol, side, type, amount, optional price, optional client order id | symbol, side, quantity, type, time in force, optional limit and stop prices, optional client order id | not stated by the pages read | not stated by the pages read | not stated by the pages read |
| Size named as | a count of base units | a share count, sent as a plain decimal string | a share count | a count of currency units | a whole contract count |
| Price named as | a float moved to the venue's own tick | a plain decimal string on a limit order, a string on a stop order | a per-contract minimum increment | not stated by the pages read | the product's own tick |
| Order types the tree sends | market, limit, limit with immediate-or-cancel | market, limit, stop, stop limit, trailing stop are declared; nothing sends one | none, no connector exists | none, no connector exists | none, no connector exists |
| How it is submitted | the library's own create-order call | a POST to the broker's orders endpoint | not reached | not reached | not reached |
| Where it is read | `src/exchange/base.py, in place_order` | `src/stocks/alpaca_connector.py, in place_order` | this page's venue table | this page's venue table | this page's venue table |

The crypto path absorbs each venue's own order fields in one record, so a venue
cannot take one field in its own form and another in a different one.

Code: `src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS`

```
src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS
    the client id field, the form of the id, and the immediate-or-cancel fields
        coinbase     client_order_id
        binance      newClientOrderId
        cryptocom    client_oid, which ccxt does not fill from clientOrderId
        okx, okxus   the id's letters and digits, 20 characters
        kraken       the first 18 characters of the id
        bitfinex     an integer under 2^44, read off the id's hash
        bitstamp     immediate-or-cancel as ioc_order
        every other  clientOrderId, the id as issued, and timeInForce IOC

src/exchange/ccxt_connector.py, in CCXTConnector.prepare_order
    a spot market buy on Coinbase needs a price, so a ticker is fetched first
```

The program issues one client id per decision, acrv- and 16 hex characters.
Each venue's form is made from that id, so a retry of the decision carries the
same id at the venue, and a read by client id asks in the same form.

Code: `src/exchange/idempotency.py, in IdempotencyLayer.derive_coid`; `src/exchange/ccxt_connector.py, in venue_client_id`

Bybit's real-time order route answers open orders alone unless asked otherwise,
so that read lists the open orders and then the closed ones under `orderLinkId`.

Code: `src/exchange/ccxt_connector.py, in client_order_lists`

HTX answers the type ioc for its own immediate-or-cancel order, and the program
reads that answer as an immediate-or-cancel limit order, with its fill.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._parse_order`

### The order types each crypto venue declares

The trading library publishes a capability map per exchange class. Read as
installed, with every socket refused and no venue contacted, it answers which
order shapes each of the fifteen offered venues declares.

| Venue | market order | limit order | market buy by cash amount | market sell by cash amount |
| ----- | ------------ | ----------- | ------------------------- | -------------------------- |
| binance | yes | yes | yes | yes |
| bitfinex | yes | yes | not declared | not declared |
| bitget | yes | yes | yes | no |
| bitstamp | yes | yes | not declared | not declared |
| bybit | yes | yes | yes | yes |
| coinbase | yes | yes | yes | no |
| cryptocom | yes | yes | no | no |
| gateio | yes | yes | yes | no |
| gemini | **no** | yes | not declared | not declared |
| huobi | yes | yes | yes | no |
| kraken | yes | yes | yes | no |
| kucoin | yes | yes | yes | yes |
| mexc | yes | yes | yes | yes |
| okx | yes | yes | yes | yes |
| poloniex | yes | yes | yes | no |

Three counts fall out of that table and each one bears on a variant. Every one
of the fifteen declares a limit order. Fourteen declare a market order, and the
exception is gemini. Eleven declare a market buy by cash amount, and only five
declare the sell side of it.

```
createOrder                     15 of 15
createLimitOrder                15 of 15
createMarketOrder               14 of 15   gemini declares it False
createMarketBuyOrderWithCost    11 of 15
createMarketSellOrderWithCost    5 of 15
createStopLimitOrder            11 of 15
createStopMarketOrder            8 of 15

control, the same reader on a capability the library does not carry
  has["createOrder"]          -> True
  has["zzNoSuchCapability"]   -> None
  keys in coinbase.has        -> 246
```

The fifth line matters more than its size suggests. A scrum sells, and a cash
amount reaches the sell side at a third of the offered venues.

A market's own record decides ahead of that map where the venue publishes one.
MEXC and Binance name each market's order types in orderTypes, and Bitstamp
names instant_and_market_orders on each market. A market that names no market
order reads limit only, so the bot's market order goes there as an
immediate-or-cancel limit order priced off that market's own book.

Code: `src/exchange/ccxt_connector.py, in market_order_types`; `src/trading/scrumming/sizing.py, in market_replaces_market_order`

The public market lists read on 2026-12-24, with no key, give these counts.

```
mexc       32 of 1536 spot markets name no MARKET and read limit only
bitstamp   68 of 278 markets read instant_and_market_orders Disabled
binance    its public endpoint answered 451, so no count is read
```

### The size rule shape, and the two venues that publish none

The record a bot reads holds a size step. Of the 104 exchange classes the
installed trading library carries, 102 publish a step-shaped size rule and 2
publish significant-digit precision instead. One of those two is on the offered
list.

| Reading | Figure |
| ------- | ------ |
| exchange classes in the installed library | 104 |
| classes publishing a step-shaped size rule | 102 |
| classes publishing significant digits instead | 2, bitfinex and bithumb |
| of those two, on Acervator's offered list | 1, bitfinex |

Two controls sit beside that count. The reader answers a step under the
step-shaped mode and nothing under the significant-digit one, which makes the
figure 2 a fact about the venues rather than about the reader. Every class was
read with the socket constructor replaced by one that raises.

```
precision_to_increment("0.01", TICK_SIZE)           -> 0.01
precision_to_increment("2",    DECIMAL_PLACES)      -> 0.01
precision_to_increment("5",    SIGNIFICANT_DIGITS)  -> None

104 classes instantiated, 0 failed, sockets refused for the whole census
```

Driven on the five rule shapes a record can carry, the order gate floors an
amount only where a step was published. A venue publishing a minimum and no
step keeps its minimum refusal and takes no flooring.

| What the record carries | An amount of 92.62189809510927 becomes | Sized by |
| ----------------------- | -------------------------------------- | -------- |
| step 0.01, minimum 0.1 | 92.62 | recorded venue rules |
| minimum 0.1, no step | 92.62189809510927 | recorded venue rules |
| no minimum, no step | 92.62189809510927 | cited unit rule |
| step 1.0, minimum 1.0 | 92.0 | recorded venue rules |
| no record read | 92.62189809510927 | cited unit rule |

The control on that table is an amount under the minimum, which refuses rather
than sizing, so an empty refusal above is a reading and not a silence.

```
sized_order(0.05, fractional, MarketRules(min_amount=0.1))
  -> units 0.0, refusal "below the venue's minimum size"
```

The trading library still rounds the amount inside the connector for every
venue, so a significant-digit venue is not handed raw float digits. bitfinex
carries its own override of that rounding. Read with a planted market record and
no network, an amount of 92.62189809510927 came back as 92.62189 for a published
5 and as 92.62189809 for a published 8.

```
coinbase, published step 0.01   -> "92.62"
coinbase, published step 1.0    -> "92"
bitfinex, published 5           -> "92.62189"
bitfinex, published 8           -> "92.62189809"
bithumb,  published 4           -> "92.6218"
```

### Can the bot as written trade here

The deliverable. One row per venue, two yes-or-no columns, and every no naming
what would have to change. The first column asks whether the bot's own order
shape fits the venue's rules. The second asks whether an order can reach the
venue at all from this program and a United States account.

| Venue | The bot's shape fits | An order can reach it today | What the no is |
| ----- | -------------------- | --------------------------- | -------------- |
| coinbase, spot | yes | yes | — |
| kraken | yes | yes | — |
| kucoin | yes | yes | — |
| okx | yes | yes | — |
| gateio | yes | yes | — |
| bitget | yes | yes | — |
| mexc | yes | yes | — |
| bitstamp | yes | yes | — |
| cryptocom | yes | yes | — |
| bitfinex | yes | yes | — |
| gemini | **no** | yes | the venue declares no market order, and the bot names a market order at nine of the thirteen places it names an order type |
| binance | yes | **no** | the venue refuses a United States address; the bot's shape is not the obstacle |
| bybit | yes | **no** | the venue refuses a United States address; the bot's shape is not the obstacle |
| poloniex | yes | **no** | the venue restricts a United States account; the bot's shape is not the obstacle |
| huobi | yes | **no** | the venue restricts a United States account; the bot's shape is not the obstacle |
| coinbase, US futures | **no** | **no** | a contract is whole, and an excess under one contract cannot be sold |
| Alpaca | yes | **no** | nothing constructs the broker connector, so the order path has no caller |
| Webull | yes | **no** | nothing constructs a connector for it, and none exists |
| Interactive Brokers | **no** | **no** | a quantity order rounds down to whole shares, and no connector exists |
| Schwab | **no** | **no** | the Trader API places no fractional order, and no connector exists |
| tastytrade | **no** | **no** | no fractional quantity for automated trading, and no connector exists |
| E\*TRADE | **no** | **no** | no fractional share of an individual stock, and no connector exists |
| TD Ameritrade | **no** | **no** | the API closed on 10 May 2024 |
| Fidelity | **no** | **no** | no retail trading API is published |
| OANDA | **no** | **no** | whole currency units, and no connector exists |
| FOREX.com | **no** | **no** | whole currency units, and no connector exists |
| tastyfx | **no** | **no** | whole currency units, and no connector exists |
| Tradovate | **no** | **no** | a contract is whole, and no connector exists |
| NinjaTrader | **no** | **no** | a contract is whole, and no connector exists |

Ten venues answer yes to both. Every one of the ten is crypto spot, and every
one is reached by the single connector the program already constructs.

Four rows say no to the second column for a reason no variant can absorb: the
venue itself refuses the account. Nine rows say no because no connector exists.
Those nine are a construction that is missing, not a rule the bot cannot satisfy.

Two verdicts on this page are not answered and are written as such rather than
guessed. Whether each whole-share broker accepts a sell named as a cash amount
is not stated by any page read for this manual, and each firm's own
order-submission page answers it. The order types Schwab, tastytrade, E\*TRADE,
Interactive Brokers and the three currency dealers accept are likewise not
stated, and each firm's own order specification answers that.

### The variants this comparison implies

Three, and no more. Each is named by what it absorbs. None is built here, and
one of the three cannot be designed until a decision on the issue is answered.

The first names a cash amount where the bot names a unit count. It is already
proposed higher up this page and it absorbs a whole-share size rule. It reaches
Interactive Brokers, Schwab, tastytrade and E\*TRADE, and Alpaca carries the
same field beside its quantity.

```
# PROPOSED, not present. Quoted from this page's own proposal above.
    async def place_order(
        self,
        symbol: str,
        side: OrderSide,
        quantity: float | None = None,
        notional_usd: float | None = None,
        order_type: OrderType = OrderType.MARKET,
    ) -> StockOrder:
```

The second sends a limit order where the bot sends a market order. It absorbs
one venue, gemini, which is the only one of the fifteen that declares no market
order. It is the smallest of the three and it changes one field.

```
# PROPOSED, not present. The order type a venue declines is replaced.
#   gemini declares createMarketOrder False; createLimitOrder True.
#   A market order becomes a limit order priced to cross.
```

The third holds an excess until it reaches one whole unit, then sells one. It
absorbs every market whose smallest order costs more than a scrum's excess:
each futures venue, the three currency dealers, and any market whose own row
already reads that it cannot size a scrum. **It cannot be designed yet.** The
issue's first open decision is whether such a market is refused or whether the
scrum trigger changes for it, and the two answers build different variants.

```
In development. Decision 1 on the issue owns it.
```

Nineteen of the twenty-nine rows above need no variant at all. Ten trade today,
four are refused by their own venue, and nine wait on a connector rather than on
a shape. Saying so is the useful answer, and inventing a fourth variant to round
the list out would not be.

### What this entry overtakes and what it corrects

One sentence of this page is overtaken. It is kept as written:

> The verdict column above falls into two groups and no more. A venue that reads
> yes needs nothing new. Every venue that reads no is served by one second shape,
> not by a shape of its own.

The true sentence is: the verdict column falls into two groups on the size rule
alone, and the whole requirement set splits the no group into three. A
whole-share venue is served by the cash-amount shape. A venue declining a market
order is served by a limit-only shape, which the size rule cannot see. A market
whose smallest order costs more than the excess is served by neither, and waits
on the issue's first open decision.

One citation on this page has moved and the cells that carry it are kept as
written. The venue table named the equity venue list at line 33 of its module,
in nine of its source cells. That constant sat at line 46 next, and line 33
holds a comment about button spacing. Every one of those cells now names
`EQUITY_VENUES` instead, which no later move can stale.

```
src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES     nine ids
src/gui/main_tabs/asset_class_surface.py, in LAYERED_CLASSES   crypto and stocks
```

OVERTAKEN, and the block above is kept as written. The layered class set now holds
all four asset classes, so Commodities and Forex each stand behind their own trading
layer on the Live tab.

```python
LAYERED_CLASSES = frozenset({"crypto", "stocks", "commodities", "forex"})
```

Two further citations elsewhere in this arc have moved the same way, and both
name a constant that exists. The cited unit rule table sits at line 57 of its
module rather than line 46, and the per-venue candle lengths sit at line 47 of
theirs rather than line 50.

Every other sentence above stands as written. The per-venue size table, the
excess figure, the three-answer rule and the per-market answer are unchanged by
this entry.

OVERTAKEN, and the block and sentences above are kept as written. The layered
sector set now holds six, so Indices and Futures / Perps each stand behind their
own trading layer on the Live tab beside the other four.

```python
LAYERED_CLASSES = frozenset(
    {"crypto", "stocks", "commodities", "forex", "indices", "futures_perps"}
)
```

No venue serves either added sector. The venue-to-sector map is unchanged, so
Coinbase still answers crypto, stocks and commodities and nothing else, and each
added sector draws its empty state with an Add Exchange button that cannot act.

## 2026-09-25 - a venue's own rules select the bot variant

A venue's own published rules pick the bot's shape. No setting offers the choice
and no screen exposes it. One function reads one market's record and answers with
a variant name, and the order path acts on that name at the single site every
live order passes. A record nothing has read selects the bot as written.

`src/trading/scrumming/sizing.py, in venue_variant` takes a market's rules, an
optional price and a scrum excess in dollars, the reference excess unless a bot
passes its own. Its body:

```python
    if rules is None or not getattr(rules, "read", False):
        return VARIANT_NONE
    if tradeable_answer(rules, price, excess_usd) == TRADEABLE_NO:
        return VARIANT_WHOLE_UNIT
    if getattr(rules, "order_types", None) == ORDER_TYPES_LIMIT_ONLY:
        return VARIANT_LIMIT_ONLY
    return VARIANT_NONE
```

### Which markets each variant states it can trade

Four names exist, counting the bot as written, and each one is named by the
market shape it absorbs. The program holds two of the four, and one function
answers per market whether the variant that market selects is one of the two.

```python
# src/trading/scrumming/sizing.py, in MECHANIC_MARKETS
VARIANT_MARKETS: dict[str, str] = {
    VARIANT_NONE: "a market naming a unit count on a venue taking a market order",
    VARIANT_LIMIT_ONLY: "a market on a venue declaring no market order",
    VARIANT_CASH_AMOUNT: "a market whose size is a whole share",
    VARIANT_WHOLE_UNIT: "a market whose smallest order costs more than the excess",
}

#: The variants the running program holds. ``VARIANT_CASH_AMOUNT`` has no caller.
VARIANTS_BUILT = frozenset(
    {
        VARIANT_NONE,
        VARIANT_LIMIT_ONLY,
        VARIANT_WHOLE_UNIT,
        VARIANT_ROLLING_POSITION,
    }
)
```

### The limit-only variant, and the one venue it reaches

The limit-only variant is built. It sends a limit order where the bot sends a
market order, and it changes one field. Gemini is its one venue. The order-type
table cites two pairs, Gemini is the only one of the two declaring no market
order, and a pair absent from that table declares nothing and is never read as
declining a type.

```python
# src/trading/scrumming/sizing.py, in CITED_VENUE_ORDER_TYPES
CITED_VENUE_ORDER_TYPES: dict[tuple[str, str], str] = {
    (CLASS_CRYPTO, "coinbase"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "gemini"): ORDER_TYPES_LIMIT_ONLY,
}
```

### The two variants named and not built

The cash-amount variant is named and nothing reaches it, because the equities
order path has no caller. The broker base declares the order method and no module
calls it, and no file outside its own imports the one broker connector that
exists.

```
src/stocks/broker_base.py, in place_order      declared, called by nothing
src/stocks/alpaca_connector.py     imported by no file in src/, main.py or tools/
```

The whole-unit variant is built. It holds an excess until that excess reaches one
whole unit, then sells whole units. `VARIANTS_BUILT` holds its name, and
`variant_holds_market` reads the market's own step as well, so the variant
governs a market `market_unit_rule` reads as whole and no other.

```python
VARIANTS_BUILT = frozenset(
    {
        VARIANT_NONE,
        VARIANT_LIMIT_ONLY,
        VARIANT_WHOLE_UNIT,
        VARIANT_ROLLING_POSITION,
    }
)
```

### A market no variant trades is scanned, charted and reported

Exclusion is from trading, not from sight. A scan keeps such a symbol in its own
asset list and names it in a field of its own, so the market still draws its
chart and still reports. Every order path refuses that market carrying the
reason, and the reason names the variant the market needs beside the shape that
variant absorbs.

```python
# src/trading/ata_spm.py, in SectorScan
    #: The symbols this scan read that no built bot variant trades, kept in
    #: ``assets`` so each one still charts and still reports.
    untradeable: tuple = ()
```

### The variant sentences this entry overtakes

Two passages above are overtaken. Both are kept as written. The first is the
count under the variants this comparison implies:

> Three, and no more. Each is named by what it absorbs. None is built here, and
> one of the three cannot be designed until a decision on the issue is answered.

The true sentence is: six variant names exist, counting the bot as written, and
the program holds five of them. The limit-only variant is built and Gemini is its
one venue. The whole-unit variant is built. The rolling position is built, and
`_tick_expiry_close` starts its close. The cash-amount variant is named and has
no caller.

The second is the heading over the earlier proposal:

> Two variants cover every venue

The true count is four names, two of them built. That heading counts the two
shapes the size rule can see, a unit count and a cash amount. It counts neither
the order-type shape, which the size rule cannot see, nor the whole-unit shape,
which waits on a ruling.

## 2026-09-25 - what each count over the verdict table measures

The verdict table above holds twenty-nine rows, and the prose around it carries
four counts of them. Three of the four are right about three different questions,
and the fourth matches no set the table holds. The figures below name the
question each count answers.

### The recount, and the control it was taken with

Read from the table's own two verdict columns, and from its reason column counted
by phrase:

```
rows in the table                                   29
the bot's shape fits reads yes                      16
both columns read yes                               10
the reason names the venue refusing the account      4
the reason ends "and no connector exists"            9
the reason names a connector at all                 11
rows a named variant absorbs                        11
rows no named variant absorbs                       18
```

The counter was calibrated on those same twenty-nine rows before any figure above
was taken. Three reason phrases the table carries returned 5, 3 and 1, and a
phrase planted for the purpose returned nothing and exited non-zero.

Three different questions therefore produce three different counts over one set
of rows, and none of the three is wrong about its own question. Sixteen rows need
no variant, because the bot's shape already fits the venue. Eighteen rows are
absorbed by no named variant, because no shape helps a venue that refuses the
account or a connector that is missing. Eleven rows are absorbed by a named
variant: four by the cash-amount shape, one by the limit-only shape, and six by
the whole-unit shape.

### The counting sentences this entry overtakes

Two passages are overtaken. Both are kept as written. The first is the closing
count:

> Nineteen of the twenty-nine rows above need no variant at all. Ten trade today,
> four are refused by their own venue, and nine wait on a connector rather than on
> a shape.

The true sentence is: sixteen of the twenty-nine rows read yes in the
bot's-shape-fits column, which is the column that says a variant is not needed.
The three figures beside that count answer three different questions and sum to
twenty-three, leaving six rows outside all three — gemini, coinbase US futures,
Alpaca, Webull, TD Ameritrade and Fidelity.

The second is the connector count above the variant list:

> Nine rows say no because no connector exists. Those nine are a construction
> that is missing, not a rule the bot cannot satisfy.

The true sentence is: nine rows carry a reason cell ending in that phrase, and
ten rows name a connector that does not exist, because the Webull cell words the
same absence differently. The Alpaca cell names a connector that does exist and
has no caller, which is why the figure for a missing connector is ten rather than
eleven.

## 2026-09-26 - a venue's expiry stops a buy and not a sale, and cash the venue has not settled is not spent twice

A venue can close a market on a date of its own, and it can take days to hand
over the cash from a sale. The record a bot reads carries both of those facts
now, beside the size and price rules already on this page. A venue that
publishes neither leaves both absent, and absent changes nothing.

```python
# src/exchange/base.py, in MarketRules, at expiry_ms and settlement_days
    expiry_ms: Optional[float] = None  # epoch ms the venue closes the contract on
    settlement_days: Optional[float] = None  # days the venue takes to settle a sale
```

### The two rules the record carries beside the other four

Two members read the expiry. The first answers whether the venue published one
at all. The second answers how many days remain, and it turns negative once the
date has passed. A record holding no expiry answers False and nothing.

```python
    @property
    def expires(self) -> bool:
        """True while ``expiry_ms`` is a finite positive epoch, and False for the
        None a venue publishing no expiry carries."""

    def days_to_expiry(self, moment_s: float) -> Optional[float]:
        """Days from ``moment_s`` to ``expiry_ms``, negative once it has passed.

        None while ``expires`` is False or ``moment_s`` is not a finite number.
        """
```

### A buy refuses on every order path, and a sale passes

A market that publishes an expiry selects a fifth variant name, and the program
does not hold it. The function asks the expiry question first, before the size
question and before the order-type question, so a market with a date on it never
reaches either of them.

```python
# src/trading/scrumming/sizing.py, in MECHANIC_EXPIRY
VARIANT_ROLLING_POSITION = "rolling position"

VARIANT_MARKETS[VARIANT_ROLLING_POSITION] = "a market the venue expires on a date"

# src/trading/scrumming/sizing.py, in venue_variant, at the expiry test
    if getattr(rules, "expires", False):
        return VARIANT_ROLLING_POSITION
```

Three order paths read that answer, one per data source, and each of the three
refuses a buy into such a market by name. The scan keeps the symbol in its own
asset list and names it in a field of its own, exactly as it does for any other
market no built variant trades.

```
src/trading/bot_container.py, in guarded_place_order     the live order path
src/paper/paper_run.py, in apply_fold           the Paper Trader's fold
src/simulator/back_test.py, in apply_fold      the back test's fold
src/trading/ata_spm.py, in untradeable_markets          the scan naming the market
```

### Why the two sides differ

The asymmetry looks inconsistent until a reader has the reason. Buying into a
market the venue removes on its own date takes on a thing that ends; the bot
would accumulate into a market that stops existing, and no rule in the tree yet
says which contract a position rolls into. Selling out of a position already
held takes on nothing. A bot holding such a position keeps scrumming it down by
its own cycles, and nothing rebuys it.

```python
# src/trading/bot_container.py, in guarded_place_order
        _closing = variant_permits_close(_variant) and side == OrderSide.SELL

        if not variant_built(_variant) and not _closing:
            self._refuse_order(...)
```

The sell that passes says so where the operator watches. The Console line names
the days left and whether a buy back into the contract still passes.

```
CLOSING AN EXPIRING MARKET: SELL <symbol> <units> is submitted, and the venue
expires this contract in <n> days (rolling position). A BUY is refused and
nothing rebuys it. The bot's expiry close is <action> at <n> days of lead.
```

Outside the lead time the same line reads *A BUY into it still passes until the
lead time is reached*, because the buy refusal fires only while the close acts.

### The action at expiry

The program starts the close itself.
`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close`
reads the decision every tick and sells the held count in one order under
`EXPIRY_CLOSE_SELL_ALL`. `src/trading/scrumming_bot.py, in ScrummingBot.tick`
calls it ahead of every early return, so a position resting at its target still
closes. Under `EXPIRY_CLOSE_FINISH_LADDER` the program starts nothing and the
sell ladder finishes the position, which is what that setting means. No code
rolls a position into another contract.

```python
# src/trading/scrumming_bot.py, in ScrummingBot.tick
        if await self._tick_expiry_close(ticker):
            return
```

### The expiry controls draw only for a contract the venue expires

The Settings page draws the five expiry controls only for a bot whose market the
venue expires on a date: Expiry Close, Expiry Lead Mode, Lead Fraction, Lead
Days and Expiry Horizon. A standard Scrumming bot trades a spot market, so its
Settings page shows none of them in either build.

`src/gui/main_tabs/live_settings_tab_surface.py, in bot_market_expires` decides
for the Qt page and the React page. It asks
`src/trading/bot_container.py, in BotContainer.market_expires`, which reads the
bot's own market rules and then the recording.

```python
# src/gui/main_tabs/live_settings_tab_surface.py, in bot_market_expires
    asked = getattr(bot, "market_expires", None)
    return bool(asked()) if callable(asked) else False
```

The engine reads none of the five settings on a market with no expiry.
`src/trading/container/config.py, in expiry_close_decision` asks
`MarketRules.expires` first and returns before it reads a setting. The tick and
the order path reach the settings through that function alone.

```python
# src/trading/container/config.py, in expiry_close_decision
    if rules is None or not getattr(rules, "expires", False):
        return answer
    answer["action"] = expiry_close_action(config)
    answer["mode"] = expiry_lead_mode(config)
    answer["horizon_days"] = expiry_horizon_days(config)
```

The five settings stay on `BotConfig`. A saved bot that holds them still loads
with its figures, and a spot bot acts on none of them.

### A fold waits while the venue holds the cash

A sale whose cash the venue has not handed over has not returned its money, and
spending it would spend the same dollars twice. One figure answers how much of a
fold's own cash sits inside the delay, and a second holds the rebuy to the
wallet less that figure. With nothing to spend, the fold fills nothing, names the
reason, and leaves its tranches queued for the next round.

```python
# src/trading/scrumming/sizing.py, in CITED_VENUE_SETTLEMENT
CITED_VENUE_SETTLEMENT: dict[tuple[str, str], float] = {
    (CLASS_CRYPTO, "coinbase"): 0.0,
}

HELD_UNSETTLED_CASH = "the venue has not settled the sale"

def unsettled_usd(tranches, moment_s, settlement_days) -> float:
def spend_less_unsettled_usd(spend, cash_usd, held_usd) -> float:
```

A cited delay of zero is a venue returning the cash at once, and it holds
nothing. A pair absent from that table publishes no delay, which also holds
nothing. Only a positive figure can hold a fold back.

OVERTAKEN, and the sentence on a fold's own cash and the block above are kept as
written. Each sale records its own dollars and time, and the figure reads those
sales, not a fold's tranches.

```python
# src/trading/scrumming/sizing.py, in unsettled_usd and sale_settlement
def unsettled_usd(sales: Any, moment_s: Any, settlement_days: Any) -> float:
def sale_settlement(usd: Any, moment_s: Any) -> Optional[dict]:
```

### Where the settlement hold reaches

Two of the three folds read the delay at the point they size a rebuy. The third,
the live autonomous fold, does not read it. Live's manual rebalance does read it
and names the held amount on the Console.

```
src/paper/paper_run.py, in apply_fold           the Paper Trader's fold reads the delay
src/simulator/back_test.py, in apply_fold      the back test's fold reads the delay
src/trading/scrumming/execution.py, in _execute_manual_rebalance   live's manual rebalance reads the delay
the live autonomous fold             does not read the delay
```

The one venue this program records cites zero days, so no fold on any path holds
cash today. A venue citing a positive figure would reach the two folds above and
leave the live autonomous one spending cash it does not yet have.

OVERTAKEN, and the sentences and the block above are kept as written. Every live
buy reads the delay before it is sent, the autonomous fold included, and a
refused buy names the unsettled amount on the Console. A venue citing a positive
figure reaches every path below.

```
src/paper/paper_run.py, in apply_fold                                    the Paper Trader's fold reads the delay
src/simulator/back_test.py, in apply_fold                                the back test's fold reads the delay
src/trading/scrumming/execution.py, in ExecutionEngineMixin._free_cash   every live buy reads the delay
```

### Which markets carry an expiry today

One hundred of them. The recording every back test and every paper run reads
holds one venue and 1,146 markets, and 100 rows carry an expiry. The recording
holds seven field names and the expiry is among them, so each dated row answers
a date and every other row answers absent, which is what a venue publishing no
expiry answers.

The figures below were read before the venue was recorded again, when the
recording held four field names and no expiry.

```
recorded coinbase markets                                1146
rows with a non-null expiry                                 0
CONTROL rows with a non-null minimum size                1146
CONTROL rows with a non-null minimum cost                1146
CONTROL rows with a planted absent key                      0
rows carrying a dated contract suffix                     100
dated rows with a non-null expiry                           0
CONTROL dated rows with a non-null minimum cost           100
distinct symbols the saved fleet names                     38
of those, symbols carrying a dated contract suffix          0
CONTROL of those, symbols carrying a quote separator       38
```

The controls sit in the same run as the figures they support, so a zero above is
a reading of the file and not of the reader. Two of the rows matter together: one
hundred recorded symbols carry a dated contract suffix and none of them carries
an expiry, because the recording predates the field. A fresh recording of that
venue would fill those hundred rows, and those hundred markets would then select
the fifth variant. The venue has since been recorded again and those hundred
rows carry a date, so all one hundred select the fifth variant today.

This reaches no live market. No symbol the saved fleet trades carries a dated
contract suffix, and the settlement table cites this venue at zero days.

### The sentences on this page that this entry overtakes

Nine passages are overtaken. Each one stays exactly as written, with the sentence
that is true today beneath it.

The first is the count of a venue's order rules:

> A venue publishes three order rules, not two.

The true sentence is: a venue's own product record publishes five rules, not
three. The four already named on this page sit beside the date the venue closes
the contract on. Two further fields on the record come from cited tables
rather than from the product record, and they are the order types and the
settlement delay. The trading session comes from the product record, and the
cited table answers only where the record carries no session.
`src/trading/scrumming/sizing.py, in session_for` reads the two in that order.

The second is the field block under that sentence. It lists four rules and the
read flag, and it stays as written. The true block carries eight fields before
that flag: the four it already lists, then the trading session, the order types,
the expiry and the settlement delay.

```python
# src/exchange/base.py, in MarketRules, at the eight fields
    min_amount: Optional[float] = None  # base units
    min_cost: Optional[float] = None  # quote units
    amount_increment: Optional[float] = None  # base units a size steps by
    price_increment: Optional[float] = None  # quote units a price steps by
    session: Optional[str] = None  # the session name the venue publishes
    order_types: Optional[str] = None  # the order types the venue declares
    expiry_ms: Optional[float] = None  # epoch ms the venue closes the contract on
    settlement_days: Optional[float] = None  # days the venue takes to settle a sale
    read: bool = True
```

The third is the variant function quoted under *a venue's own rules select the
bot variant*. The block stands as written, and the function answers the
rolling-position name first, before the size question and the order-type
question it already showed.

The fourth is the count of variant names:

> Four names exist, counting the bot as written, and each one is named by the
> market shape it absorbs. The program holds two of the four, and one function
> answers per market whether the variant that market selects is one of the two.

The true sentence is: five names exist, counting the bot as written, and the
program holds four of them. The fifth name is the cash-amount variant, which the
program names and does not build.

The fifth is the market table quoted under that count. It stands as written, and
it carries a fifth row now, naming a market the venue expires on a date.

The sixth is the heading over the unbuilt variants:

> The two variants named and not built

The true count is one named and not built: the cash-amount variant, which has no
caller. The rolling position is built, and `_tick_expiry_close` is the order the
expiry close starts by itself.

The seventh is the sentence about what an order path does with such a market:

> Every order path refuses that market carrying the reason, and the reason names
> the variant the market needs beside the shape that variant absorbs.

The true sentence is: every order path refuses a buy into that market carrying
the reason, and one unbuilt variant lets a sale out of it through. The rolling
position is that one, and only a sell passes.

The eighth and ninth are the two corrected counts written when the variants were
first set out:

> The true sentence is: four variant names exist, counting the bot as written,
> and the program holds two of them.

> The true count is four names, two of them built.

The same figure overtakes both. Six variant names exist and the program holds
five of them.

## 2026-09-26 - a market buy with no price is refused by the connector and names why

A market buy carries no price of its own. The venue prices it by multiplying the
amount by a price, so it needs one. The connector fetches a ticker to supply it,
for every venue, with no venue test in front of the fetch. That fetch fails in
two ways: the call raises, or the ticker carries neither a last price nor an ask
price.

Until now both failures dropped the price and sent the order anyway. The trading
library then refused it, from inside its own order builder, with a sentence about
its own argument list. The order reached no venue either way. What a reader could
not tell was which of the two failures had happened.

The connector refuses first now. It names the venue, the market and which of the
two failures occurred, writes one record at error level, counts one failure
against that market's breaker, and sends nothing.

```python
# src/exchange/ccxt_connector.py, in place_order, at the no-price refusal
            if exec_price is None:
                from ccxt.base.errors import InvalidOrder

                refusal = (
                    f"{self._exchange_id} refuses a MARKET BUY on {symbol} with "
                    f"no price: {no_price_cause}"
                )
```

### What a reader sees when the ticker serves no price

Two sentences, one per failure, read off a run with every socket refused and the
home redirected.

```
coinbase refuses a MARKET BUY on <A15 against the dollar> with no price:
  fetch_ticker raised RuntimeError: ticker endpoint down

coinbase refuses a MARKET BUY on <A15 against the dollar> with no price:
  fetch_ticker served no last and no ask price
```

A market buy that does get a price is unchanged, and so are a limit order and a
market sell. Driven on the same run, the market buy reached the order call
carrying the figure the ticker served, the limit order reached it carrying its
own price with no ticker fetched, and the market sell reached it with no price
and no ticker fetched.

### The sentence this entry adds beneath

The page already carries the fetch, and that sentence stands as written.

> src/exchange/ccxt_connector.py, in place_order   a spot market buy on Coinbase needs a
> price, so a ticker is fetched first

The sentence beneath it: when that ticker serves no price the connector refuses
the order itself, names which step failed, and sends nothing to the venue.

The fetch stays unconditional, and the reason is a reading of the trading
library. The requirement is not declared in the library's capability map for the
venue the fleet trades. It sits in that class's own option map instead, where it
defaults to on. A reader that asked the capability map whether a price is needed
would answer no, and removing the price would break every live market buy on
that venue.

## 2026-10-04 - every sector has a unit rule, and a whole-unit position opens at two units

Nothing above this heading is deleted or reworded. Two sentences are overtaken
and both are quoted whole below.

The platform's owner set the rule for a market that cannot be held in fractions.

> Whole Unit Scrumming can be achieved as long as Target Delta drifts and the
> market structure satisfies the gates. Being forced to buy entire units only
> increases the risk due to having to put in or take out more than desired. As
> such, we can require the minimum units for initiating such a variant to be 2
> stock units. This will cut people out of the big markets but that is how it is
> regardless. We must have 2 units because we always have to have one or more
> units to move. We only move more than one unit when target delta exceeds value
> of one whole unit.

One unit cannot scrum. Selling the excess would hand back the whole position, so
two is the smallest a position can be and still give a unit away.

### The determination table answers all six sectors

Before this entry the table held two rows, so five of the six sectors Coinbase
serves had no rule at all. Each one now has a Coinbase row.

```python
# src/trading/scrumming/sizing.py, in CITED_UNIT_RULES
CITED_UNIT_RULES: dict[tuple[str, str], str] = {
    (CLASS_CRYPTO, "coinbase"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "alpaca"): FRACTIONAL_UNITS,
    (CLASS_FOREX, "coinbase"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "coinbase"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "coinbase"): WHOLE_UNITS,
    (CLASS_INDICES, "coinbase"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "coinbase"): WHOLE_UNITS,
}
```

| sector | the rule | what the venue publishes |
| --- | --- | --- |
| Crypto | fractional | a spot pair sizes to eight decimal places |
| FX | fractional | a tokenised fiat pair is a spot pair |
| Stocks | whole | a share size must be a positive whole number outside the normal session |
| Commodities | whole | the dated contracts are indivisible; the tokenised metals are not, and their own step says so |
| Indices | whole | an index contract is indivisible |
| Futures and Perps | whole | a contract is indivisible |

### The venue's own record answers before the sector

A sector is not enough on its own. Coinbase puts a tokenised metal and a dated
contract in the same Commodities tab, and one of them divides while the other
does not. The market's own trading session decides it ahead of both, where the
caller names the moment the order is sized. The size step the venue publishes
for the market decides it, and the sector row answers only where the venue
published no step.

```python
# src/trading/scrumming/sizing.py, in market_unit_rule
def market_unit_rule(
    recorded: Any, asset_class: str = "", venue: str = "", moment_s: Any = None
) -> Optional[str]:
```

Driven on a made-up recording, with the home redirected and every outbound
socket refused:

| market | recorded step | sector row | the rule read |
| --- | --- | --- | --- |
| a dated metal contract | one whole unit | whole | whole |
| a tokenised metal | a hundred-millionth | whole | fractional |
| an equity the venue published no step for | none | whole | whole |
| a crypto pair | a hundred-millionth | fractional | fractional |

### The market's own session answers before its step

A US equity market takes a fraction of a share inside its normal hours and a
whole share outside them. The same market is therefore two size rules at two
hours of one day, and the step the venue publishes is the one its fractional
order carries. `session_for` names the session off the market's own record, and
the cited table answers only where the record carries none.

```python
# src/trading/scrumming/sizing.py, in session_for and session_unit_rule
def session_for(recorded: Any, asset_class: str, venue: str) -> Optional[str]:
def session_unit_rule(session: Optional[str], moment_s: Any) -> Optional[str]:
```

A US equity session wins wherever either source names it, so neither source
widens the hours the other restricts. A record carrying no session holds nothing
and demands nothing.

One market was driven through the order path twice, with the home redirected,
the transport raising on every call and no order sent. Its step is a hundredth
of a share, its minimum size a hundredth and its minimum cost ten dollars. The
order asked for 1.57 shares at six in the evening, New York time:

```
recorded session us_equity    rule whole        1.00 share, then held
recorded session continuous   rule fractional   1.57 shares, submitted
```

At eleven in the morning both answer 1.57 shares. A crypto market read 1.57
shares at both hours and in both runs, because its session gates no size.

### A bot reads its own sector rather than one fixed name

The order gate named one asset class for every bot. It now reads the class the
market recording holds for the symbol, and reads crypto where the recording
holds none, which is every market the recording was written for before the
sectors existed.

The following sentence is overtaken:

> It now reads the class the market recording holds for the symbol, and reads
> crypto where the recording holds none, which is every market the recording was
> written for before the sectors existed.

Now: it reads the class the market recording holds for the symbol, then the
class the bot's config names, else crypto. A restore gives a saved config that
names no class its venue's class (`src/exchange/api_access.py, in venue_class`).

```python
# src/trading/bot_container.py, in _asset_class
    def _asset_class(self, symbol: str) -> str:

# src/trading/bot_container.py, in guarded_place_order, at _rule
        _class = self._asset_class(symbol)
        _now = time.time()
        _rule = market_unit_rule(_rules, _class, self.config.exchange_id, _now)
        _sized = sized_order(_amt, _rule, _rules)
```

OVERTAKEN, and the sentence above the first code block on this page is kept as
written: "The flooring runs through `sized_order`, the one function the
Simulator and the Paper Trader size with." The flooring still runs there. What
changed is the rule handed to it: the symbol's own class on the bot's venue,
rather than crypto for every bot.

### An opening order carries two whole units or it is refused

A whole-unit market is traded only by a position large enough to give one unit
back. The gate refuses a buy that would open such a position below two units,
and the refusal names the market, the units the order carries, one unit's price
and what two units cost.

```
PRE-FLIGHT REJECTED: BUY <AAPL against the dollar>: a whole-unit position opens at 2 units and
this order carries 1. One unit prices at $100.00000000, so 2 units cost
$200.0000. API not called.
```

The refusal only reaches an order that would open the position. A bot already
holding units buys one at a time, which is what a cycle moves by default.

```python
# src/trading/scrumming/sizing.py, in WHOLE_UNIT_POSITION_MINIMUM
WHOLE_UNIT_POSITION_MINIMUM = 2

# src/trading/scrumming/sizing.py, in position_minimum_refusal
def position_minimum_refusal(
    symbol: Any, units: Any, price: Any, rule: Any, position_usd: Any
) -> str:
```

### A cycle moves the units the target delta justifies

The unit count a scrum sells is the target delta divided by one unit's price,
floored. Swept at a unit price of 100 dollars, from a target delta of nothing to
500 dollars in steps of 10, the count is 0 below 100, 1 from 100, 2 from 200, 3
from 300, 4 from 400 and 5 at 500. Every one of the 51 readings is a whole
number with no remainder above the module's grain, and the same sweep under the
fractional rule carries a fraction in 45 of the 51.

```python
# src/trading/scrumming/sizing.py, in sized_units
def sized_units(units: float, rule: str) -> float:
```

### What the whole-unit variant now trades

The variant was declared and nothing held it. It is held for a market whose own
rule reads whole, and a market that can be held in fractions keeps the refusal
it had.

`src/trading/scrumming/sizing.py, in variant_holds_market` takes a market's rules,
its sector, its venue, an optional price and a scrum excess in dollars, the
reference excess unless a bot passes its own, and answers True or False.

OVERTAKEN, and the comment it quotes is kept as written: the module recorded
that the whole-unit variant "waits on the scrum trigger's ruling". The ruling is
the specification quoted at the head of this entry. `VARIANTS_BUILT` now holds
the name as well, and `variant_holds_market` answers for every market exactly
what it answered before.

### Where the sizing mode lives

Nowhere. No bot field holds it. It is worked out at each use from the symbol's
recorded class, the bot's venue and the market's own recorded step, the same way
the session, the order types and the settlement delay are already worked out. A
stored copy would be a third answer that can disagree with both the venue and
the table after a venue changes a rule.

### What this entry does not reach

The screen that builds a bot does not yet offer whole-unit sizing or hide a
market whose unit price puts two units out of reach. A market read as whole on
the Market Inspector still shows the refusal it showed before in its tradeable
column, which reads `tradeable_answer` and not the built set. Both are the
wizard's row of the build order.

An equity order still carries no session metadata, and a futures position is
still read from a spot balance rather than from the futures endpoints. Those are
the sector-specific order paths, a later row again.

## 2026-10-08 - the whole-unit variant is built, and its opening size is the operator's

Nothing above this heading is deleted. Ten passages are corrected in place
because the running program contradicts them, and each correction stands where
the old sentence stood.

The variant was held for a whole-unit market and the set of built names did not
hold it. The set holds it now, so every reader of that set answers for a
whole-unit market the way the order path already acted on one. The set holds the
rolling position as well, which the section *The contract variant is built*
below records.

```python
VARIANTS_BUILT = frozenset(
    {
        VARIANT_NONE,
        VARIANT_LIMIT_ONLY,
        VARIANT_WHOLE_UNIT,
        VARIANT_ROLLING_POSITION,
    }
)
```

### No market changes hands differently

`variant_holds_market` reads the set first and the market's own step second, so a
market whose smallest order costs more than a scrum's excess is held only where
`market_unit_rule` reads whole. Driven over all 1,146 recorded Coinbase markets
with no venue asked and no order placed, the variant, the hold answer and the
sized amount are the same figures before the change and after it.

| market form | rows | variant | held | 3.5 units size to |
| --- | --- | --- | --- | --- |
| fractional step | 821 | `none` | yes | 3.5 |
| whole step, no date | 225 | `whole-unit position` | yes | 3.0 |
| dated contract | 100 | `rolling position` | no | 3.0 |

### The scan note stops naming a market it trades

`ata_spm.untradeable_markets` and `ata_spm.untradeable_note` read
`untradeable_reason` as their own test, so the Market Inspector's scan note named
every whole-unit market as read and not traded while the order path traded it.
Driven over the recording, the note names the 100 dated contracts and no others.

| the scan note | before | after |
| --- | --- | --- |
| markets named read and not traded | 325 | 100 |
| characters of note | 4,923 | 2,204 |

The Simulator's Trading Gate Activity is unchanged. `back_test.variant_line` reads
`variant_holds_market` and its 1,146 lines hash the same before and after, 1,046
trading and 100 not traded.

### The refusal reason a built variant needs

A market selecting the whole-unit name whose own step is a fraction is still
refused, and the old reason said the variant was not built. `untradeable_reason`
reads `variant_holds_market` now and carries
`WHOLE_UNIT_STEP_IS_A_FRACTION` for that market instead.

```python
WHOLE_UNIT_STEP_IS_A_FRACTION = (
    "the whole-unit position variant sizes whole units and this market steps in "
    "fractions, so no built variant sizes an order costing this much"
)
```

### Open Position At reaches the refusal

The wizard's Open Position At box writes `whole_unit_opening_units` and the
refusal read a constant, so the figure the operator set changed nothing.
`opening_position_minimum` reads that figure now, and
`BotContainer.guarded_place_order` hands it to `position_minimum_refusal`.

The constant is a floor the setting cannot lower. The platform's owner set two
units as the smallest a whole-unit position may be, quoted under *2026-10-04 -
every sector has a unit rule, and a whole-unit position opens at two units*, so
a figure of one unit still opens at two.

Driven on a recorded whole-step market at one hundred dollars a unit, with no
venue asked and no order placed:

| Open Position At | the engine's minimum | a buy of 2 units |
| --- | --- | --- |
| 0, the engine's own | 2 | reaches the venue |
| 5 | 5 | refused, and the message names five units at $500 |

### The contract variant is built

A dated contract trades, and the bot gets itself out before the date.
`expiry_close_decision` reads the bot's own close action, lead mode, lead figure
and horizon. `_tick_expiry_close` reads that answer on every tick and places the
order the close starts by itself, so a contract whose price never fires a scrum
no longer expires held. Only the buy is refused, and only inside the lead time.

```python
# src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_expiry_close
        if not decision["acts"]:
            return False
        if decision["action"] != EXPIRY_CLOSE_SELL_ALL:
            return False

        held = self._current_holdings
```

Driven on a recorded dated row at one hundred dollars a unit, with the home
redirected, no venue contacted and no order leaving the process. The same bot,
the same market, and the lead time set to eleven days:

| days to expiry | units held | what the tick does |
| --- | --- | --- |
| 3 | 5 | sells 5 units in one order |
| 40 | 5 | nothing; the ladder decides |
| 800 | 5 | nothing; beyond the horizon |
| 3 | 0 | nothing; no position to close |

A send the venue reports no fill for is not sent twice.
`_expiry_close_sent_units` holds the count that went out, and the close stands
down while the held count still equals it.

### The Simulator and the Paper Trader do not start the close

Both read `variant_holds_market` and `variant_refuses_sale`, and neither reads
`expiry_close_decision`. A dated contract now passes their buy, and no close
fires in either, so a dated position runs to its date in both. The platform's
owner deferred both surfaces until every variant is built.

## 2026-10-08 - a recorded market carries its session, its contract size and its quote step

A venue publishes three more facts per market, and the recording held none of
them. A recorded row now carries all three. The row's seven earlier keys are
unchanged.

```python
# src/exchange/base.py, in MarketRules
    quote_increment: Optional[float] = None  # quote units a cash amount steps by
    contract_size: Optional[float] = None  # base units one contract stands for
    session: Optional[str] = None  # the session name the venue publishes
```

Each value is read off the venue's own product record. The reader for each one
is named below, with the field the venue publishes it under.

| what the row carries | the venue's own field | the reader |
| --- | --- | --- |
| the step a cash amount moves by | the venue's own key, `quote_increment` on Coinbase | `quote_step` |
| the units one contract stands for | `contract_size` | `contract_units` |
| the session the market trades in | the venue's own key, `fcm_trading_session_details` on Coinbase | `market_session` |

### Why a quote step is a separate rule

A spot market buy reaches Coinbase as a cash amount, not as a count of units.
The venue rounds that amount by its own quote step. The recording held the price
step alone, because the connector library reads a product's price step first and
falls back to its quote step, so one recorded number could mean either. The
quote step is now read on its own and recorded beside the price step.

### Why a contract size is a separate rule

One contract can stand for a fraction of a unit. A count of contracts is then
not a count of units. The connector library reads this off a futures product and
reads nothing off a spot product, so the reader falls back to the venue's own
contract record.

```python
# src/exchange/ccxt_connector.py, in contract_units
    parsed = limit_to_float(held.get(CONTRACT_SIZE_FIELD))
    if parsed is not None:
        return parsed
    raw = held.get("info") or {}
```

### Which session a market trades in

An equity product trades the United States equity session. Coinbase takes a
market order for one only in regular hours, and takes whole shares alone in
every other session. A product carrying no session window takes an order at any
hour, which every spot pair and every perpetual does. A dated contract carries a
daily window, which is a moment and not a market rule, so no session name is
recorded for it.

```
equity product                             us_equity
no session window on the record            continuous
a daily window on the record               no name recorded
no session field on the record             no name recorded
```

The window itself is read off the same record, and the one place that answers a
market's hours answers from it
(`src/exchange/ccxt_connector.py, in market_session_window`).

### An absent rule and a rule of zero are different facts

A rule the venue did not publish is recorded as absent. A rule it published as
zero is recorded as zero. A reader of the recording tells the two apart.

| the venue published | on the row | read back |
| --- | --- | --- |
| no quote step | absent | absent |
| a quote step of zero | 0 | zero |
| no session | absent | absent |

### What was driven

Driven in one process with the home redirected to a scratch directory, every
socket to a venue refused, and no order placed. The three fields were written to
a scratch recording and read back out of it.

| the drive | the reading |
| --- | --- |
| the three fields written and read back | 6 markets, every value returned |
| every field of every live row read back | 1,146 rows, 6,876 values, 0 lost |
| a row written before the three fields | every earlier value kept, the three absent |
| a market read answering nothing | 0 rows written, 1,146 recorded rows stand |
| every order decision, the fields set against unset | 1,146 markets, 37,818 answers, 0 moved |

### What this changes on screen

Nothing yet. The three values are recorded and no screen draws them. The live
order path reads a recorded session through `session_for` and a recorded
contract size through `contracts_for_units`, so both reach an order today.
`BotContainer._get_market_rules` reads the recorded session first, the
precedence it already takes for a recorded order type.

### The price-step sentence this entry overtakes

The 2026-09-25 entry on the price step quotes a five-line copy of the carrier
and says a venue publishes three order rules. The carrier now holds ten rules
and a read flag. Every sentence of that entry stands as written.

## 2026-10-08 - a contract's size sizes the order

One contract can stand for a fraction of a unit. The venue's size field names a
count of contracts, and a count of units is then not the number to send. The
order path divides the unit count by the contract's own size before it sends
anything.

`src/trading/scrumming/sizing.py` - the two counts

```python
def contracts_for_units(units: float, contract_size: Optional[float]) -> float:
def units_for_contracts(contracts: float, contract_size: Optional[float]) -> float:
```

### Which count the venue's size field carries

Coinbase describes the order body's size as the amount of the first asset in the
pair. Its position endpoint and its close endpoint both call a futures size a
count of contracts. The two readings meet at one market shape: the venue's step
for a contract market is one contract, so the size field carries contracts and
the step floors contracts.

The venue's own sentences are quoted in
`docs/audits/2026-10-08_coinbase_sector_order_formats/REPORT.md`.

The connector library maps the venue the same way. Its order writer puts the
amount into the venue's size field with nothing in between, and its position
reader reports a count of contracts beside the contract size.

```
coinbase.create_order      base_size written straight from amount
coinbase.parse_order       filled read from filled_size
coinbase.parse_position    contracts from net_size, contractSize beside it
```

### Where the division sits

`BotContainer.guarded_place_order` divides the unit count into contracts, then
hands the contract count to `sized_order`. The step and the minimum the venue
publishes for a contract market are both counts of contracts, so they are
measured against the contract count. The dollar checks stay in units. The
smallest order value multiplies the smallest contract count by the contract
size before the price, so the variant test and every floor read one figure.
The whole-unit position floor counts one unit as one base unit.

Code: `src/trading/scrumming/sizing.py, in smallest_amount_units`

```mermaid
flowchart TD
    A[the venue publishes a contract size] --> B[contract_units reads it]
    B --> C[market_rules writes MarketRules.contract_size]
    C --> D[rules_row records it on the row]
    D --> E[recorded_rules reads the row back]
    E --> F[contracts_for_units divides the unit count]
    F --> G[sized_order floors the contract count onto the step]
    G --> H[place_order receives a contract count]
```

### An absent contract size divides nothing

A contract size the venue did not publish is absent, and absent is not one. For
sizing, absent means the size field already carries units. Nothing divides and
the amount is unchanged.

`contract_size_divides` reads False for an absent contract size and False for a
published zero, which no division can use. A published zero stays
distinguishable from absent on the recorded row.

| the venue published | the order path divides by |
| --- | --- |
| no contract size | nothing; the unit count is sent |
| a contract size of one | nothing; one contract is one unit |
| a contract size of a hundredth | a hundredth; 5 units send 500 contracts |
| a contract size of zero | nothing; no division can use it |

### What the operator reads

A market with a contract size writes one more line before the order goes out. It
names the contract count, the unit count and the units one contract stands for.
The two size refusals and the step notice carry the same sentence, so a refused
order says which count fell short.

```
SIZED IN CONTRACTS: BUY <market> names 500.0000000000 contracts on a size step
of 1.0. One contract stands for 0.01 units, so 5.0000000000 units name
500.0000000000 contracts.
```

A market with no contract size writes no such line. Its order lines read exactly
as they read before.

### What the contract size was driven against

Driven in one process with the home redirected to a scratch directory, the
transport replaced by one that raises, and no order sent. The recording was read
and never written; its modification time is the same before and after every run.

| the drive | the reading |
| --- | --- |
| one contract market, 5 units, a contract size of one | 5 contracts |
| the same market, 5 units, a contract size of a hundredth | 500 contracts |
| the same market, 0.0137 units, a contract size of a hundredth | 1 contract, floored from 1.37 |
| a spot market with no contract size, 5 units | 5 units before, 5 units after |
| the expiry close selling a 5 unit position, a contract size of a hundredth | 500 contracts |
| the same close with no contract size and with a contract size of one | sends 5 in both |
| every order decision over the whole recording | 1,146 markets, 27,504 answers, 0 moved |
| the same decisions with a hundredth set on three sectors | 4,382 answers moved, 199 markets |
| the arithmetic over 15 contract sizes and 11 unit counts | 165 pairs, 0 faults either way |

The two whole-recording rows are a pair. The recording carries no contract size
on any of its 1,146 rows, so nothing moves. The same reading, run against a
contract size set on the futures, commodities and indices rows, moves 4,382 of
27,504 answers across 199 markets, and every mover sits in those three sectors.
Crypto, stocks and forex moved nothing in either run.

The arithmetic row swept every pair of 15 contract sizes against 11 unit counts.
A contract under one unit raised the count in all 55 of its pairs, a contract
over one unit lowered it in all 33, and `units_for_contracts` returned every one
of them to the unit count it started from.

### What a contract size changes on screen

Nothing yet. No row of the live recording carries a contract size, because the
running build predates the field. The futures and commodities markets move once
a build carrying the field records the venue again.
## 2026-10-08 - an equity order names the one size shape its product permits

One equity market takes three different size shapes at three hours of one day.
Coinbase publishes a permission per side and per shape on every equity product,
and the recording held none of them. A recorded row now carries both sides, and
the order path names the shape that is left.

`src/exchange/base.py`, in `MarketRules` - the two sides

```python
    buy_size_shapes: Optional[frozenset] = None  # size shapes a buy may name
    sell_size_shapes: Optional[frozenset] = None  # size shapes a sell may name
```

### The three shapes a size field takes

A size is a count of whole units, a count carrying a fraction, or a cash amount
in the quote currency. `SIZE_SHAPES` in `src/trading/scrumming/sizing.py` holds
the three names and nothing else. A name outside the three is no shape, so a
corrupt recorded value widens nothing.

```
whole units          a positive whole count of the asset
fractional units     a count carrying a fraction, floored onto the venue's step
cash amount          an amount of the quote currency, not a count
```

### Where the permission is read

The venue names the permission on the product itself. Its own reply carries one
flag per side and per shape, and the connector library keeps the whole reply
beside the parsed record. `equity_size_shapes` reads the flags off that reply.

| the venue's own flag | the side | the shape it permits |
| --- | --- | --- |
| `buy_whole_shares` | buy | whole units |
| `buy_fractional_shares` | buy | fractional units |
| `buy_notional` | buy | cash amount |
| `sell_whole_shares` | sell | whole units |
| `sell_fractional_shares` | sell | fractional units |
| `sell_notional` | sell | cash amount |

A flag carries only a true or a false. Any other value is a reply this reader
does not recognise, and it names no shape.

### Which shape one order names

Two things narrow the choice. The product's permission set names what the
product allows, and the market's own session narrows that to whole units outside
normal hours. `permitted_order_shape` answers the one shape both leave, reading
the finest count first.

```
the product permits          the hour            the order names
all three shapes             normal hours        fractional units
all three shapes             outside them        whole units
whole shares only            normal hours        whole units
fractions only               outside them        nothing; refused
```

The finest count comes first so a product that allows a fraction keeps the step
the venue published for it. The engine turns a whole-unit market buy into an
immediate-or-cancel limit, because a spot market buy here names a cash amount.
An equity product takes a market order that names whole shares, so that order
reaches it as the equity market order below.

### The equity fields an order carries

Coinbase's create-order page, read 2026-12-24, names `equity_order_metadata` as
the field that selects "the trading session and time in force" for an equity,
and pairs them: "Use MARKET_GFD with market_market_ioc, or LIMIT_GFD/LIMIT_GTC
with limit_limit_gtc." It names no immediate-or-cancel limit for an equity.
Every equity order carries the field with the normal session, which is the
page's default and the only session the order path sends in.

| the order the engine names | what Coinbase receives |
| --- | --- |
| a limit order | `limit_limit_gtc` with `LIMIT_GTC` |
| a market order | `market_market_ioc` with `MARKET_GFD` |
| an immediate-or-cancel limit | `market_market_ioc` with `MARKET_GFD`, sized in whole shares |

The equity products come from the products route's equity page, which the
library's own market load never asks for. `get_markets` adds each one to the
library's market map, so an order resolves the product's own id. Driven through
the order path with no request sent: 10 of 10 equity orders went out in these
shapes, and 2 orders outside regular hours were held.

Code: `src/exchange/ccxt_connector.py, in COINBASE_EQUITY_ORDERS`; `src/exchange/ccxt_connector.py, in equity_order`; `src/exchange/ccxt_connector.py, in CCXTConnector._join_sector_records`

### A product that supports no fraction of a share

Coinbase's List Public Products page, read 2026-12-24, gives
`equity_product_details.fractionable` as "Whether the product supports
fractional-share trading". Where it reads False, the product's recorded size
step is one whole share in place of its published 0.00001, so a share that costs
more than the excess trades under Whole Unit Scrumming. Where it reads True, the
product keeps its published step. Driven through the order path with no request
sent: a $500 product reading False read Whole Unit Scrumming and sent whole
shares, and a $500 product reading True read Stock Scrumming and sent 2.5
shares.

Code: `src/exchange/ccxt_connector.py, in equity_size_step`

### An absent permission is not a refusal

A product that publishes no permission set is a different fact from one that
publishes a set allowing nothing. The first is recorded as absent and sizes
exactly as it sized before. The second is recorded as an empty list and every
order into it is refused.

| the venue published | on the row | what sizing does |
| --- | --- | --- |
| no permission set | absent | the session and the step size the order |
| a set allowing nothing | an empty list | every order of that side is refused |
| a set allowing a shape | the shape names | that shape sizes the order |

### What a refused order says

A refusal names the permission, never the step. `size_shape_refusal` writes one
of three sentences, and each one names the cause the operator can act on.

```
PRE-FLIGHT REJECTED: BUY <market> 1.5700000000: the venue's own permission set
for this product names no buy size shape, so no whole unit, no fraction and no
cash amount may be named. The market is still read and still charted. API not
called.

PRE-FLIGHT REJECTED: BUY <market> 1.5700000000: the venue permits fractional
units on a buy of this product, and its us_equity session takes a whole unit
alone at this hour, so no shape is left to name. The market is still read and
still charted. API not called.

PRE-FLIGHT REJECTED: BUY <market> 1.5700000000: the venue permits a cash amount
alone on a buy of this product, and cash-amount order is not built: a market
sized by a cash amount in the quote currency. The market is still read and still
charted. API not called.
```

The third sentence names a product that allows a cash amount and nothing else.
The bot names a count of units, so no built variant sizes such an order. That is
the cash-amount variant, which has no caller.

### The variant this market selects

`venue_variant` answers a sixth name for a market whose record publishes a
permission set, and `VARIANTS_BUILT` holds it. The name says what it absorbs, as
the other five do.

```python
VARIANT_PERMITTED_SHAPE = "permitted-shape order"

VARIANTS_BUILT = frozenset(
    {
        VARIANT_NONE,
        VARIANT_LIMIT_ONLY,
        VARIANT_WHOLE_UNIT,
        VARIANT_ROLLING_POSITION,
        VARIANT_PERMITTED_SHAPE,
    }
)
```

### The path from the venue's reply to the size

```mermaid
flowchart TD
    A[the venue publishes equity_trading_flags on the product] --> B[equity_size_shapes reads one flag per side and shape]
    B --> C[market_rules writes buy_size_shapes and sell_size_shapes]
    C --> D[rules_row records both as sorted lists]
    D --> E[recorded_rules reads them back as sets]
    E --> F[permitted_order_shape names the shape the set and the session leave]
    F --> G[market_unit_rule answers the rule that shape sizes under]
    G --> H[sized_order floors the amount onto the venue's step]
    H --> I[place_order receives the count]
```

### What the size shape was driven against

Driven in one process with the home redirected to a scratch directory, the
transport replaced by one that raises, and no order sent. The recording was read
and never written; its modification time is the same before and after every run.

| the drive | the reading |
| --- | --- |
| one equity market, normal hours, all shapes permitted | 1.57 units, a market order |
| the same market outside normal hours | 1 whole unit, then held |
| the same market, normal hours, whole shares only on a buy | 1 whole unit, a limit order |
| a buy of 1.57 opening a position under whole shares only | refused at two units |
| a buy of 2.4 opening a position under whole shares only | 2 whole units |
| a sell of 1.57, all shapes permitted | 1.57 units |
| a sell of 1.57, whole shares only on a sell | 1 whole unit |
| a permission set allowing nothing | refused, naming the permission |
| a product the venue marks not tradable | refused, naming the permission |
| a permission set allowing a cash amount alone | refused, naming the cash shape |
| fractions only, outside normal hours | refused, naming both causes |
| the venue's own reply through the recording to the order | 1 whole unit on a buy, 1.57 units on a sell |
| every order decision over the whole recording | 1,146 markets, 27,504 answers, 0 moved |
| the same decisions with a whole-unit permission on the equity rows | 528 answers moved, 33 markets |

The last two rows are a pair. No row of the live recording carries a permission
set, so nothing moves. The same reading, run against a whole-unit permission set
written onto the 33 recorded equity rows, moves 528 of 27,504 answers, and every
mover sits in those 33 markets.

### What a permitted shape changes on screen

Nothing yet. No row of the live recording carries a permission set, because the
running build predates the field. The 33 recorded equity markets size by their
own permission once a build carrying the field reads Coinbase again.

### Which of Coinbase's six sectors are complete

Five of the six now have every order form their market shape needs. Forex has no
published order route on this venue, so its recorded markets are crypto spot
markets and the first row covers them.

| sector | the shape it needs | complete |
| --- | --- | --- |
| crypto | a count of units, a fraction or a whole one | yes |
| stocks | the shape its session and its permission leave | yes |
| futures and perpetuals | a count of contracts on a dated market | yes |
| commodities | a count of contracts, or a count of units | yes |
| indices | a count of contracts | yes |
| forex | no published order route on this venue | no route to build |

### The two counts this entry corrects

Two sentences above carry the number of variant names. Both are corrected where
they stand, because the program now holds a sixth name.

## 2026-10-08 - Robinhood's crypto sector reaches an order, and its other sectors do not

Robinhood is the one crypto venue ccxt does not carry, beside the sixteen ids
`SUPPORTED_EXCHANGES` holds.
`'robinhood' in ccxt.exchanges` answers False on `ccxt` 4.5.85, so no
`CCXTConnector` can reach it and the connector is hand-written.

```python
# src/exchange/robinhood_connector.py, in RobinhoodCryptoConnector
class RobinhoodCryptoConnector(ExchangeInterface):
```

### Which of Robinhood's sectors the program reaches

One of six. Robinhood sells a product in all six sectors and publishes a
programmatic order route for four of them. Three of those four are reachable
only through the Robinhood Trading MCP, and the program holds no client for it.

| sector | Robinhood's own route | reached today |
| --- | --- | --- |
| crypto | the signed Crypto Trading API | yes |
| stocks | `place_equity_order` on the Trading MCP | no client for the protocol |
| indices | `place_option_order` on the Trading MCP | no client for the protocol |
| commodities | a fund share through `place_equity_order` | no client for the protocol |
| forex | no published order route | no route to build |
| futures and perpetuals | no published order route | no route to build |

Every verdict is read from Robinhood's own pages, quoted with its URL, in
[../audits/2026-10-08_robinhood_order_interface/REPORT.md](../audits/2026-10-08_robinhood_order_interface/REPORT.md).

### The equities route is a program gap, not a venue limit

Robinhood publishes an equities order route and names its address. The route is
the Trading MCP at `https://agent.robinhood.com/mcp/trading`, it speaks
JSON-RPC over HTTP, and it publishes `place_equity_order`,
`get_equity_positions`, `get_equity_quotes`, `get_equity_orders`,
`get_equity_tradability`, `review_equity_order` and `cancel_equity_order`. The
reason the program does not place an equity order on Robinhood is that no
module here speaks that protocol and no account token exists to speak it with.

The same route carries the price history a bot sizes against, so the sector
needs no second data source. `get_equity_historicals` answers OHLCV bars over a
time range, and the route publishes fourteen equity tools in all, the rest of
them research reads.

| what the route takes | where it stands |
| --- | --- |
| a Robinhood MCP account | the operator opens it; nothing in software substitutes |
| an OAuth bearer token for that account | granted in a browser, once per connection |
| a JSON-RPC client over HTTP | no module in this tree provides one |
| a `BrokerBase` subclass and a `BROKER_CONNECTORS` row | neither exists for this venue |

The sign-in shape the token needs is already in the product and already
approved. `src/trading/ata_spm_signin.py`, in `LoopbackReceiver`, binds
`127.0.0.1` only and serves the one RFC 8252 redirect its venue's own
documentation accepts, and `new_verifier` and `code_challenge` in the same
module build the PKCE pair. Market Inspector reaches it through
`src/gui/sign_in_view.py`, in `sign_in_session`. An equities sign-in is a new
route on that mechanism, not a new mechanism.

No waitlist and no programme gates the route. Robinhood's own onboarding page
states the one condition: *"To trade with an external agent, you must open a
Robinhood MCP account specifically for your external agent."* That account is a
self-directed individual investing account, it holds only the funds moved into
it, and an agent connected to it reaches no other Robinhood account.

One venue default matters before any order is sized. Robinhood turns trade
approvals **off** by default for an external agent, so an order this program
sent would reach the market with no second pair of eyes. Its page states it:
*"Trade approvals are turned on by default for Robinhood Agents (built-in
agents), and are turned off by default for MCP accounts (external agents)."*
A unit that builds the order path reads that setting back before it sizes
anything.

The sector rows this extends, each read from Robinhood's own pages, are in
[../audits/2026-10-09_robinhood_reachable_sectors/REPORT.md](../audits/2026-10-09_robinhood_reachable_sectors/REPORT.md).

### Why it is a crypto connector and not a broker one

`BrokerBase` in `src/stocks/broker_base.py` declares an order with no client
order id and answers a `StockOrder`. Robinhood's crypto order body requires a
client order id as a valid UUID, and the order path asks for one on every
submission, so the equities contract cannot carry a Robinhood crypto order.

```python
# src/trading/bot_container.py, in guarded_place_order, at the submitting call
            order = await self.exchange.send_order(
                symbol,
                side,
                order_type,
                amount,
                price,
                client_order_id=_coid,
                hold_reason=partial(self.order_refusal, _watch),
            )
```

### Where the venue id is read

The crypto sector reads two registries now. `SUPPORTED_EXCHANGES` still holds
fifteen `ccxt` ids and gains nothing, and `CRYPTO_CONNECTORS` holds each venue
whose connector is written by hand.

```python
# src/gui/main_tabs/asset_class_surface.py, in crypto_venues
    return ccxt_crypto_venues() | written_crypto_venues()
```

`venue_classes` answers `crypto` alone for this venue, because
`EXTRA_VENUE_CLASSES` holds no row for it and `EQUITY_VENUES` does not name it.
A sector with no order route is not listed.

### The order body the venue receives

Four fields and the configuration object the order type requires. A market
order and a limit order both name a count of the asset through
`asset_quantity`, so the units the venue credits are the units the scrum asked
for.

```python
# src/exchange/robinhood_connector.py, in order_body
    return {
        "symbol": named,
        "client_order_id": client_order_uuid(client_order_id),
        "side": OrderSide(side).value,
        "type": kind,
        ORDER_CONFIG_KEYS[kind]: config,
    }
```

### The cash amount this venue publishes and the bot does not name

Robinhood permits `quote_amount` in place of `asset_quantity` on all four of its
order configurations. `pair_rules` records both shapes, so
`permitted_order_shape` answers `SHAPE_FRACTIONAL_UNITS` and the order names a
count. `VARIANT_CASH_AMOUNT` stays outside `VARIANTS_BUILT`, because no
Robinhood market permits a cash amount alone and nothing selects the variant.

```python
# src/trading/scrumming/sizing.py, at VARIANTS_BUILT
#: The variants the running program holds. ``VARIANT_CASH_AMOUNT`` has no caller.
```

### How a request is signed

`signed_headers` answers the three headers Robinhood requires, over the API
key, the timestamp, the path, the method and the body, with the body omitted on
a request that carries none. The signature is Ed25519 and `signature` reads the
stored key as a base64 seed.

```python
# src/exchange/robinhood_connector.py, in signed_message
    return f"{api_key}{timestamp}{path}{str(method).upper()}{body or ''}"
```

A locally generated key signs the message and its public half verifies the
result, and the same signature fails against a message of one extra character.
Whether Robinhood's own host accepts the message is unproved: that needs a
request, a key and an account, and none exists.

### What reads and what refuses

`place_order` is the only method that builds a request. Every read method raises
`RobinhoodPathUnpublished`, because Robinhood publishes the two order paths and
no read path, so a price, a book, a candle, a balance, an order status and a
cancel all answer the same refusal. `get_markets` raises the same refusal until
`record_pairs` holds a trading-pair record.

| the condition | what happens |
| --- | --- |
| no key and no private key stored | `RobinhoodOrderRefused`, nothing signed |
| a symbol holding no pair record | `RobinhoodOrderRefused`, nothing signed |
| a pair reading `is_api_tradable` False | `RobinhoodOrderRefused`, still charted |
| an immediate-or-cancel order | `RobinhoodOrderRefused`, no such time in force |
| a market order on a held pair | a signed POST to the order path |

### What the Robinhood order was driven against

No request reached Robinhood. The runtime home was redirected to a scratch
directory, `_send` was replaced by a recorder that raises, and the real
recording's modification time was the same before and after.

A scrum of $25 of excess on a market at $0.21436 reached the transport as
`asset_quantity` of `116.63` against a size step of `0.000001`. Raising the
excess to $50 and to $100 doubled and quadrupled that count. An order with no
key stored and an order on an unlisted market each handed the transport nothing.

Every recorded market was read through the order path before and after this
change: 1,146 markets, 28 readings each, 32,088 answers, and 0 moved. The same
reading taken against one deliberately changed comparison in `recorded_unit_rule`
moved 4,184 answers across 726 markets, so a zero from it is a reading and not a
silence.

### What is not built

A Robinhood bot is created and charted and starts holding no market.
`MainWindow._connect_exchange_for_bot` reads `broker_connector_class` and then
`crypto_connector_class`, so the Robinhood connector is constructed from the
window on a Start press. The venue's own trading-pair path is also unpublished, so
nothing fetches a market list.

### The three paths a Start press can take

One press, three connector paths, and the venue id picks one.
`src/gui/main_window.py`, in `_connect_exchange_for_bot` reads the two class
registries in order and falls through to the trading library.

| the venue id answers | the path | what is constructed |
| --- | --- | --- |
| `broker_connector_class` | `_connect_broker_for_bot` | the `BrokerBase` subclass named for the venue |
| `crypto_connector_class` | `_connect_written_crypto_for_bot` | the hand-written `ExchangeInterface` subclass named for the venue |
| neither | the rest of `_connect_exchange_for_bot` | `CCXTConnector`, which asks the trading library for the venue |

```python
# src/gui/main_window.py, in _connect_exchange_for_bot
            if broker_connector_class(eid) is not None:
                return self._connect_broker_for_bot(bot)

            if crypto_connector_class(eid) is not None:
                return self._connect_written_crypto_for_bot(bot)
```

Each path reuses the one connector held for the venue, so a second bot on a
venue holds the object the first bot built. `_live_connector` answers the held
connector while it reports connected and releases it otherwise, and `_held_broker`
answers the held broker whether or not its session is open.

```mermaid
flowchart TD
    A[Start pressed on a bot row] --> B[_on_bot_command, command start]
    B --> C[_connect_exchange_for_bot]
    C --> D{broker_connector_class answers a class}
    D -->|yes| E[_connect_broker_for_bot]
    D -->|no| F{crypto_connector_class answers a class}
    F -->|yes| G[_connect_written_crypto_for_bot]
    F -->|no| H[CCXTConnector, then sync_connect]
    E --> K[bot.exchange is the connector]
    G --> K
    H --> K
    K --> L[bot.start scheduled]
```

### What the hand-written crypto path does and does not read

`_written_crypto_credential` reads the venue's stored row and decrypts three
values: the API key, the signing key, and the account number the order path
takes. `connect` holds all three and sends nothing, so `is_connected` reports
whether a credential is held and not whether the venue answered.

The path calls no read method. Robinhood publishes no market list path and no
balance path, so a Robinhood bot starts with no market rules recorded and no
balance checked, and `src/trading/bot_container.py`, in `guarded_place_order`
sizes against the rules `record_pairs` records.

Three refusals, each naming its own case, and none of them constructs a
connector.

| the condition | what the status line says |
| --- | --- |
| no API key or no signing key stored | `No API credentials for Robinhood. Add them in Settings. No connector was built.` |
| the connector holds no credential after `connect` | `The Robinhood connector holds no credential, so no request can be signed.` |
| no registry names a class for the venue id | `Exchange <id> not found in settings. Add it in Settings first.` |

### What the Start press was driven against

No venue was contacted. The runtime home was redirected to a scratch directory,
every off-machine socket connect raised, `CCXTConnector.sync_connect`,
`AlpacaConnector.open_session` and `RobinhoodCryptoConnector._send` were each
replaced by a call that raises, and each replacement was shown to raise before
the first press. The real recording's modification time was the same before and
after.

A Start press on a Robinhood bot built a `RobinhoodCryptoConnector`, set it as
the bot's `exchange`, handed it to `BotManager.set_connector`, and scheduled
`bot.start`. Two bots on the venue held one connector carrying both their
symbols; with the reuse removed, the same reading gave two connectors carrying
one symbol each. The ccxt press and the broker press each read the same seven
lines before and after, and the Robinhood press was the one reading that moved.

## 2026-10-10 - Robinhood's five reachable sectors, and the one that is not

Robinhood reaches five of the six sectors, and four of those five share one
route. The crypto sector has its own signed interface. The futures and
perpetuals sector has no route at all.

| sector | the instrument | the route | what is missing |
| --- | --- | --- | --- |
| crypto | the pair itself | the signed Crypto Trading API | the candles, and five reads the connector refuses |
| stocks | the share | `place_equity_order` on the Trading MCP | a client for the protocol, and the operator's account |
| commodities | a fund share | `place_equity_order` on the Trading MCP | the same two |
| indices | an index fund share | `place_equity_order` on the Trading MCP | the same two |
| forex | a currency fund share | `place_equity_order` on the Trading MCP | the same two |
| futures and perpetuals | a contract | none published | the venue's own route |

Every verdict is read from Robinhood's own pages, quoted with its URL, in
[../audits/2026-10-10_robinhood_sector_translation/REPORT.md](../audits/2026-10-10_robinhood_sector_translation/REPORT.md).

### Robinhood publishes a specification, and it carries six read paths

The crypto documentation page serves a shell and hands the real document to
`JSON.parse` inside its own script. That document is an OpenAPI description of
fourteen paths, and six of them are reads the engine needs.

```
the market list        the trading-pairs path, both API versions
the quote              the best-price path, both versions
the execution estimate the estimated-price path, both versions
the position           the holdings path, both versions
the buying power       the accounts path, both versions
the fill and status    the orders read, both versions, filtered by id or state
the candles            no path, on either of this venue's two routes
```

OVERTAKEN, quoted whole:

> "`place_order` is the only method that builds a request. Every read method
> raises `RobinhoodPathUnpublished`, because Robinhood publishes the two order
> paths and no read path, so a price, a book, a candle, a balance, an order
> status and a cancel all answer the same refusal."

True today: every read method still raises that refusal, and the reason given
for it is wrong. Robinhood publishes a path for seven of the eight endpoints
those methods name. The candle is the one exception, and that refusal is
correct. The refusal text itself is the owed repair, named in the report above
beside the five reads the connector should make instead.

### The candles are the venue's limit, and the detour is already in this tree

Robinhood publishes no crypto candle endpoint. The agent route publishes a
history tool for equities, for options and for indexes, and none for crypto, so
the absence is a reading rather than a gap in the search.

A candle source separate from the order venue already runs here. The Simulator
reads one, and the default indicator timeframe sits inside the table it serves.

```python
# src/trading/stone_tablets/ra_fetcher.py, in CoinbasePublicCandles
    GRANULARITY_S: dict[str, int] = {"1d": 86_400, "1h": 3_600, "5m": 300}
```

The price history would come from one venue and the fill from another. The
sizing price still comes from Robinhood, through its published best-price read,
so the venue that executes keeps authority over the money.

### A market order takes a unit count and nothing else

Robinhood's market configuration publishes one size field. Its three other
configurations publish two.

```
market_order_config, both versions   asset_quantity
limit_order_config                   asset_quantity or quote_amount
stop_loss_order_config               asset_quantity or quote_amount
stop_limit_order_config              asset_quantity or quote_amount
```

OVERTAKEN, quoted whole:

> "Robinhood permits `quote_amount` in place of `asset_quantity` on all four of
> its order configurations."

True today: three of the four. The market configuration names a unit count
alone. No order changes, because `permitted_order_shape` answers the unit count
and the cash-amount variant has no caller. It would matter the moment that
variant is built.

### The route the four equity-side sectors share

One endpoint, and Robinhood's own metadata names the whole sign-in shape. The
challenge method it requires is the one this tree already produces.

```
the endpoint                     https://agent.robinhood.com/mcp/trading
authorization_endpoint           https://robinhood.com/oauth
token_endpoint                   https://api.robinhood.com/oauth2/token/
registration_endpoint            the agent host's own register path
code_challenge_methods_supported S256
token_endpoint_auth_methods      none, so the program holds no secret
```

```python
# src/trading/ata_spm_signin.py, in code_challenge
    digest = hashlib.sha256(str(verifier).encode("ascii")).digest()
    return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")
```

Two costs the operator does not pay on this route, in the venue's own words.
Its token charges apply "only to agents hosted on Robinhood, not external
agents". Its application subscriptions are "only accessible by agents hosted by
Robinhood".

### An index option places an order and accumulates nothing

Every completed cycle ends holding more of the asset. A cash-settled contract
holds no units, so at expiry it becomes cash and the position is gone.
Robinhood's own page states both facts: index options "don't have underlying
shares", and they are "settled in cash".

OVERTAKEN, quoted whole:

```
| indices | `place_option_order` on the Trading MCP | no client for the protocol |
```

True today: that tool is published and it reaches an order. It reaches no
accumulation. The accumulating route for this sector is an index fund share
through `place_equity_order`, which is the commodities row's route.

### Forex has no spot product, and a currency fund share is the door

Robinhood sells currency exposure only as a futures contract and publishes no
forex order route. A currency fund share is a fund share, and the venue's own
page puts funds beside stocks on the equity route, so the sector reaches an
order the same way commodities does.

OVERTAKEN, quoted whole:

```
| forex | no published order route | no route to build |
```

True today: no spot forex route exists, and the fund-share route does. Robinhood
publishes no list of its funds by category, so this sector's symbols are
confirmed one at a time by `get_equity_tradability` rather than enumerated.

One tool name is a trap. `get_currency_pairs` sits under the page's own Crypto
heading and its published description reads "List Robinhood-supported crypto
assets". A reading keyed to the name would offer this venue under forex, where
it can place nothing.

### Futures and perpetuals: no, today, and the venue says so

The agent route names the three asset classes an agent may order, and futures is
not among them. Robinhood's own launch announcement names futures among what is
"coming soon", so the venue states both that the route is absent and that it
intends to open it. No perpetual product is published anywhere that was read.

The program already holds the variant an expiring market needs, in
`VARIANT_ROLLING_POSITION`, and 74 of Coinbase's own futures rows select it.
Nothing is missing here except the venue's route.

### Three sectors of the mirror select a built variant

A sector's variant is read off one market's own recorded rules, never off the
sector. Over Coinbase's 2,148 recorded rows, 1,100 select a variant written for
them.

```
crypto         none 896
stocks         permitted-shape order 1000   none 25   rolling position 8
futures_perps  none 94                      rolling position 74
commodities    none 7                       rolling position 18
forex          none 20
indices        none 6
```

So no Robinhood sector needs a new variant. A fractional market selects the
permitted-shape variant, a whole-share market selects the whole-unit variant,
and an expiring market selects the rolling-position variant. All three sit
inside `VARIANTS_BUILT`.
## 2026-10-10 - Robinhood answers a market list from its published trading-pair path

Robinhood publishes a trading-pair path on two API versions.
`src/exchange/robinhood_connector.py`, at `TRADING_PAIRS_PATH` holds the first
and `TRADING_PAIRS_PATH_FEE_TIERS` holds the second. `get_markets` reads one of
them, follows every page, and answers one `AssetInfo` per market. A Robinhood
bot now starts holding the markets the venue serves.

### Where the paths were read

The pages at `https://docs.robinhood.com/crypto/trading/` serve a 23,678-byte
shell with no endpoint text in it. The real content is the OpenAPI document
inside `https://docs.robinhood.com/_next/static/chunks/pages/crypto/trading-b3a861110e68c0f85423.js`,
an 84,271-byte script. A reader that stops at the served markup records a false
absence. The script names both paths, their parameters and their response
schemas.

### The market list sentences, overtaken

OVERTAKEN, quoted whole:

> "`get_markets` raises the same refusal until `record_pairs` holds a
> trading-pair record."

> "The venue's own trading-pair path is also unpublished, so
> nothing fetches a market list."

> "Robinhood publishes no market list path and no
> balance path, so a Robinhood bot starts with no market rules recorded and no
> balance checked, and `src/trading/bot_container.py`, in `guarded_place_order`
> sizes against the rules `record_pairs` records."

True today: Robinhood publishes the trading-pair path and `get_markets` reads
it. It publishes a holdings path too, and `get_balances` reads that.
`record_pairs` has a caller, and that caller is `get_markets`.

OVERTAKEN, quoted whole:

> "Every read method raises
> `RobinhoodPathUnpublished`, because Robinhood publishes the two order paths and
> no read path, so a price, a book, a candle, a balance, an order status and a
> cancel all answer the same refusal."

True today: Robinhood publishes a read path for a price, a book, a balance, an
order status and a cancel, on both API versions. Each of those five now reads
one. A candle is the single exception, and `get_ohlcv` reads
`CoinbasePublicCandles` for it.

### Which path one read takes

`trading_pairs_path` picks the path, and it picks it the way `orders_path`
picks the order path. An account number held makes both read the fee-tier
version. No account number held makes both read the first version. The two
stay on one version, so the record that sizes an order comes from the same
version that takes it.

```python
# src/exchange/robinhood_connector.py, in trading_pairs_path
    if not str(account_number or "").strip():
        return TRADING_PAIRS_PATH
    return TRADING_PAIRS_PATH_FEE_TIERS
```

### What the venue publishes for one read

Robinhood's own document carries each figure below. The method is `get` on both
paths, the server is `https://trading.robinhood.com/`, and the security is the
three signed headers `signed_headers` already builds.

| what | the published figure |
| --- | --- |
| summary | `Get Crypto Trading Pairs` on the first path, `Get Trading Pairs` on the second |
| parameter `symbol` | optional, repeated, upper case; `?symbol=BASE-QUOTE&symbol=BASE-QUOTE`, with two crypto-dollar pairs as its example |
| no `symbol` sent | "this endpoint will return all tradable currency pairs" |
| parameter `limit` | optional page size; "Maximum value is determined by system configuration" |
| parameter `cursor` | optional; the value taken from `next` or `previous` |
| response `results` | "The list of response items for the current cursor" |
| response `next` | "URI for the next page of results. Null if there are no more pages." |
| rate limit | 100 requests a minute per account, 300 in bursts |

`PAGE_RESULTS_KEY` and `PAGE_NEXT_KEY` hold the two response keys.
`RATE_LIMIT_PER_MINUTE` and `RATE_LIMIT_BURST_PER_MINUTE` already held the two
rate figures, and the published page confirms both.

### What one record names

The first path's schema is `TradingPair` and the second's is `V2TradingPair`.
Every field of both is published as a string. Seven fields appear on both, and
`PAIR_REQUIRED_KEYS` holds those seven.

| the published key | what the venue calls it | where it lands |
| --- | --- | --- |
| `symbol` | "Symbol for this currency pair", its example a crypto-dollar pair in the form `BASE-QUOTE` | `AssetInfo.symbol`, through `unified_symbol` |
| `asset_code` | "Asset currency code", its example that pair's crypto code | `AssetInfo.base` |
| `quote_code` | "Quote currency code", its example the dollar's code | `AssetInfo.quote` |
| `asset_increment` | "The precision of the order of the currency quantity increment" | `MarketRules.amount_increment` |
| `quote_increment` | "The precision of the currency price increment" | `MarketRules.price_increment` and `MarketRules.quote_increment` |
| `max_order_size` | "The largest quantity a user can place for the coin per order" | read and held, and `MarketRules` carries no maximum field |
| `status` | "The status of the currency pair", enum `tradable`, `untradable`, `sellonly` | the order gate, through `status_order_refusal` |

Two keys appear on one version only.

| the published key | the version | what the venue calls it | where it lands |
| --- | --- | --- | --- |
| `min_order_size` | the first path | "The smallest quantity a user has to place for the coin per order" | `MarketRules.min_amount` |
| `min_order_amount` | the fee-tier path | "The minimum order amount in quote currency", its example the dollar, "required for fee tier orders" | `MarketRules.min_cost` |
| `is_api_tradable` | the fee-tier path | "Indicates whether the trading pair is supported on API trading v2 endpoints" | `MarketRules.read`, and the pair is still charted |

No record carries both minimums. A bot on the first path sizes against a
base-currency minimum, and a bot on the fee-tier path sizes against a
quote-currency minimum.

### What the published status does to a market

`record_pairs` lists a pair at `STATUS_TRADABLE` and at `STATUS_SELL_ONLY`. It
skips any other status and names the symbol and the status in a warning. A
skipped symbol holds no record, so `place_order` refuses it under
`UNLISTED_MARKET_FORMAT`.

| the published status | listed | an order |
| --- | --- | --- |
| `tradable` | yes | both sides pass the status gate |
| `sellonly` | yes | a sell passes, a buy raises `RobinhoodOrderRefused` |
| `untradable` | no | the symbol is unlisted, so `place_order` refuses it |
| anything else | no | the symbol is unlisted, and nothing published says what it permits |

`record_venue` records a row only for a market whose `MarketRules` `read` is
True. `recorded_rules` answers `read=True` for every row it finds, so a row of
empty rules would read back as a venue that published nothing. A pair reading
`is_api_tradable` False is still answered and still charted, and it records no
row.

### Every refusal a market read can raise

Each message names what the venue publishes and what the reply held.

| the reply | the refusal |
| --- | --- |
| no credential stored | `RobinhoodReadRefused`, under `NO_CREDENTIAL_FOR_READ` |
| not an object | `RobinhoodResponseUnexpected`, naming the type |
| no `results` array | `RobinhoodResponseUnexpected`, naming the keys the page held |
| a `results` member that is not an object | `RobinhoodResponseUnexpected`, naming the index |
| a required key that is not a string | `RobinhoodResponseUnexpected`, under `MISSING_PAIR_KEY_FORMAT` |
| an increment that is not a positive decimal | `RobinhoodResponseUnexpected`, under `UNPARSED_PAIR_NUMBER_FORMAT` |
| a `next` naming a further page beside no record | `RobinhoodResponseUnexpected`, under `EMPTY_PROMISED_PAGE_FORMAT` |
| a `next` on another host | `RobinhoodResponseUnexpected`, under `FOREIGN_NEXT_HOST_FORMAT` |
| an unfiltered read serving no record | `RobinhoodResponseUnexpected`, under `NO_PAIR_SERVED_FORMAT` |
| more pages than `MAX_PAIR_PAGES` | `RobinhoodResponseUnexpected`, under `PAGES_EXHAUSTED_FORMAT` |
| a `next` naming a page the read already followed | `RobinhoodResponseUnexpected`, under `PAGES_EXHAUSTED_FORMAT` |

`MAX_PAIR_PAGES` is this reader's own loop guard. Robinhood publishes no
maximum page size, so no venue figure stands behind it.

### What the market read was driven against

No request reached Robinhood. The runtime home was redirected to a scratch
directory and `Path.home()` was read back from it. `_send` was replaced by a
recorder that answers one published page per call and raises on any method
other than `GET`.

A two-page reply carrying three records answered two markets. The reader sent
two `GET` requests, both to the trading-pair path, both with an empty body and
all three signed headers, and the second carried the `cursor` the first page's
`next` named. The third record read `untradable` and was skipped with its
symbol and status named. One market read back `amount_increment` 1e-06,
`price_increment` 0.01, `quote_increment` 0.01 and `min_amount` 1e-06, and the
store recorded two rows under the crypto sector. A second call answered the
same two markets and sent no further request.

A one-page reply on the fee-tier path, read with an account number held,
answered one market with `min_cost` 1.0 and `min_amount` None.

Every refusal in the table above was driven and every one raised. The same two
pages read through the version of the module at the previous commit raised
`RobinhoodPathUnpublished` and sent nothing, so the reading separates the two
versions.

The positive control is an order. A sell on the `sellonly` market reached the
recorder as a `POST`, which refused it, so the status gate is not refusing
every order. A buy on that same market raised `RobinhoodOrderRefused` before
the recorder saw anything.

### What awaits the first real connect

Every field above is read from Robinhood's own published document. No reply
from Robinhood has been seen, because no account and no key exists here. Three
things are therefore unproven: that the venue accepts the signed `GET`, that
the fee-tier path answers on an account this platform holds, and the number of
markets the venue serves. A reply that departs from the published shape raises
one of the refusals above and names what it expected, so the first connect
reports a wrong reading rather than sizing a bot against nothing.

## 2026-10-10 - Robinhood's published document names 14 paths, and six reads now reach them

Robinhood publishes an OpenAPI 3.0.1 document titled Robinhood Crypto Trading
API. It names 14 paths, 16 operations and 25 schemas, over the one server
`https://trading.robinhood.com/`. `src/exchange/robinhood_connector.py` refused
a price, a book, a balance, an order status and a cancel on the claim that no
read path exists. All five are published, on both API versions, and each one
now reads its path.

### Where the document was read

The page at `https://docs.robinhood.com/crypto/trading/` serves a 23,678-byte
shell. It hands the document to `JSON.parse` inside
`https://docs.robinhood.com/_next/static/chunks/pages/crypto/trading-b3a861110e68c0f85423.js`,
an 84,271-byte script. The literal is a JavaScript string whose value is the
JSON, so its JavaScript escapes decode first and the JSON parses after.

### The 14 published paths

| method and path | published summary | what reads it |
| --- | --- | --- |
| `GET /api/v1/crypto/trading/accounts/` | Get Crypto Trading Account Details | nothing here |
| `GET /api/v1/crypto/trading/trading_pairs/` | Get Crypto Trading Pairs | `get_markets` |
| `GET /api/v1/crypto/trading/holdings/` | Get Crypto Holdings | `get_balances` and `get_balance` |
| `GET /api/v1/crypto/trading/orders/` | Get Crypto Orders | `get_order` and `get_open_orders` |
| `POST /api/v1/crypto/trading/orders/` | Place New Crypto Order | `place_order` |
| `POST /api/v1/crypto/trading/orders/{id}/cancel/` | Cancel Open Crypto Order | `cancel_order` |
| `GET /api/v1/crypto/marketdata/best_bid_ask/` | Get Best Price | `get_ticker` and `get_orderbook` |
| `GET /api/v1/crypto/marketdata/estimated_price/` | Get Estimated Price | nothing here |
| `GET /api/v2/crypto/trading/accounts/` | Get Accounts | nothing here |
| `GET /api/v2/crypto/trading/trading_pairs/` | Get Trading Pairs | `get_markets` |
| `GET /api/v2/crypto/trading/holdings/` | Get Holdings | `get_balances` and `get_balance` |
| `GET /api/v2/crypto/trading/orders/` | Get Orders | `get_order` and `get_open_orders` |
| `POST /api/v2/crypto/trading/orders/` | Place New Crypto Order | `place_order` |
| `POST /api/v2/crypto/trading/orders/{id}/cancel/` | Cancel Open Crypto Order | `cancel_order` |
| `GET /api/v2/crypto/marketdata/best_bid_ask/` | Get Best Price | `get_ticker` and `get_orderbook` |
| `GET /api/v2/crypto/trading/estimated_price/` | Get Estimated Price | nothing here |

Each read picks its version the way `orders_path` picks the order path: the
fee-tier version where an account number is held, and the first version where
none is. `best_price_path`, `holdings_path`, `order_list_path` and
`cancel_path` each do that.

### What the five reads answer

| the method | the path it reads | what the venue publishes |
| --- | --- | --- |
| `get_ticker` | `best_price_path` | the first version answers `price` with `bid_inclusive_of_sell_spread` and `ask_inclusive_of_buy_spread`; the fee-tier version answers `bid` and `ask` |
| `get_orderbook` | `best_price_path` | one level per side, and no depth |
| `get_balances` | `holdings_path` | `asset_code`, `total_quantity`, `quantity_available_for_trading` |
| `get_balance` | `holdings_path` with `asset_code` | the same record, filtered |
| `get_order` | `order_list_path` with `id` | one `OrderResponse` record |
| `get_open_orders` | `order_list_path` with `state=open` | every open record, paginated |
| `cancel_order` | `cancel_path` | a string naming the order, so the `Order` comes from `get_order` after it |

`price_bid_ask` reads whichever pair of price keys the version served.
`holding_balance` reads the available quantity as `free` and the total less the
available as `used`. `order_from_record` reads the amount out of the
configuration object the record's own type names.

### The query filters each order list publishes

The two order-list paths publish different filter sets. `ORDERS_PATH` names
`id` and `limit`; `ORDERS_PATH_FEE_TIERS` names neither, and requires
`account_number`.

| the filter | `ORDERS_PATH` | `ORDERS_PATH_FEE_TIERS` |
| --- | --- | --- |
| `account_number` | no | required |
| `id` | yes | no |
| `limit` | yes | no |
| `cursor`, `symbol`, `side`, `state`, `type` | yes | yes |
| the four created and updated time bounds | yes | yes |

`ORDER_LIST_FILTERS` and `ORDER_LIST_FILTERS_FEE_TIERS` hold the two sets and
`published_order_list_filters` answers the one a path publishes.
`order_list_path` leaves a filter outside that set off the query. `get_order`
matches the id on the records either path answers, so an order is found on the
fee-tier path with no id filter sent.

`Ticker.volume_24h` is zero. Neither published best-price schema names a
volume, so the field carries zero and no figure is invented for it.

### The order book Robinhood defines and does not serve

The document defines a `QuoteBook` schema with `bids` and `asks` arrays of
`QuoteBookItem`, each a price and a quantity. No path in the document answers
it. `get_orderbook` therefore answers one level per side from the best-price
record, and each level carries `BOOK_LEVEL_QUANTITY`, which is zero.

The count that makes this a reading rather than a silence: the same scan over
the document's paths counts `Holdings` four times, `OrderResponse` twice and
`BidAskPrice` once, and `QuoteBook` zero times.

### The one read with no published path

No path in the document answers a candle, on either version.
`src/trading/stone_tablets/ra_fetcher.py`, in `CoinbasePublicCandles` already
serves public candles with no key, from
`https://api.exchange.coinbase.com/products`, at `1d`, `1h` and `5m`.
`get_ohlcv` reads that. A timeframe it does not serve raises
`RobinhoodPathUnpublished` naming the three it does.

`RA_TIMEFRAME` in that module is `1d`. The `get_ohlcv` contract's own default
is `1h`, and `CoinbasePublicCandles` serves that too.

### The time in force the first version does not publish

`order_body` writes `time_in_force` into the limit configuration for every
version. The published request schemas disagree by version.

| the request schema | the path that takes it | its limit configuration |
| --- | --- | --- |
| `AddOrder` | `ORDERS_PATH` | `quote_amount`, `asset_quantity`, `limit_price` |
| `AddOrderV2` | `ORDERS_PATH_FEE_TIERS` | the same three, and `time_in_force` |

`orders_path` takes `ORDERS_PATH` where no account number is stored, so a limit
order built there names a field `AddOrder` does not carry.
`ADD_ORDER_CONFIG_FIELDS` and `ADD_ORDER_V2_CONFIG_FIELDS` hold the two field
sets, `published_order_config_fields` answers the set for a path, and
`order_body_refusal` names any field the set omits. `place_order` refuses on
that message before anything is signed.

The body `order_body` builds is unchanged. The repair that removes the field
belongs to `order_body` and is not made here.

### The cash amount the market configuration does not publish

Both request schemas name `asset_quantity` alone in `market_order_config`, with
no `quote_amount`. `pair_declared_order_types` answers market and limit for
this venue, so units is the one shape every type it places publishes.
`pair_size_shapes` answers that one shape.

`SHAPE_PREFERENCE` puts fractional units first, so `permitted_order_shape`
answered units before this change and answers units after it.

### What the reads were driven against

No request reached Robinhood. The runtime home was redirected to a scratch
directory and `Path.home()` was read back from it. `_send` was replaced by a
recorder answering one published page per call.

`get_ticker` read `/api/v1/crypto/marketdata/best_bid_ask/?symbol=` and
answered a bid of 100.0, an ask of 101.0 and a last of 100.5 off the first
version's record; the same call with an account number read the fee-tier path
and answered the same three off `bid` and `ask`. `get_orderbook` answered one
bid level and one ask level, each at quantity zero. `get_balances` answered a
holding of free 2.0, used 1.5 and total 3.5 out of a published total of 3.5 and
an available 2.0. `get_balance` on a currency the reply omits answered `absent`
True. `get_order` read `?id=` and answered an amount of 1.25 and a price of
101.0 out of the limit configuration. `get_open_orders` read
`?state=open&symbol=` and answered one order. `cancel_order` sent one `POST` to
the cancel path and then one `GET` to the order list.

Each of the six reads refused with no credential stored, under
`RobinhoodReadRefused`. A price record naming neither pair of price keys and a
reply naming another symbol each raised `RobinhoodResponseUnexpected` naming
what was expected.

The control is the module at the commit this change branched from. On it,
`get_markets`, `get_ticker`, `get_orderbook`, `get_balances`, `get_order`,
`get_open_orders`, `cancel_order` and `get_ohlcv` all raise
`RobinhoodPathUnpublished`, and the recorder is never called.

## 2026-10-10 - an operator connects their own Robinhood MCP account, and four sectors become tradable

Nothing of this venue is hardwired. The operator opens his own Robinhood MCP
account, presses the venue on the credentials page, and signs in at his own
browser. The program earns its own client id at the venue on that first press
and holds the bearer the venue issues, encrypted, in the operator's own runtime
directory. Four sectors then offer this venue: stocks, commodities, indices and
forex.

### What the operator does, in order

Five steps, and only the first happens away from this program.

```
1  open a Robinhood MCP account at the venue
2  Settings, Exchanges tab, Stock Wing
3  press the Robinhoodmcp button in the venue array
4  press Connect with a Browser
5  approve in the browser that opens, then read the trade-approval line
```

The press binds the form, and `src/gui/settings_dialog.py`, in
`_open_credentials_for_row`, writes the prompt that names what this venue takes.

```python
# src/gui/settings_dialog.py, in _open_credentials_for_row
            self._set_feedback(sds.venue_form_bound(venue, self._wing), "info")
```

The page says it is waiting while step five is open, and it names the wait
rather than leaving the operator guessing. `browser_waiting_words` in the
settings surface reads the receiver's own timeout, so the figure has one source.

```
Robinhoodmcp: approve in the browser that just opened. This page waits up to
180 seconds for the venue to answer.
```

A stored client id that will not decrypt stops the press before the browser
opens, and the feedback row names that instead of the sign-in.

### The credentials page asks for what the venue takes

The Add form has two shapes and the pressed venue chooses one.
`src/gui/main_tabs/settings_dialog_surface.py`, in `credential_kind`, answers
which, and `credential_form` answers every row and button word that follows.
A venue taking a browser authorization hides the API Key row, the API Secret row
and the passphrase tick, renames the Add press, and disables Test Connection,
because no key exists to test.

```
pressed venue   rows drawn                    Add press
robinhoodmcp    none; no key is typed         Connect with a Browser
coinbase        API Key, API Secret, phrase   Test and Add Exchange
alpaca          API Key, API Secret, phrase   Test and Add Exchange
```

```python
# src/gui/settings_dialog.py, in _sync_credential_kind
            form = sds.credential_form(eid)
            typed = bool(form["key_rows"])
```

Both readings were taken in one run. The venue id answers `key_rows` false, and
the other two answer it true with their own button words unchanged.

OVERTAKEN, quoted whole:

```
pressed venue   rows drawn                    Add press
robinhoodmcp    none; no key is typed         Connect with a Browser
```

True today: the sector the page was opened from chooses the shape, and
`robinhoodmcp` is no longer a venue the operator can press.
`credential_kind` takes a sector beside the venue id, and
`src/trading/ata_spm_signin.py`, at `BROWSER_AUTHORIZATION_SECTORS`, is the
table it reads. One firm reaches a browser on the sectors named beside it and a
typed key on every other sector it serves.

```
pressed venue   sector        rows drawn                    Add press
robinhood       crypto        API Key, API Secret, phrase   Test and Add Exchange
robinhood       stocks        none; no key is typed         Connect with a Browser
robinhood       commodities   none; no key is typed         Connect with a Browser
robinhood       forex         none; no key is typed         Connect with a Browser
robinhood       indices       none; no key is typed         Connect with a Browser
coinbase        crypto        API Key, API Secret, phrase   Test and Add Exchange
coinbase        stocks        API Key, API Secret, phrase   Test and Add Exchange
```

Every row was read in one run. The control venue answers `key_rows` true on both
sectors, so the sector narrows one firm and not the page.

No file on the credentials page names this firm. `credential_kind`,
`browser_credential_fields`, `approval_level` and `browser_connected_words` each
read a table or an accessor in `src/trading/ata_spm_signin.py`, and a venue added
to that table later reads the same way with no screen edit.

### The configured list asks what a venue serves

The Exchanges tab narrows the venues already configured to the wing it is on.
It used to narrow them by membership of the equity venue set, which told the two
wings apart only while no id sat in both. One id in both sets made that test
answer equity for a crypto venue, and a configured Robinhood went missing from
the crypto wing.

`src/gui/main_tabs/settings_dialog_surface.py`, in `serves_wing`, is the test
now. It reads `asset_class_surface.serves`, the same function the Add list reads
through `venues_for_class`, so the venues offered and the venues listed cannot
disagree.

```
wing          listed before the repair            listed after
crypto        coinbase, kraken                    alpaca, coinbase, kraken, robinhood
stocks        alpaca, robinhood                   alpaca, coinbase, kraken, robinhood
```

Both readings were taken in one run, over the same four configured venues.
A venue now appears on every wing whose sector it serves, which widens the list
and hides nothing. `src/gui/settings_dialog.py`, in `_remove_exchange`, reads the
venue id out of the pressed row's own text, so a longer list cannot mis-target a
removal.

### Where the two credentials sit

One venue row holds both legs, because one firm reaches two transports.
`src/core/settings.py`, at `ExchangeConfig`, carries the typed pair under
`api_key_enc` and `api_secret_enc` and the protocol leg under
`mcp_client_id_enc` and `mcp_bearer_enc`. Both new names end in `_enc`, so
`CREDENTIAL_FIELDS` carries them and `add_exchange` keeps whichever leg an add
leaves blank.

`src/trading/ata_spm_signin.py`, in `credential_store_fields`, names which pair a
route reads, and `src/gui/main_window.py`, in `_broker_credential`, reads that
pair.

```
venue       sector        fields read
robinhood   crypto        api_key_enc, api_secret_enc
robinhood   stocks        mcp_client_id_enc, mcp_bearer_enc
robinhood   commodities   mcp_client_id_enc, mcp_bearer_enc
robinhood   forex         mcp_client_id_enc, mcp_bearer_enc
robinhood   indices       mcp_client_id_enc, mcp_bearer_enc
coinbase    crypto        api_key_enc, api_secret_enc
```

A connection the operator has not made is asked for at the moment a bot's route
wants it. `src/gui/main_window.py`, in `_ask_for_venue_connection`, opens the
same configuration window `_open_settings` draws, on the Exchanges page of the
bot's own sector with the venue pressed, and `_connect_broker_for_bot` and
`_connect_written_crypto_for_bot` each call it once and then read the stored
credential again.

### The sign-in is a row on the mechanism, not a second mechanism

The sign-in already in this product gains one row in each of its three tables.
`src/trading/ata_spm_signin.py`, in `sign_in_robinhood_mcp`, is the route;
`REDIRECT_POLICIES` holds the loopback address this venue registers; and
`AUTHORIZE_ADDRESSES` holds the page the system browser opens. No listener,
receiver or redirect behaviour changed, and every push target already using the
mechanism answers exactly what it answered before.

```python
# src/trading/ata_spm_signin.py, at SIGN_IN_ROUTES
    ROBINHOOD_MCP_VENUE: sign_in_robinhood_mcp,
```

The venue publishes an empty client authentication method, so the route is a
public client. It sends the PKCE verifier and holds no secret.
`register_robinhood_client` earns the client id on a first connect, and it runs
only where the operator holds none, because it writes a record at the venue.

### Nothing of any one operator is in the repository

The credential lives where every other venue credential already lives: one
encrypted entry per venue inside the operator's own settings file, under his home
directory and outside this repository. `src/core/settings.py`, in
`ExchangeConfig`, is that entry, and `add_exchange` stores it.

```python
# src/gui/settings_dialog.py, in _connect_browser_venue
            config.api_key_enc = encrypt(answered["client_id"], master)
            config.api_secret_enc = encrypt(answered["bearer"], master)
```

The client id the venue issued goes in the first field and the bearer in the
second. Both are encrypted with the operator's own vault phrase, so no account
id, client id, bearer or key is in any tracked file.

### The trade-approval setting is read before any order is sized

Robinhood turns trade approvals off by default for an external agent, so an order
this program sends can reach the market unseen. The program now reads that
setting back from the venue and refuses an order while it cannot.
`src/stocks/robinhood_broker.py`, in `read_trade_approval`, asks the route for
its own tool listing, finds the tool whose name carries the venue's own two
words, calls it, and answers on, off or unread.

```python
# src/stocks/robinhood_broker.py, in RobinhoodMcpBroker.place_order
        if self._approval not in (APPROVAL_ON, APPROVAL_OFF):
            raise RouteRefused(APPROVAL_NOT_READ)
```

A venue that cannot answer it does not get an order, at three separate points.
The session refuses to open, the order refuses to be built, and the credentials
page draws the reading in its own feedback row.

```
reading   what the operator's screen says                        level
on        an order waits for the operator to approve it          success
off       an order reaches the market with no second pair of eyes warning
unread    the venue did not answer, so no order is sized         error
```

`approval_words` in the broker module is the only place those sentences exist,
and `approval_level` in the settings surface is the only place their colours do,
so the page and the broker cannot disagree.

OVERTAKEN, quoted whole:

```
A unit that builds the order path reads that setting back before it sizes
anything.
```

True today: that unit landed. `RobinhoodMcpBroker.connect` reads the setting and
refuses the session where the reading is unread.

### The order body is built from the route's own published schema

Robinhood publishes a tool name and a one-line description for each equity tool
and publishes no field list for any of them. So this connector holds no field
names of its own. It reads the tool's input schema off the route and builds the
body against that, and it refuses by name where the schema asks for something
the order cannot fill.

```python
# src/stocks/robinhood_broker.py, in order_body
    missing = [one for one in required if one not in built]
    if missing:
        raise RouteRefused(
            NO_FIELD_FORMAT.format(tool=tool, field=", ".join(sorted(missing)))
        )
```

Both refusals were driven and each names what it expected.

```
a required property no order fills   place_equity_order requires account_number
                                     and this order carries no value for it
a value of the wrong declared type   place_equity_order declares quantity as
                                     string and this order carries float
```

### Where the venue sits, and which id is which

Two Robinhood venues now exist and they are separate venues with separate ids.
The crypto connector keeps the id `robinhood` and stays an `ExchangeInterface`;
the equity broker takes the id `robinhoodmcp` and is a `BrokerBase`. No id sits
in both registries, so a Start press on a crypto bot cannot reach the broker.

```python
# src/stocks/alpaca_connector.py, at BROKER_CONNECTORS
    ROBINHOOD_MCP_VENUE_ID: RobinhoodMcpBroker,
```

```
registry                              holds
CRYPTO_CONNECTORS                     robinhood
BROKER_CONNECTORS                     alpaca, robinhoodmcp
the two sets intersected              empty
```

OVERTAKEN, quoted whole:

```
Two Robinhood venues now exist and they are separate venues with separate ids.
The crypto connector keeps the id `robinhood` and stays an `ExchangeInterface`;
the equity broker takes the id `robinhoodmcp` and is a `BrokerBase`. No id sits
in both registries, so a Start press on a crypto bot cannot reach the broker.
```

OVERTAKEN, quoted whole:

```
registry                              holds
BROKER_CONNECTORS                     alpaca, robinhoodmcp
the two sets intersected              empty
```

OVERTAKEN, quoted whole: `ROBINHOOD_MCP_VENUE_ID`, the import alias the sample
above names.

True today: the alias is `ROBINHOOD_VENUE_ID`, and it reads
`src/stocks/robinhood_broker.py`, at `VENUE_ID`, as it did before.
`src/trading/ata_spm_signin.py`, at `ROBINHOOD_VENUE`, is the one definition of
the string behind it. One firm, one venue id, and the id sits in both registries
on purpose.

```
registry                              holds
CRYPTO_CONNECTORS                     robinhood
BROKER_CONNECTORS                     alpaca, robinhood
the two sets intersected              robinhood
```

The transport is chosen below the venue, by the sector the bot trades.
`src/stocks/broker_base.py`, at `BrokerBase.SECTORS_SERVED`, is where a broker
declares which sectors it brokers, and an empty tuple narrows nothing.
`src/stocks/alpaca_connector.py`, in `broker_serves_sector`, reads that
declaration, and `src/gui/main_window.py`, in `_connect_exchange_for_bot`, asks
it before it asks `crypto_connector_class`.

`src/trading/bot_container.py`, at the `sector` property, is the sector a bot
carries. It answers through `_asset_class`, so the venue's own recording decides
first and the sector the bot declares decides where the recording is silent.

```
venue       bot.sector    route reached
robinhood   crypto        signed REST -> RobinhoodCryptoConnector
robinhood   stocks        broker -> RobinhoodMcpBroker
robinhood   commodities   broker -> RobinhoodMcpBroker
robinhood   forex         broker -> RobinhoodMcpBroker
robinhood   indices       broker -> RobinhoodMcpBroker
alpaca      crypto        broker -> AlpacaConnector
alpaca      stocks        broker -> AlpacaConnector
coinbase    crypto        ccxt
```

Every row was read in one run. A Start press on a crypto bot still cannot reach
the broker, and what stops it is now the bot's own sector rather than a second
venue id.

### The flow mirrors Coinbase, step for step

The operator walks one path for every venue, and Robinhood walks the same one.

```
step            Coinbase                        Robinhood
Sector          asset_class_surface.venues_for_class
                                                the same function
Live tab        trading_tab.add_exchange_label  the same function
Add Exchange    settings_dialog_surface         the same function, which now
                .credential_form                reads the sector beside the id
Add Bot         bot_container.BotContainer      the same class
the route       main_window                     the same method, which reads
                ._connect_exchange_for_bot      BotContainer.sector
the credential  main_window._broker_credential  the same method, reading the
                                                pair credential_store_fields
                                                names
```

No step is Robinhood's own. The one function that reads differently is
`credential_form`, and it reads differently for every venue whose sectors reach
two transports.

OVERTAKEN, quoted whole:

```
| a JSON-RPC client over HTTP | no module in this tree provides one |
| a `BrokerBase` subclass and a `BROKER_CONNECTORS` row | neither exists for this venue |
```

True today: both exist. `src/stocks/robinhood_broker.py`, in
`RobinhoodMcpBroker`, is the subclass, `mcp_request` is the envelope the route
takes, and `read_result` reads the reply or refuses.

OVERTAKEN, quoted whole:

```
The
reason the program does not place an equity order on Robinhood is that no
module here speaks that protocol and no account token exists to speak it with.
```

True today: a module speaks the protocol. What is still missing is one
operator's own account and the bearer it grants, which no software supplies.

### The four sectors this one route serves

One route, four sectors, and every one of them trades as a fund share.
`src/gui/main_tabs/asset_class_surface.py`, at `EQUITY_VENUES`, answers the first;
`EXTRA_VENUE_CLASSES` answers the other three; and
`src/stocks/robinhood_broker.py`, at `SECTORS_SERVED`, names the same four.

```
sector        offered   gate log bucket
stocks        yes       trade/gate/robinhoodmcp/stocks/gate.log
commodities   yes       trade/gate/robinhoodmcp/commodities/gate.log
indices       yes       trade/gate/robinhoodmcp/indices/gate.log
forex         yes       trade/gate/robinhoodmcp/forex/gate.log
```

OVERTAKEN, quoted whole:

```
sector        offered   gate log bucket
stocks        yes       trade/gate/robinhoodmcp/stocks/gate.log
commodities   yes       trade/gate/robinhoodmcp/commodities/gate.log
indices       yes       trade/gate/robinhoodmcp/indices/gate.log
forex         yes       trade/gate/robinhoodmcp/forex/gate.log
```

True today: the bucket carries the venue id, and the venue id is `robinhood`.
A fifth sector joins the list, which the signed REST route serves instead.

```
sector        offered   route         gate log bucket
crypto        yes       signed REST   trade/gate/robinhood/crypto/gate.log
stocks        yes       protocol      trade/gate/robinhood/stocks/gate.log
commodities   yes       protocol      trade/gate/robinhood/commodities/gate.log
indices       yes       protocol      trade/gate/robinhood/indices/gate.log
forex         yes       protocol      trade/gate/robinhood/forex/gate.log
```

`src/trading/ata_spm_signin.py`, at `ROBINHOOD_MCP_SECTORS`, is the one
definition of the four the protocol route serves.
`src/stocks/robinhood_broker.py`, at `SECTORS_SERVED`, reads it, and
`BROWSER_AUTHORIZATION_SECTORS` reads it as well, so the sectors that sign in at
a browser and the sectors the broker trades cannot drift apart.

No new sizing variant is needed. A fund share sizes like a share, so a
fractional market selects the permitted-shape variant and a whole-share market
selects the whole-unit variant, both already inside `VARIANTS_BUILT`.

OVERTAKEN, quoted whole:

```
| stocks | `place_equity_order` on the Trading MCP | no client for the protocol |
| commodities | a fund share through `place_equity_order` | no client for the protocol |
```

True today: a client for the protocol exists in both rows. Each sector is
offered on the credentials page and each has its own gate log bucket.

OVERTAKEN, quoted whole:

```
Three of those four are reachable
only through the Robinhood Trading MCP, and the program holds no client for it.
```

True today: the program holds a client for it.

### What is not reachable yet

A bot still does not trade this venue, for two reasons the operator can see.
The Start press opens a broker session with paper true, and this venue publishes
no paper route, so the session is refused with that reason in its own words.
A bot container also still takes a crypto exchange and not a broker, which is the
same ceiling the Alpaca broker sits under.

```python
# src/stocks/robinhood_broker.py, at NO_PAPER_ROUTE
NO_PAPER_ROUTE = (
    "Robinhood MCP publishes no paper route, so this venue opens no paper session"
)
```

The market list is the one point where this venue differs from Coinbase. The
route publishes no whole-catalogue tool, so `list_assets` confirms one symbol at
a time through `get_equity_tradability` over the scan set it holds, and an empty
scan set records no market.

### What this unit drove, and what no reading here can prove

Every reading ran with the home directory redirected to a scratch tree and with
both send paths replaced by a refusal, so no socket could open. The run reported
forty checks and no failures, nineteen envelopes seen by the stand-in, and an
empty scratch home afterwards.

```
a market list, a quote, a position read, a candle   read back
an order body                                        built, never sent
the trade-approval setting                           read on, off and unread
the failure side                                     missing field, wrong type,
                                                     no bearer, expired bearer,
                                                     401 at the HTTP layer
the existing sign-in                                 nine push targets unchanged
```

Two limits, stated plainly. No reading here used a token, so nothing proves the
venue accepts this program; that is the first operator's own connect. And
Robinhood publishes no field list for any tool on this route, so every property
name in the stand-in's schema stands in for whatever the route publishes rather
than naming it; the body is built from the schema the route answers, which is why
a wrong name refuses instead of sending.

The whole translation, point by point, is in
[../audits/2026-10-10_robinhood_sector_translation/REPORT.md](../audits/2026-10-10_robinhood_sector_translation/REPORT.md).

## 2026-10-10 - A broker opens the session route it has, and the order body matches its path

Two things stopped a Robinhood bot and both are closed. A broker declares which
session route it publishes, and the crypto order body carries a field only where
the submitting path's own schema names it.

### A broker declares its own session route

`src/stocks/broker_base.py`, at `HAS_PAPER_ROUTE`, is the declaration. Alpaca
leaves it True and opens on the paper host. `src/stocks/robinhood_broker.py`, at
`HAS_PAPER_ROUTE`, is False, because this route publishes no paper host.

`src/gui/main_window.py`, in `_open_broker_session`, reads the declaration
through `src/stocks/broker_base.py`, in `broker_paper_route`, and takes it with
`BROKER_SESSION_PAPER`. A broker publishing a paper route still opens on paper.
A broker publishing none opens live, so its session opens instead of being
refused.

OVERTAKEN, quoted whole:

```
A bot still does not trade this venue, for two reasons the operator can see.
The Start press opens a broker session with paper true, and this venue publishes
no paper route, so the session is refused with that reason in its own words.
A bot container also still takes a crypto exchange and not a broker, which is the
same ceiling the Alpaca broker sits under.
```

True today: the Start press opens the route the broker publishes, so the session
opens and the market rules record. One of those two reasons remains, the second
one. `src/trading/bot_container.py`, in `BotContainer`, takes a crypto exchange
and not a broker, so a bot on one of the four protocol sectors still does not
start.

`src/stocks/robinhood_broker.py`, in `RobinhoodMcpBroker.connect`, still refuses
a paper session in its own words. Nothing weakened that refusal. The window
stopped asking for a route this venue does not serve.

### The screen names the route before anything trades

`src/stocks/broker_base.py`, at `SESSION_MODE_WORDS`, holds one sentence per
route and `session_mode_words` answers it. `BrokerBase.session_mode` answers
`paper` or `live` while a session is open and nothing while none is.
`src/gui/main_window.py`, in `_connect_broker_for_bot`, puts that sentence in
the status line the operator reads, on every open and on a market-rule failure.

```
Robinhood   Robinhood session is open on the venue's LIVE route, where a filled
            order moves real money and 1 market rule row(s) recorded.
Alpaca      Alpaca session is open on the venue's PAPER route, where no order
            reaches a real market and 1 market rule row(s) recorded.
```

A broker that opens a session and names no route is closed again.
`src/stocks/broker_base.py`, in `open_session`, holds `NO_SESSION_MODE` as the
refusal and leaves the broker disconnected, so no order is sized over a route
nobody can read.

### The order body carries the field its path publishes

Robinhood publishes two crypto order paths and one request schema for each.
`src/exchange/robinhood_connector.py`, in `orders_path`, takes the first version
where no account number is stored and the fee-tier version where one is.

```
no account number   /api/v1/crypto/trading/orders/   AddOrder
an account number   /api/v2/crypto/trading/orders/   AddOrderV2
```

`AddOrder`'s limit configuration publishes no time in force and `AddOrderV2`'s
publishes one. `src/exchange/robinhood_connector.py`, in `order_body`, takes the
path and writes the field only where `published_order_config_fields` names it
for that order type.

```
kind     path   field in the body   the schema publishes it
market   v1     no                  no
limit    v1     no                  no
market   v2     no                  no
limit    v2     yes                 yes
```

`place_order` names the path before it builds the body, so the two cannot
disagree. `order_body_refusal` stays and reads empty on every row above. The
same body submitted on the other version's path still refuses by name and sends
nothing.

`TIME_IN_FORCE_FIELD` is the one name for that field. Both schema maps and
`order_body` read it, so the body and the schema cannot drift apart.

### What a bot can do on each of Robinhood's five sectors

```
sector        route         a bot starts   what is still missing
crypto        signed REST   yes            the operator's own Ed25519 API key
stocks        protocol      no             a broker as a bot's exchange
commodities   protocol      no             a broker as a bot's exchange
indices       protocol      no             a broker as a bot's exchange
forex         protocol      no             a broker as a bot's exchange
```

The four protocol sectors stop at one place, and it is the same place Alpaca
stops at. `src/trading/bot_container.py`, in `BotContainer`, takes a crypto
exchange, so `src/gui/main_window.py`, in `_connect_broker_for_bot`, opens the
session, records the markets and then answers that the bot does not start.

### What the session and order-field unit drove

Seventy checks and no failures, with the home directory redirected to a scratch
tree and every network method replaced, so no socket could open and no order was
sent. Each reading carried a control reporting both a yes and a no in the same
run.

```
the route each broker declares      Alpaca a paper route, Robinhood none
the session and the screen line     both brokers, and the paper refusal that
                                    the window no longer asks for
a broker naming no route            refused, beside two brokers that name one
the approval setting                on, off, and unread refusing the session
the order body                      four rows, both versions, with and without
                                    an account number stored
place_order's own path and body     both versions, captured and never sent
```

Two limits, stated plainly. No reading used a real token, so nothing here proves
the venue accepts this program; that is the first operator's own connect. And a
bot on the four protocol sectors was not started, because nothing starts one
until a bot container takes a broker.
## 2026-10-10 - the sector names the variant, and the venue's order formatting is a property inside it

A variant is a bot the operator adds. The sector he picks names it. What one
venue does to an order is a second thing the variant reads while it sizes, not a
variant of its own.

Six names used to sit in `src/trading/scrumming/sizing.py`. Five of them named
what a venue does to an order: `none`, `limit-only order`, `cash-amount order`,
`rolling position` and `permitted-shape order`. None of them named a sector, so
none of them told the operator which bot he was looking at.

### What each of the six became, and why

| old name | markets that chose it | what it became | the reading behind it |
| --- | --- | --- | --- |
| `whole-unit position` | 511 at $250.00 | **Whole Unit Scrumming** | the one name the operator approved, carried as he wrote it |
| `rolling position` | 100 | a property, `MECHANIC_EXPIRY` | three sectors chose it, so it belongs to no sector |
| `permitted-shape order` | 1000 | a property, `MECHANIC_PERMITTED_SHAPE` | one sector chose it, and 33 markets of that same sector did not |
| `limit-only order` | 0 | a property, `MECHANIC_LIMIT_ONLY` | it names a venue's missing market order, which is order formatting |
| `none` | 1048 | a property, `MECHANIC_NONE` | every sector chose it; it is the absence of a difference, not a bot |
| `cash-amount order` | 0 | removed | nothing selected it and nothing built it |

The counts are every market in the recorded copy of one venue's own rules, read
through `src/exchange/market_rules_store.py, in recorded_rules`. The whole-unit
count is read at a reference price of $250.00, where a market's smallest order
can cost more than the excess; read with no price, no market chooses it.

### The two axes, in the order he states them

```mermaid
flowchart TD
    S["Sector<br/>crypto, stocks, commodities,<br/>forex, indices, futures"] --> V["SECTOR_VARIANTS<br/>names the variant"]
    V --> W{"does the venue's smallest<br/>order cost more than<br/>the excess?"}
    W -- yes --> WU["Whole Unit Scrumming"]
    W -- no --> SV["Crypto Scrumming,<br/>Stock Scrumming,<br/>Commodity Scrumming,<br/>Forex Scrumming,<br/>Index Scrumming,<br/>Futures Scrumming"]
    M["Venue order formatting<br/>MECHANIC_MARKETS"] --> MR["the variant reads it<br/>while it sizes"]
    WU --> MR
    SV --> MR
```

`src/trading/scrumming/sizing.py, in sector_variant` answers the first axis. It
reads the sector and answers the variant. `Whole Unit Scrumming` answers ahead
of the sector, because a market whose smallest order costs more than the excess
is sized that way whatever sector it sits in.

`src/trading/scrumming/sizing.py, in venue_variant` answers the second axis. It
reads one market's own recorded rules and answers one `MECHANIC_MARKETS` name,
the first of five tests that answers. Its five tests, and their order, are the
five it always had, so no market's answer moved.

Two readers sit on the mechanic and nothing else:
`src/trading/scrumming/sizing.py, in market_permits_close` lets a sell out of an
expiring market through where a buy into it is refused, and
`src/trading/scrumming/sizing.py, in market_replaces_market_order` turns a
market order into a limit order on a venue that declares no market order. Both
read the market, not the variant name.

### What the program is allowed to trade

`VARIANTS_BUILT` is the set of variants the program holds. A market whose
variant is outside it is read, charted, and refused an order.

```
before   none, limit-only order, permitted-shape order,
         rolling position, whole-unit position

after    Crypto Scrumming, Stock Scrumming, Commodity Scrumming,
         Forex Scrumming, Index Scrumming, Futures Scrumming,
         Whole Unit Scrumming, Scrumming
```

`Scrumming` is the variant a market read with no sector named trades under. The
Market Inspector's ticker rows ask that way, through
`src/trading/scrumming/sizing.py, in variant_trades_market`, so the name keeps
those rows answering as they did.

The set now refuses one thing it did not refuse before. A bot whose configured
sector is not one of the six names a variant `VARIANTS_BUILT` lacks, through
`src/trading/scrumming/sizing.py, in sector_variant`, and
`src/trading/bot_container.py, in guarded_place_order` refuses its order. Before
this change such a bot traded under whichever order-formatting name its market
happened to carry. No market in the recording has such a sector, so no market
moved; the old answer was wrong and this is the correction.

### Every market's order came out the same

Each of the 2,148 recorded markets was sized twice, once on the current code and
once on the code before it, at a reference price of $250.00 with a reference
scrum of $60.00 and a reference fold of $45.00.

| reading | markets that moved |
| --- | --- |
| the unit rule that governs the order | 0 |
| the scrum's amount, its rule source and its refusal | 0 |
| the fold's amount, its rule source and its refusal | 0 |
| whether the program holds the market | 0 |
| whether a sale out of the market is refused | 0 |
| whether the expiry close is permitted | 0 |
| whether a market order becomes a limit order | 0 |
| the refusal text the operator reads | 0 |

The comparison was shown to work before that zero was trusted. One sector was
pointed at a variant name `VARIANTS_BUILT` does not hold, in memory only, and
the same comparison then reported 2,058 moved readings across all 1,033 markets
of that sector. The planted fault was removed and the clean run reproduced
byte for byte.

One figure in that control is worth reading. Of the 1,033 stock markets,
1,025 changed their answer on whether a sale is refused, and 8 did not. Those 8
are the expiring ones, and `market_permits_close` let their sale through on the
market's own expiry without consulting the variant at all. That is the expiry
close proving it no longer depends on a variant name.

### What the operator now reads on an order

The two notices `src/trading/bot_container.py, in guarded_place_order` emits
name both axes. The expiry notice and the limit-substitution notice each carry
the variant first and the venue's order formatting second, in that order.

### Sentences this section overtakes

OVERTAKEN, quoted whole: "The true sentence is: six variant names exist,
counting the bot as written, and the program holds five of them. The limit-only
variant is built and Gemini is its one venue. The whole-unit variant is built.
The rolling position is built, and `_tick_expiry_close` starts its close. The
cash-amount variant is named and has no caller."

True today: eight variant names exist, one per sector plus Whole Unit Scrumming
plus the unnamed-sector name, and the program holds all eight. The limit-only,
rolling-position and cash-amount names are not variants. `_tick_expiry_close`
starts its close on the market's own expiry, through `market_permits_close`.

OVERTAKEN, quoted whole:

```
"| whole step, no date | 225 | `whole-unit position` |
yes | 3.0 |"
```

True today: that row's variant is `Whole Unit Scrumming`.

OVERTAKEN, quoted whole:

```
"| dated contract | 100 | `rolling position` | no |
3.0 |"
```

True today: that row's variant is the one its sector names, and its expiry is
`MECHANIC_EXPIRY` beside it.

OVERTAKEN, quoted whole: "PRE-FLIGHT REJECTED: BUY <market> 1.5700000000: the
venue permits a cash amount alone on a buy of this product, and cash-amount
order is not built: a market sized by a cash amount in the quote currency. The
market is still read and still charted. API not called."

True today: `CASH_SHAPE_ONLY_FORMAT` names no variant. It reads "the venue
permits a cash amount alone on a buy of this product, and every built variant
sizes a unit count rather than a cash amount in the quote currency".

OVERTAKEN, quoted whole: "So no Robinhood sector needs a new variant. A
fractional market selects the permitted-shape variant, a whole-share market
selects the whole-unit variant, and an expiring market selects the
rolling-position variant. All three sit inside `VARIANTS_BUILT`."

True today: every Robinhood sector is one of the six `SECTOR_VARIANTS` names, so
no Robinhood sector needs a new variant. A fractional market reads
`MECHANIC_PERMITTED_SHAPE`, a whole-share market selects `Whole Unit Scrumming`,
and an expiring market reads `MECHANIC_EXPIRY`.

OVERTAKEN, quoted whole: "No new sizing variant is needed. A fund share sizes
like a share, so a fractional market selects the permitted-shape variant and a
whole-share market selects the whole-unit variant, both already inside
`VARIANTS_BUILT`."

True today: a fund share sizes like a share, so it trades under
`Stock Scrumming`, and a whole-share market trades under `Whole Unit Scrumming`.
`MECHANIC_PERMITTED_SHAPE` is the property the first reads.

### What no reading here can prove

No venue was contacted and no order was placed, priced, previewed or cancelled.
Every reading ran with the home directory redirected to a scratch tree, and the
recorded rules were read through the `path` argument
`src/exchange/market_rules_store.py, in load_document` takes.

Two readings here would read the same whether this works or not. The count of
markets choosing `limit-only order` was zero before and the count reading
`MECHANIC_LIMIT_ONLY` is zero after, because no recorded market declares a
limit-only venue; that zero says nothing about the substitution working. The
same holds for the removed `cash-amount order`, which nothing selected either
way. Both are proved only by the planted-fault control above, which moved the
readings that do fire.

### Two refusal messages carried the retired name

The refusal a market reads most often is
`src/trading/scrumming/sizing.py, in untradeable_reason` answering
`WHOLE_UNIT_STEP_IS_A_FRACTION`, and it fires on 286 of the 2,148 recorded
markets at the reference price. It named the whole-unit position variant, which
is the name the operator could not read. So did
`BELOW_POSITION_MINIMUM_FORMAT`, which
`src/trading/scrumming/sizing.py, in position_minimum_refusal` puts in front of
an opening buy.

Both now name `Whole Unit Scrumming`. These are the only two readings whose
operator text moved in this unit, and no order's amount moved with them.

OVERTAKEN, quoted whole: "the whole-unit position variant sizes whole units and
this market steps in fractions, so no built variant sizes an order costing this
much"

True today: `WHOLE_UNIT_STEP_IS_A_FRACTION` reads "Whole Unit Scrumming sizes
whole units and this market steps in fractions, so no built variant sizes an
order costing this much".

OVERTAKEN, quoted whole: "a whole-unit position opens at {minimum} units"

True today: `BELOW_POSITION_MINIMUM_FORMAT` reads "Whole Unit Scrumming opens at
{minimum} units".

Every other passage on this page that quotes either message keeps the words it
was written with, and those words name the variant as it was called then.

## 2026-10-10 - A bot container takes a broker, and every broker sector trades

### The sentence this overtakes

OVERTAKEN, quoted whole:

> "The four protocol sectors stop at one place, and it is the same place Alpaca
> stops at. `src/trading/bot_container.py`, in `BotContainer`, takes a crypto
> exchange, so `src/gui/main_window.py`, in `_connect_broker_for_bot`, opens the
> session, records the markets and then answers that the bot does not start."

True today: `src/stocks/broker_exchange.py`, in `BrokerExchange`, holds one
broker and answers the exchange contract, so `_connect_broker_for_bot` hands
that object to the bot and answers that the bot starts. The four protocol
sectors and all four of Alpaca's now start.

OVERTAKEN, quoted whole:

> ```
> sector        route         a bot starts   what is still missing
> crypto        signed REST   yes            the operator's own Ed25519 API key
> stocks        protocol      no             a broker as a bot's exchange
> commodities   protocol      no             a broker as a bot's exchange
> indices       protocol      no             a broker as a bot's exchange
> forex         protocol      no             a broker as a bot's exchange
> ```

True today: every row reads yes.

```
sector        route         a bot starts   what is still missing
crypto        signed REST   yes            the operator's own Ed25519 API key
stocks        protocol      yes            the operator's own MCP bearer
commodities   protocol      yes            the operator's own MCP bearer
indices       protocol      yes            the operator's own MCP bearer
forex         protocol      yes            the operator's own MCP bearer
```

### Why a holder, and not one class

`src/stocks/broker_base.py`, in `BrokerBase`, and `src/exchange/base.py`, in
`ExchangeInterface`, publish five members under one name with different
contracts. One object cannot publish both of each pair, so the two are
reconciled by a holder rather than by a merge.

```
member             BrokerBase takes                 ExchangeInterface takes
connect            key, secret, paper               key, secret, passphrase
place_order        quantity, limit, stop, tif       type, amount, price, coid
get_order          order id                         order id and market
get_open_orders    nothing                          a market
cancel_order       order id, answers a boolean      order id and market, an Order
```

The two also carry separate `OrderSide` and `OrderType` enumerations.
`src/stocks/broker_exchange.py`, in `BROKER_SIDES` and `BROKER_ORDER_TYPES`,
maps between them by member and never by spelling.

### What the window builds, and where each object sits

```mermaid
flowchart LR
    A[Start press] --> B[_connect_exchange_for_bot]
    B -->|broker_serves_sector| C[_connect_broker_for_bot]
    C --> D[_held_broker or a fresh BrokerBase]
    D --> E[_broker_exchange: one BrokerExchange per broker]
    E --> F[bot.exchange]
    D --> G[_open_broker_session]
    G --> H[_read_broker_markets]
```

The broker itself stays in `_exchange_connectors`, which `_held_broker`,
`_live_connector` and the connector pumps read. `_broker_exchanges` holds the
`BrokerExchange`, one per broker object, so `BotManager.set_connector` registers
one object per venue and every bot on that broker trades through it.

### What a broker answers, member by member

`src/trading/bot_container.py`, in `BotContainer` and `guarded_place_order`, and
the mixins under `src/trading/scrumming/` read twenty-three members on
`bot.exchange`. Seven were already on `BrokerBase`; the rest are answered by
translation.

```
member                 what BrokerBase publishes        BrokerExchange answers from
exchange_id            exchange_id                      the broker
display_name           display_name                     the broker
is_connected           is_connected                     the broker
add_scan_symbol        add_scan_symbol                  the broker
remove_scan_symbol     remove_scan_symbol               the broker
set_history_callback   set_history_callback             the broker
release                release                          the broker
held_assets            held_assets                      the broker
get_markets            asset_infos over held_assets     the held asset list
get_ticker             get_quote                        a StockQuote
get_ohlcv              get_bars                         bars, moments as epoch ms
get_balance            get_account, get_position        cash, or a held quantity
get_balances           get_account, get_positions       cash and every position
place_order            place_order                      a StockOrder
get_order              get_order                        a StockOrder
get_order_by_client_id get_order_by_client_id           a StockOrder, on Alpaca alone
get_open_orders        get_open_orders                  the book, narrowed here
cancel_order           cancel_order                     a boolean
await_bulk_read_slot   nothing                          the interface default
get_spot_positions     get_positions                    SpotPositions, each broker's own figures
get_asset_logo_url     nothing                          an empty string
get_orderbook          get_quote                        one level, the best bid and ask
get_my_trades          list_fills                       Trade rows, where PUBLISHES_FILL_HISTORY
```

`get_spot_positions` reads each figure a broker's `get_positions` publishes, and
a figure the broker's route does not publish reads None.

`asset_infos` is the build half of `record_markets`, split out so `get_markets`
reads the markets the session already obtained and leaves the recording
untouched.

### Depth, fills and the held amount on a broker

**Depth.** A broker answers one level, the best bid and ask its quote reads,
and the platform reads no deeper book. Alpaca's price is its latest trade, read
on the trade route beside the quote.

**Fills.** Five brokers publish a fill history and two do not. A broker that
publishes none answers no fill, so its bot's venue-side realised profit and fee
total have no reading. A broker's cost basis and unrealised figure read off its
own positions route where the route publishes them, and read None where it does
not. The order path is unaffected: the ladder sizes from the recorded market
rules and the bot's own lots.

```
src/stocks/broker_exchange.py, in BrokerExchange.get_orderbook   one level from get_quote
src/stocks/broker_exchange.py, in BrokerExchange.get_my_trades   BrokerBase.list_fills
alpaca, etrade, ibkr, tastytrade, webull                          PUBLISHES_FILL_HISTORY True
robinhood, schwab                                                 raises NO_FILL_HISTORY
```

**No locked figure.** A broker publishes no held-against-orders amount on a
position or on an account, so `_position_balance` and `_cash_balance` answer
`used` of 0.0 and carry the whole quantity as free. `Balance.used` is carried
through `src/exchange/data_pool.py` and read for no decision.

**Alpaca crypto.** A crypto bot's held amount is read on Alpaca's positions
route under its coin's dollar pair written with no slash, the legacy form
Alpaca's crypto page says its API still supports. A position row in either form
files under its coin.

```
src/stocks/alpaca_connector.py, in position_symbol   the symbol a held amount is read under
src/stocks/alpaca_connector.py, in pair_symbol       a legacy crypto row read as its pair
src/stocks/alpaca_connector.py, in latest_path       the quote and trade routes of a pair or a stock
```

### The refusals that were added, and the ones that did not move

`src/stocks/broker_exchange.py`, in `place_order`, refuses before the broker is
reached: a size that is not a finite positive number, a limit order naming no
finite positive price, an order type `BROKER_ORDER_TYPES` does not hold, and a
side `BROKER_SIDES` does not hold. Each raises `ValueError` naming the venue and
what it could not shape.

Nothing in `guarded_place_order` moved. Its pre-flight refusals, its expiry
close and the session hold are untouched, and a broker bot and a crypto bot
refuse the same amount with the same sentence.

### What a bot can do on each broker sector

```
venue       sector        route     a bot starts   the exchange it holds
robinhood   crypto        REST      yes            RobinhoodCryptoConnector
robinhood   stocks        protocol  yes            BrokerExchange
robinhood   commodities   protocol  yes            BrokerExchange
robinhood   indices       protocol  yes            BrokerExchange
robinhood   forex         protocol  yes            BrokerExchange
alpaca      stocks        REST      yes            BrokerExchange
alpaca      commodities   REST      yes            BrokerExchange
alpaca      indices       REST      yes            BrokerExchange
alpaca      crypto        REST      yes            BrokerExchange
```

### What this unit drove

Every reading ran with the home directory redirected to a scratch tree, every
socket outside loopback refused, and each venue's own transport replaced by a
stand-in shaped from that route's published reply. No credential was real and no
order body left the machine.

```
reading                               what it reported
twenty rows, venue by sector          four Robinhood and four Alpaca sectors
                                      moved from no to yes; the crypto sectors
                                      and Coinbase read the same on both trees
twenty-two members                    ten absent and three mis-shaped on
                                      BrokerBase; all twenty-two answered or
                                      named their refusal on BrokerExchange
the approval guard                    unread refused the order, read reached
                                      the route
the session-route guard               a broker naming no route refused, beside
                                      one that names a route and opened
an order refusal                      a non-finite size refused on a broker bot
                                      and on a crypto bot with one sentence
the adapter's own refusals            three shapes passed, seven refused
one adapter per broker                two bots on one broker held one object
```

Two limits, stated plainly. No reading used a real token, so nothing here proves
either venue accepts a live order from this program. And the fill ledger stays
unread on both brokers, so a broker bot's venue-side profit figures are blank
until a fill path is built.


## 2026-10-10 - Gate.io reaches all six of its sectors, and the venue refuses the account

Gate.io is offered under six sectors. Before this unit two of the six held no
market, one held twenty markets none of which was a currency, and two held
3418 option contracts between them. The venue publishes the sector of each of
its own assets on a public record, and the program now reads it.

### The sentences this overtakes

OVERTAKEN, quoted whole:

> | gateio | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |

True today: the venue serves six sectors and its own user agreement refuses a
United States person. Clause 2.10 states it does not intend to provide
services to "U.S. persons" and "expressly prohibit the same from using any of
our Services", and its restricted-locations page names the United States first.
`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` now holds
the venue, so a connect press shows "US account restricted" beside it.

OVERTAKEN, quoted whole:

> `src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` now holds
> the venue, so a connect press shows "US account restricted" beside it.

True today: the press records a `US_RESTRICTION_WARNING` naming those words and
no venue picker carries them. `src/exchange/ccxt_connector.py, in
exchange_label` composes the note, and its only reader is
`src/exchange/ccxt_connector.py, in list_supported_exchanges`, which no screen
calls. The first-run wizard's own `exchange_label` in
`src/gui/main_tabs/init_wizard_surface.py` is a different function and notes a
passphrase alone. So the refusal reaches the log and not the button, and
putting it on the button is its own row.

### The six sectors, and what each costs

| Sector | Verdict | The cost |
| --- | --- | --- |
| crypto | yes-if | the venue's terms refuse a U.S. person |
| stocks | yes-if | the same account refusal |
| commodities | yes-if | the same account refusal |
| forex | yes-if | the same account refusal |
| indices | yes-if | the same account refusal |
| futures_perps | yes-if | the same account refusal, and one contract of 619 refuses on the cash-amount shape |

Every sector has a market list, an order route, a published order body, a
position and fill read, candles and a built variant. No sector reads no and no
sector reads not established.

### The venue publishes its own sectors, so the program stops guessing

Gate.io's `/spot/currencies` record carries a `category` list per asset code.
Its words are the platform's own: `stocks`, `indices`, `forex` and
`commodities` are live class names, and `metals` already resolves onto
commodities. `src/exchange/ccxt_connector.py, in _published_asset_sectors`
reads that record through the library's own public method and answers one
sector per asset code.

```
the method                   publicSpotGetCurrencies
codes answered               5640
codes carrying a sector        607    stocks 567, commodities 18,
                                      indices 18, forex 4
```

`src/exchange/ccxt_connector.py, in market_asset_class` takes that sector ahead
of the base and quote codes. An empty list is the venue's own answer, so for a
venue publishing such a record the codes are not read at all.

### Why the codes had to stop being read

The classifier called a market forex when both legs resolved to a currency
code. Gate.io lists tokens and equity contracts whose tickers are the same
three letters, and the venue's own record names each one.

| The code | What the program called it | What the venue names |
| --- | --- | --- |
| AMD | the Armenian dram | Advanced Micro Devices |
| COP | the Colombian peso | ConocoPhillips |
| NOK | the Norwegian krone | Nokia |
| CAD | the Canadian dollar | Caduceus Protocol |
| MNT | the Mongolian tugrik | Mantle |
| SCR | the Seychellois rupee | Scroll |

Three of those are share contracts, so the forex sector held equities while the
stocks sector held nothing.

### An option contract is refused, not sized as a perpetual

3418 of the venue's 6677 markets are option contracts, and every one recorded
under futures and perpetuals or under commodities.
`src/trading/ata_spm.py, at CLASS_OPTIONS` names the sector an option records
under, and `ASSET_CLASSES` omits it, so no screen offers it.
`src/trading/scrumming/sizing.py, in sector_variant` then names
"options Scrumming", which `VARIANTS_BUILT` lacks, and the market is refused.

`src/gui/main_tabs/asset_class_surface.py, in symbol_class` answered crypto for
any recorded label its resolver did not know, which would have put all 3418
rows in the crypto list. Its own docstring says it answers crypto for a symbol
the recording holds none for, so the code disagreed with the contract it
states. It now answers crypto only where the recording holds no row.

### What the six sectors hold

| Sector | Markets before | Markets after | The variants its markets select |
| --- | --- | --- | --- |
| crypto | 2187 | 2031 | Crypto Scrumming |
| stocks | 0 | 565 | Stock Scrumming, Whole Unit Scrumming |
| commodities | 8 | 20 | Commodity Scrumming, Whole Unit Scrumming |
| forex | 20 | 6 | Forex Scrumming |
| indices | 0 | 18 | Index Scrumming, Whole Unit Scrumming |
| futures_perps | 1044 | 619 | Futures Scrumming, Whole Unit Scrumming |

612 markets moved sector. No variant was added.

### The two order bodies the six sectors take

Crypto, stocks and commodities reach a spot pair. Forex, indices and futures
reach a contract. Each body below was built by the library's own request
builder with the transport replaced, so nothing reached the venue.

```
POST /spot/orders
  {"currency_pair": "AAPLX_USDT", "type": "limit", "account": "spot",
   "side": "sell", "amount": "5", "price": "100"}

POST /futures/usdt/orders
  {"contract": "SPX500_USDT", "size": -5, "settle": "usdt",
   "price": "7807.18"}
```

The spot `amount` reads as a cash amount on a market buy and a unit count on a
market sell, which `src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY`
already held for this venue. The futures body carries no cash field on either
side, so that rule does not reach the three sectors served there.

### What the Gate.io unit drove

```
reading                               what it reported
6677 active markets, classified       612 moved sector; blinding the venue's
                                      own record returns every one of them
one order body per sector, twelve     six sectors, two endpoints, nothing sent
the transport, replaced               fetch2, fetch and load_markets all raised
                                      before any body was built
the option rows                       3418 recorded, 0 reaching any sector list
the step-five subtraction             six sectors offered, six with markets,
                                      one market of 6659 refused
the venue's own host                  a real path answered 200 and an invented
                                      one answered 400, in the same run
```

Two limits, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program. And the venue will not
open an account to a United States person, so every yes above is an order path
and not a trade the operator can place today.

---

## 2026-10-10 - Bitget records its own sectors, and the venue refuses the account

Bitget is offered under five sectors. Before this unit the stocks sector held
no market while the venue listed 3141 of them, the forex sector held sixteen
markets none of which was a currency, and the indices sector held none and the
venue publishes none. Bitget publishes the sector of every market it lists on a
public record, and the program now reads it.

### The Bitget sentences this overtakes

OVERTAKEN, quoted whole:

> | bitget | crypto spot | no refusal recorded, 2026-08-28 | key, secret and passphrase | `src/exchange/ccxt_connector.py, in PASSPHRASE_EXCHANGES` |

True today: the venue serves four sectors by its own record and its own Terms
of Use refuse a United States person. Section 1 defines "Prohibited Countries"
as a list "including ... the United States (including the following U.S.
Territories: Puerto Rico, Guam, U.S. Virgin Islands, American Samoa and the
Northern Mariana Islands ...)", section 2.8 requires the account holder to be
"not a Restricted Person", which section 1 defines as one who "resides or is
established, or has operations in any of the Prohibited Countries", and section
11.1(xvii) forbids anyone to "access, use, or attempt to access or use,
Services directly or indirectly with (1) jurisdictions Bitget has deemed high
risk, including but not limited to, the Prohibited Countries".
`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` now holds
the venue, so a connect press records the refusal in the log. No venue picker
carries those words, for the reason the Gate.io section above records.

OVERTAKEN, quoted whole:

> | bitget | yes | yes | — |

True today: the bot's shape fits and no order can reach the venue from a United
States account, so the row belongs with poloniex and huobi rather than with
Kraken. The venue's address is not the obstacle. Its public endpoints answer
this address, and the refusal is an account matter.

### The five sectors, and what each costs

| Sector | Verdict | The cost |
| --- | --- | --- |
| crypto | yes-if | the venue's terms refuse a U.S. person |
| stocks | yes-if | the same account refusal |
| commodities | yes-if | the same account refusal |
| futures_perps | yes-if | the same account refusal, and two markets of 876 refuse on the cash-amount shape |
| indices | yes-if | the same account refusal, and the venue files its index funds under stocks, so the sector lists no market of its own |

Forex is the sixth sector and the screen does not offer Bitget under it. The
venue publishes no currency family on any of its 4603 instrument rows, and no
spot pair it lists has two national-currency legs. That is a proven absence and
not an unknown one.

### Bitget publishes its own sectors, so the program stops guessing

`GET /api/v3/market/instruments` carries a `symbolType` per market and needs no
key. The record is read five times, once per product type, because the venue
refuses a call that names no category.

```
with no category parameter   400172 "Parameter verification failed"
category=SPOT                3389 rows   stock 2809, crypto  578, metal 2
category=USDT-FUTURES         820 rows   crypto 478, stock  332, metal 7,
                                         commodity 3
category=COIN-FUTURES          24 rows   crypto  24
category=<stablecoin>-FUTURES   49 rows   crypto  49
category=MARGIN               321 rows   crypto 321
                             ----
                             4603 rows
```

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` holds the
method, the five requests, the field naming the asset code, the field naming
the sector, and the venue's own four words.

```
stock      -> stocks           metal     -> metals, retired onto commodities
commodity  -> commodities      crypto    -> NO_PUBLISHED_FAMILY
```

`crypto` maps onto nothing on purpose. Gate.io says the same thing by leaving
an asset's category list empty, and Bitget says it with a word. Either way the
venue is stating the asset belongs to no family outside crypto, and
`src/exchange/ccxt_connector.py, in is_contract_market` still decides whether
the market is a spot pair or a perpetual. Mapping the word onto the crypto
class instead moved 526 perpetual contracts out of the futures sector, which
the drive caught before this section was written.

### Why the tickers had to stop being read

Sixteen markets read as forex and every one was a ticker collision.

```
AMD/USDT:USDT   Advanced Micro Devices, read as the Armenian dram
COP/USDT:USDT   ConocoPhillips, read as the Colombian peso
NIO/USDT:USDT   NIO Inc., read as the Nicaraguan cordoba
RON/USDT        the venue publishes stock, read as the Romanian leu
RWF/USDT        the venue publishes stock, read as the Rwandan franc
eleven more     a dollar stablecoin against a currency or another stablecoin
```

### What the five sectors hold

Measured over all 4258 active markets the library loads, with the home
redirected and no order placed.

| Sector | Markets before | Markets after |
| --- | --- | --- |
| crypto | 3368 | 571 |
| stocks | 0 | 3141 |
| commodities | 8 | 12 |
| futures_perps | 866 | 534 |
| indices | 0 | 0 |
| forex | 16 | 0 |

3156 markets moved, and every move is named by where it came from.

| From | To | Markets |
| --- | --- | --- |
| crypto | stocks | 2807 |
| futures_perps | stocks | 329 |
| forex | crypto | 10 |
| forex | stocks | 5 |
| futures_perps | commodities | 4 |
| forex | futures_perps | 1 |

The 2807 are tokenised equity spot pairs and the 329 are equity perpetuals, so
the stocks sector gains its markets from two product lines at once. The four
that reach commodities are the energy contracts and copper, which no list of
precious metals can carry.

### The indices sector lists no Bitget market, and the exposure is still reachable

`symbolType` reads `index` on none of the 4603 rows, against a control of 3141
rows reading `stock`. Eight index-fund tokens are listed and the venue publishes
each one as a stock.

```
RSPYUSDT SPY    RQQQUSDT QQQ    RDIAUSDT DIA    RIWMUSDT IWM
RVOOUSDT VOO    RIVVUSDT IVV    RVTIUSDT VTI    REEMUSDT EEM
```

So the operator reaches the identical product under stocks. The indices row
stays on the screen and its empty market list is recorded here, because
removing a sector from a venue is the operator's decision.

The two sentences above are overtaken, and both are kept as written. The indices
row is off the screen for Bitget. A venue is now listed only under a sector where
it trades a market, and these eight funds record under stocks.

### The order bodies the sectors take

Crypto, stocks and commodities reach a spot pair. Futures and perpetuals reach
a contract. Bitget's own Place Order page states the size unit per order type.

> **Spot/Margin market buy orders**: the unit is quote coin
> **Limit and market sell orders**: the unit is base coin
> **COIN-Futures**: The unit is quote coin

For its two stablecoin-margined futures lines, the same page gives the unit as
base coin.

`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` now holds the
venue, so `src/trading/scrumming/sizing.py, in whole_unit_buy_needs_limit`
answers True for 36 of the venue's markets. Each of those 36 is a spot market
whose published step is a whole unit, and each now takes a limit order in place
of a market buy. The futures body carries a unit count on both sides, so the
rule does not reach the contract sector.

Two markets take the COIN-Futures shape and both are the venue's own demo
symbols, `SBTC/SUSD:SBTC` and `SETH/SUSD:SETH`.
`src/exchange/ccxt_connector.py, in quote_contract_size_shapes` answers a cash
amount on both sides, and `src/trading/scrumming/sizing.py, in
size_shape_refusal` names the cash-amount variant as not built, so each refuses
before the connector.

### What the Bitget unit drove

```
reading                               what it reported
4258 active markets, classified       3156 moved sector; blinding the venue's
                                      own record leaves 24 moving, which are
                                      the 24 the ticker heuristic had guessed
get_markets end to end                4258 rows recorded, every one naming a
                                      sector, into a redirected home
the live recording, read read-only    one venue, coinbase, 2148 rows, no
                                      bitget key, modification time and size
                                      identical before and after
Gate.io's own reading, after the      5640 codes, 607 carrying a sector,
record was renamed                    identical to its own page
the step-five subtraction             five sectors offered, four with markets,
                                      two markets of 4258 refused
the venue's own host                  a real path answered 200 and an invented
                                      one answered 404, in the same run
```

Two limits, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program. And the venue will not
open an account to a United States person, so every yes above is an order path
and not a trade the operator can place today.

---

## 2026-10-10 - OKX publishes a numbered asset category, and a United States customer trades a different company

OKX is offered under five sectors. Before this unit the stocks sector held no
market while the venue listed 400 of them, the forex sector held twenty-seven
markets none of which was a currency, and the indices sector held none and the
venue publishes none. OKX publishes the asset category of every instrument it
lists on a public record, and the program now reads it.

### The OKX sentence this overtakes

OVERTAKEN, quoted whole:

> | okx | yes | yes | — |

True today: the bot's shape fits, and an order reaching the venue from a United
States account reaches a different company from the one this program registers.
OKX's own
[US Licenses page](https://www.okx.com/en-us/help/us-licenses) states "The OKX
digital asset trading platform for United States customers is provided by OKX
INC." and "OKX INC. does not provide services to residents of the following
states and territories at this time: New York, American Samoa, Guam, Northern
Mariana Islands, and the U.S. Virgin Islands." Its
[Terms of Service](https://www.okx.com/help/360021813691) clause 3.1 names that
company as "OKX INC., a Delaware corporation ("OKX US"), which operates under
the OKX brand, for Users who are residents of one of OKX US's approved
operating locations within the United States and its territories."

The venue id this program registers is the global company on `www.okx.com`.
`src/exchange/ccxt_connector.py, at SUPPORTED_EXCHANGES` holds `okx` and holds
no id for the United States company, whose host is `us.okx.com` and whose
library id is `okxus`. So the second column is a yes for the order shape and
the transport, and a no for the account a resident of an approved United States
location would hold. That is a venue id of its own, with its own credential
form and its own gate log, and this unit records it rather than building it.

### OKX is the first venue in this run that does not refuse the account itself

Gate.io's user agreement refuses "U.S. persons" as a class and Bitget's Terms
of Use name "the United States" in its Prohibited Countries. OKX names neither.
Its
[Risk & Compliance Disclosure](https://www.okx.com/en-us/help/risk-compliance-disclosure),
Section 3, lists among its restricted locations only "certain jurisdictions
within the United States of America including all U.S. territories such as
Puerto Rico, American Samoa, Guam, Northern Mariana Island, and the U.S. Virgin
Islands (St. Croix, St. John and St. Thomas)".

So neither refusal set gains this venue.
`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` and
`src/exchange/ccxt_connector.py, at US_IP_BLOCKED_EXCHANGES` both read without
it, and both already read that way. The venue's public endpoints answer this
address: four instrument routes answered 200 and an invented route on the same
host answered 404, in the same run.

### OKX, the five sectors and what each costs

| Sector | Verdict | The cost |
| --- | --- | --- |
| crypto | yes | nothing |
| stocks | yes-if | the venue's own category must reach the recording, or all 400 markets record under the wrong sector |
| commodities | yes-if | the same record; 7 of the 21 are energy, copper or dated gold and no list of precious metals carries them |
| futures_perps | yes | the sector is correct for 483, and 269 of the 751 belong elsewhere until the record lands |
| indices | no | the venue's own category vocabulary holds no index number, and its nine index-fund tickers all publish Stocks |

Forex is the sixth sector and the screen does not offer OKX under it. The
venue's own vocabulary names a Forex number and the venue publishes that number
on none of its 2191 instrument rows. That is the strongest proven absence in
this run: the door exists in the venue's own list and the venue puts nothing
behind it.

### OKX publishes its own asset categories as numbers

`GET /api/v5/public/instruments` carries an `instCategory` per instrument and
needs no key. The venue's own API documentation states the field and its whole
vocabulary.

> The asset category of the instrument's base asset (the first segment of the
> instrument ID). [...] 1: Crypto 3: Stocks 4: Commodities 5: Forex
> 6: Bonds "": Not available

The sentence left out gives a crypto perpetual swap as its example, whose
category is the category of its crypto base.

The record is read four times, once per instrument type, because the venue
refuses a call that names none.

```
with no instType parameter   50014 "Parameter instType can not be empty."
instType=SPOT                1160 rows   1: 1013, 3: 135, 4: 4, "": 8
instType=MARGIN               266 rows   1:  172, 3:  92, 4: 2
instType=SWAP                 500 rows   1:  301, 3: 190, 4: 9
instType=FUTURES              265 rows   1:  182, 3:  75, 4: 8
                             ----
                             2191 rows, 687 distinct base codes
```

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` holds the
method, the four requests, the field naming the instrument id, the separator
the base code ends at, the field naming the category, and the venue's own five
numbers.

```
3 -> stocks        4 -> commodities      5 -> forex
1 -> NO_PUBLISHED_FAMILY                 6 -> NO_PUBLISHED_FAMILY
```

`1` maps onto nothing for the reason the Bitget section above records: the venue
is stating the asset belongs to no family outside crypto, and
`src/exchange/ccxt_connector.py, in is_contract_market` still decides whether
the market is a spot pair or a perpetual. `6` maps onto nothing because
`src/trading/ata_spm.py, at ASSET_CLASSES` draws no bonds sector, and the venue
publishes that number on no instrument either way.

OKX is the first venue to name its base code only inside a composite id. Its
own documentation calls `instCategory` the category of "the first segment of the
instrument ID", so `src/exchange/ccxt_connector.py, at ASSET_CODE_LEG` names the
separator and `src/exchange/ccxt_connector.py, in _read_asset_sector_rows` reads
the code off the text before it. Gate.io and Bitget each publish a base-code
field and their rows take the default, which is no separator and the field read
whole. Both readings are unchanged after the change.

The venue also publishes when it moves an instrument between categories. Its own
change log entry for 2026-04-22, headed "Reclassification of instCategory for
commodity instruments" and marked a breaking change:

> The following instruments now return instCategory = 4 (Commodities) instead
> of 1 (Crypto): XAU-USDT-SWAP XAG-USDT-SWAP XPD-USDT-SWAP XPT-USDT-SWAP
> XCU-USDT-SWAP NG-USDT-SWAP CL-USDT-SWAP BZ-USDT-SWAP

### Why the tickers had to stop being read on OKX

Twenty-seven markets read as forex and every one was a ticker collision.

```
RON against the euro, a dollar stablecoin and USDT   Ronin, read as the Romanian leu
SCR against the euro, a dollar stablecoin and USDT   Scroll, read as the Seychellois rupee
AMD/USDT:USDT                                        Advanced Micro Devices, read as the Armenian dram
AMD dated, against the dollar, code 310711           the same company, dated
NOK/USDT:USDT                  Nokia, read as the Norwegian krone
eighteen more                  a dollar or euro stablecoin against a currency
                               or against another stablecoin
```

Two of the twenty-seven have two national-currency legs by the program's own
fiat list, `RON/EUR` and `SCR/EUR`, and the venue publishes both bases as
Crypto. The control for that reading is 437 spot pairs whose quote alone is a
national currency, so the search could have found a currency pair if one
existed.

### What OKX’s five sectors hold

Measured over all 4559 active markets the library loads, with the home
redirected and no order placed.

| Sector | Markets before | Markets after |
| --- | --- | --- |
| crypto | 1125 | 1013 |
| stocks | 0 | 400 |
| commodities | 14 | 21 |
| futures_perps | 751 | 483 |
| indices | 0 | 0 |
| forex | 27 | 0 |

431 markets moved, and every move is named by where it came from.

| From | To | Markets |
| --- | --- | --- |
| futures_perps | stocks | 262 |
| crypto | stocks | 135 |
| forex | crypto | 23 |
| futures_perps | commodities | 7 |
| forex | stocks | 3 |
| forex | futures_perps | 1 |

The 135 are tokenised equity spot pairs, named with an `X` prefix — `XAAPL-USDT`
is Apple and `XAMZN-USDT` is Amazon — and the 262 are equity contracts, so the
stocks sector gains its markets from two product lines at once. The seven that
reach commodities are the energy contracts, copper and the dated gold
contracts, which no list of precious metals can carry.

Blinding the venue's own record leaves 41 markets moving, which are exactly the
27 forex and 14 commodities rows the ticker heuristic had guessed. So the 431 is
a reading of OKX's record and not of the instrument.

Eight spot rows publish `instCategory ""`, the venue's own "Not available", and
all eight carry its own `state: preopen`: `XFLY-USDT`, `XAMC-USDT`, `XBB-USDT`,
`XQNT-USDT`, `XCGNX-USDT`, `XFWDI-USDT`, `XIONQ-USDT` and `XINFQ-USDT`. They
record as crypto, which is what the venue answers for them today.

A further 2642 contracts are options. `src/exchange/ccxt_connector.py, in
market_asset_class` answers `options` for every one,
`src/trading/ata_spm.py, at ASSET_CLASSES` omits that class, and
`src/trading/scrumming/sizing.py, in sector_variant` names a variant
`src/trading/scrumming/sizing.py, at VARIANTS_BUILT` lacks, so each refuses
before the connector.

### The indices sector lists no OKX market, and the exposure is still reachable

No index number exists in the venue's own vocabulary, against a control of 492
rows publishing Stocks. Nine index-fund tickers are listed and the venue
publishes each one as a stock.

```
SPY  QQQ  IWM  EWY  EWZ  SMH  SOXL  TQQQ  XLE
all nine, published instCategory   3
```

So the operator reaches the identical product under stocks. The indices row
stays on the screen and its empty market list is recorded here, because
removing a sector from a venue is the operator's decision.

The two sentences above are overtaken, and both are kept as written. The indices
row is off the screen for OKX. A venue is now listed only under a sector where it
trades a market, and these nine funds record under stocks.

### The order bodies OKX’s sectors take

Crypto, stocks and commodities reach a spot pair. Futures and perpetuals reach
a contract. OKX's own order page makes the size unit a setting rather than a
fixed rule.

> Order quantity unit setting for sz. base_ccy: Base currency, quote_ccy: Quote
> currency. Only applicable to SPOT Market Orders. Default is quote_ccy for buy,
> base_ccy for sell

The venue's own default for a spot market buy is therefore a cash amount, and
that default never reaches an order this program places. The library sets the
field on every spot order and its own default for the field is the base
currency, so `tgtCcy` goes out as `base_ccy` and `sz` stays a unit count.
`src/exchange/ccxt_connector.py, at EXCHANGE_OPTIONS` sets nothing for this
venue, so nothing in this tree changes that.

```
the request built for a market buy of 0.001 at 50000
okx       sz 0.001       tgtCcy base_ccy       a unit count
bitget    size 50                              a cash amount
```

`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` therefore keeps its
four venues and does not gain this one, and
`src/trading/scrumming/sizing.py, in whole_unit_buy_needs_limit` answers False
for every OKX market. The reading sits in the comment beside the set so the
next venue does not derive it again.

### What the OKX unit drove

```
reading                               what it reported
4559 active markets, classified       431 moved sector; blinding the venue's
                                      own record leaves 41 moving, which are
                                      the 41 the ticker heuristic had guessed
_published_asset_sectors end to end   687 base codes, 311 naming a family, read
                                      through the real connector method with no
                                      credential and the home redirected
Gate.io's and Bitget's own readings   both unchanged after the separator was
                                      added, because neither names one
the step-five subtraction             five sectors offered, three with markets
                                      of their own, and forex offered to none
the venue's own host                  four real routes answered 200 and an
                                      invented one answered 404, in the same run
the venue's own refusal sets          neither set gains the venue, with the
                                      two control venues reading as before
```

Two limits, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program. And a resident of an
approved United States location holds an account with OKX INC. on `us.okx.com`,
which no venue id in this tree reaches, so every yes above is an order path on
the global company and not a trade that account can place today.

## 2026-10-11 - OKX US becomes a venue of its own, and its spot sectors trade

A United States resident does not trade on the OKX this program registered. He
trades with OKX INC., a Delaware corporation, on `us.okx.com`, and until this
unit no venue id in this tree reached that host. The id is now registered, the
venue reads its own asset categories, and four of its six sectors are offered.

### The OKX sentences this overtakes

OVERTAKEN, quoted whole:

> That is a venue id of its own, with its own credential form and its own gate
> log, and this unit records it rather than building it.

True today: it is built. `src/exchange/ccxt_connector.py, at
SUPPORTED_EXCHANGES` holds `okxus`, `src/exchange/ccxt_connector.py, at
PASSPHRASE_EXCHANGES` asks for its passphrase, and
`src/core/log_paths.py, in gate_log_path` composes
`trade/gate/okxus/<sector>/gate.log` for each of its four sectors.

OVERTAKEN, quoted whole:

> And a resident of an approved United States location holds an account with
> OKX INC. on `us.okx.com`, which no venue id in this tree reaches, so every
> yes above is an order path on the global company and not a trade that account
> can place today.

True today: the account has a venue id. `CCXTConnector("okxus")` builds, where
before this unit it raised `Unsupported exchange 'okxus'`, and the Exchanges tab
and the first-run wizard both offer it because both narrow one list.

### What the US company publishes, and what it does not

OKX INC's own
[U.S. Terms of Service](https://www.okx.com/en-us/help/terms-of-service-us),
section 1.1, Trading Services, states "we provide online digital asset trading
account services and a platform for spot trading digital assets" and that it
"may facilitate margin lending". The document names no future, no perpetual and
no option anywhere.

Its
[U.S. Licenses page](https://www.okx.com/en-us/help/us-licenses) states "OKX
INC. does not provide services to residents of the following states and
territories at this time: New York, American Samoa, Guam, Northern Mariana
Islands, and the U.S. Virgin Islands." That is an exclusion of named states and
territories, not a refusal of a United States person, so neither
`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` nor
`src/exchange/ccxt_connector.py, at US_IP_BLOCKED_EXCHANGES` gains this venue.

### The instrument endpoint does not narrow to the company

This is the reading every count on this page depends on. OKX's instrument
endpoint answers the same catalogue on every one of the company's hosts.

```
GET /api/v5/public/instruments   us.okx.com   eea.okx.com   www.okx.com
                      SPOT            1152          1152          1160
                      MARGIN           266           266           266
                      SWAP             500           500           500
                      FUTURES          265           265           265
```

The United States host and the European host answer an identical instrument
list on all four product types. The eight rows the global host holds beyond
them are the eight the OKX unit named as uncategorised and pre-open, and that
eight-row difference is the control: the comparison can see a difference when
one exists, so the identical lists are a reading and not a failed fetch.

So the row count names the exchange's catalogue and not the company's offering.
What a United States account may trade is read from OKX INC's own pages, quoted
above, and never from the count.

### OKX US, the four offered sectors and what each costs

| Sector | Verdict | The cost |
| --- | --- | --- |
| crypto | yes | nothing. 1013 markets, 946 stepping in fractions and 67 in whole units |
| stocks | yes-if | all 135 markets are Unified Tokenized Stocks and the product's own terms refuse a United States resident. The sector records correctly and the operator decides whether to open a bot in it |
| commodities | yes | nothing. Four markets, all stepping in fractions |
| indices | no | the venue's own category vocabulary holds no index number, and its eight index-fund tickers all publish Stocks |

Futures and perpetuals, and forex, are the two sectors the screen does not offer
this venue. The library's own `okxus` asks for spot alone, so none of the 1152
markets it loads is a contract, and OKX INC's Terms name a spot platform. The
venue's own vocabulary names a Forex number and the venue publishes that number
on none of its 2183 instrument rows.

### The tokenised stock refuses the account that holds the venue

Every one of the 109 stock base codes OKX US lists carries an `X` prefix, which
is the venue's own naming for its Unified Tokenized Stock product: its
[listing page](https://www.okx.com/en-us/help/okx-to-list-unified-tokenized-stocks-for-spot-trading)
states each asset is "named by an uppercase 'X' prefixed to the stock ticker
(e.g., XAAPL, XTSLA)". The prefix alone does not identify the product — six
crypto codes also carry it — and the venue's own
category number does.

OKX's
[Unified Tokenized Stock Trading Terms and Conditions](https://www.okx.com/en-us/help/unified-tokenized-stock-trading-terms-and-conditions),
effective 15 July 2026, require that the holder "is not a U.S. Person as
defined under Reg S" and "is not located in, incorporated in, or current
resident of the United States", and state "Resale or transfer of UTS to U.S.
Persons or within the United States is prohibited."

An OKX INC account holder is a United States resident by the Licenses page's own
definition of the company. So the stock markets this venue lists are products
the venue's own terms forbid that account to hold. The recording still names
them stocks, because that is the sector they are in. An order into one of them
is refused before it is sent, and the refusal names those terms.

Code: `src/exchange/ccxt_connector.py, in UNIFIED_TOKENIZED_STOCK_REFUSAL`; `src/exchange/ccxt_connector.py, in is_stock_market`

### OKX US publishes the same numbered categories as OKX

`GET /api/v5/public/instruments` on `us.okx.com` carries an `instCategory` per
instrument and needs no key, and the company's own
[API reference](https://app.okx.com/docs-v5/en/) — which states
`REST: https://us.okx.com` for production — carries the same vocabulary as the
global reference: "1: Crypto 3: Stocks 4: Commodities 5: Forex 6: Bonds "": Not
available".

So the field and the words are shared, and the requests are not.
`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` gives this venue
its own record asking for `SPOT` alone, because the library's own `okxus` sets
`fetchMarkets` to spot and declares swap, future and option all absent. Asking
for a product type the connector never loads would add asset codes no market
reads.

| What the venue publishes on its spot rows | Count |
| --- | --- |
| 1, Crypto | 1013 |
| 3, Stocks | 135 |
| 4, Commodities | 4 |
| 5, Forex | 0 |
| 6, Bonds | 0 |
| no category at all | 0 |

The record reads the `baseCcy` field, which the venue publishes on all 1152 spot
rows and on none of its 500 perpetual or 265 dated rows. That is why
`src/exchange/ccxt_connector.py, at ASSET_CODE_LEG` exists for the global record
and this one does not need it. Driven both ways through
`src/exchange/ccxt_connector.py, in _read_asset_sector_rows`, the
`baseCcy` reading and the instrument-id reading produced the same 413 codes and
an identical map, and no spot row disagreed with the other.

### What the four sectors hold

| Sector | Markets | What they are |
| --- | --- | --- |
| crypto | 1013 | spot pairs, 946 stepping in fractions and 67 in whole units |
| stocks | 135 | tokenised shares and funds under 109 codes, all stepping in fractions |
| commodities | 4 | `PAXG-USDT`, `PAXG-TRY`, `XAUT-USDT` and `XAUT-TRY`, tokenised gold |
| indices | 0 | the venue publishes no index category |

Before this unit no market on this venue reached any sector, because the venue
had no id. Read against the global company's reading of the same tickers, the
venue's own record moves 158 of the 1152: 135 that the ticker read as crypto are
stocks, and 23 that the ticker read as forex are crypto. Blinding the record
leaves 27 moving, which are the 27 the ticker heuristic had guessed, so the 158
is a reading of the venue's record and not of the ticker.

The two commodity codes are the one place the ticker and the record agree
exactly: both name the same four markets. The seven energy and copper rows the
global company's reading missed are perpetual contracts, which this venue's
connector does not load.

### The indices sector lists no OKX US market, and the exposure is still reachable

`src/gui/main_tabs/asset_class_surface.py, at EXTRA_VENUE_CLASSES` offers this
venue under indices and its recording answers no market there, the same shape
Bitget and OKX carry. Eight index-fund tickers are listed — `XSPY`, `XQQQ`,
`XIWM`, `XEWY`, `XSMH`, `XSOXL`, `XTQQQ` and `XXLE` — and every one publishes
Stocks, so the exposure is reachable under stocks, subject to the tokenised
stock terms above.

The indices sector no longer offers OKX US. A venue is now listed only under a
sector where it trades a market, and these eight funds record under stocks.

### The order body OKX US takes

A spot market buy carries a unit count, not a cash amount. The library writes
the venue's own size-unit field on every spot order with its own default of the
base currency, and
`src/exchange/ccxt_connector.py, at EXCHANGE_OPTIONS` sets nothing against it
for this venue.

```
okxus  market buy   sz 0.001   tgtCcy base_ccy
okxus  market sell  sz 0.001   tgtCcy base_ccy
bitget market buy   size 50
```

All three calls asked for 0.001 units at a price of 50000.
`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` therefore keeps its
four venues and does not gain this one, and
`src/trading/scrumming/sizing.py, in whole_unit_buy_needs_limit` answers False
for every OKX US market. `src/exchange/ccxt_connector.py, in
declared_order_types` answers market and limit for the venue, off its own
capability map.

### What the OKX US unit drove

```
reading                               what it reported
the id, before and after              CCXTConnector("okxus") raised
                                      "Unsupported exchange" before and builds
                                      after, with okx building in both runs
1152 active markets, classified       158 moved sector against the ticker
                                      reading; blinding the venue's own record
                                      leaves 27 moving, the 27 the ticker had
                                      guessed
_published_asset_sectors end to end   413 base codes, 111 naming a family, read
                                      through the real connector method with no
                                      credential and the home redirected
record_venue end to end               1152 rows written to a scratch store and
                                      read back as 1013 crypto, 135 stocks and
                                      4 commodities
the four sectors on the screen         crypto 22 venues, stocks 21, commodities
                                      18 and indices 15, each one more than
                                      before, and the Add form offering the same
                                      count in every sector
Gate.io's, Bitget's and OKX's own     all three unchanged, code for code and
readings                              market for market, in both trees
the three hosts of one company        the United States and European hosts
                                      answered an identical instrument list on
                                      all four product types
the step-five subtraction             four sectors offered, three with markets
                                      of their own, and 135 of those markets
                                      refused to the account by the venue's own
                                      product terms
```

Two limits, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program. And the instrument
endpoint does not narrow to the United States company, so the market counts
above are the exchange's catalogue read on the company's host, and the company's
own pages are the only statement of what the account may trade.

## 2026-10-10 - Bitfinex records five sectors, and the venue refuses the account

Bitfinex connected and recorded nothing, because the connect threw. The throw is
fixed, the venue now records 288 markets across five sectors, and its own help
centre refuses a United States person an account on any of them.

### The one defect that hid the other seven connections

`src/exchange/ccxt_connector.py, in futures_asset_types` reads a market's
`info` and calls `.get` on it. Bitfinex serves its market metadata as arrays, so
all 288 of its market records carry `info` as a list and that call raised
`AttributeError: 'list' object has no attribute 'get'`. The throw happens inside
`src/exchange/ccxt_connector.py, in get_markets`, before
`src/exchange/market_rules_store.py, in record_venue` is ever called.

```
on the previous build          after the guard
futures_asset_type     raised on 288 of 288      answers on 288 of 288
futures_asset_types    raised on 288 of 288      answers on 288 of 288
record_price           raised on 288 of 288      answers on 288 of 288
trading_products       AttributeError            82 bases
trading_rules          AttributeError            82 bases
get_markets            AttributeError            288 markets, 288 rows recorded
```

Seven of the nine `info` readers in that module already carried the shape guard
and three did not. `src/exchange/market_inspector_fetcher.py, in trading_products`
and `in trading_rules` raised for the same reason, so a bitfinex connector in
the fleet also emptied the Market Inspector. Gemini is the second venue with
list-shaped market metadata, 345 of 345 markets, and the same guard covers it.
Kraken is the control: 1460 markets, every one a mapping, and no reader's answer
moved.

### The venue refuses a United States person, and the table did not say so

OVERTAKEN, quoted whole:

> | bitfinex | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |

True today: the refusal is recorded. Bitfinex's own
[U.S. Person FAQ](https://support.bitfinex.com/hc/en-us/articles/115003461254-U-S-Person-Frequently-Asked-Questions-FAQ)
states "According to the Bitfinex Terms of Service, if you are a United States
Citizen or United States Resident, you will not be able to use the Bitfinex
platform" and "No U.S. Person may directly or indirectly use any of the Services
or the Site. If you are a U.S. Person, you are strictly prohibited from opening
an account on Bitfinex." The same page adds "This includes if you are a U.S.
permanent resident or if you are an individual that holds a U.S. passport."

`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` now holds
the id, beside Gate.io, Bitget, Poloniex and Huobi.
`src/exchange/ccxt_connector.py, at US_IP_BLOCKED_EXCHANGES` does not: every
public bitfinex endpoint answered from this machine, so the refusal is on the
account and not on the address. The credential shape in the row is right — key
and secret, no passphrase, which `src/exchange/ccxt_connector.py, at
PASSPHRASE_EXCHANGES` confirms by omission.

### Forex joins the sector row

OVERTAKEN, quoted whole:

> | bitfinex | crypto, commodities, indices, futures_perps |

True today: `src/gui/main_tabs/asset_class_surface.py, at EXTRA_VENUE_CLASSES`
reads `commodities`, `forex`, `indices`, `futures_perps`, and
`asset_class_surface.venue_classes` answers those four with `crypto`, five in
all. Bitfinex announced the forex products itself on 2020-09-01: "Additional
Products (euro/tether (EUR/USDt), pound/tether (GBP/USDt) and yen/tether
(JPY/USDt))", with "The pound, euro and yen products track the respective change
in price of pound, euro and yen relative to the price of tether (USDt)." Its own
currency map labels `EUR` "Euro" and `GBP` "Pound Sterling", and both are margin
collateral. The yen product is no longer listed, and the Turkish lira perpetual
went to reduce-only on 2026-03-02 by the venue's own delisting notice.

### Bitfinex publishes no asset category, so no sector record is added

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` keeps its four
rows. Bitfinex's own
[configuration reference](https://docs.bitfinex.com/reference/rest-public-conf)
documents fifteen keys and not one carries an asset category: eight maps (`sym`,
`label`, `unit`, `undl`, `pool`, `explorer`, `tx:fee`, `tx:method`), five lists
and two info keys. Five invented keys were asked for and answered nothing, which
is the control that the reader can tell a key that exists from one that does
not.

```
pub:list:currency           255 rows      pub:map:currency:cat        0 rows
pub:list:pair:exchange      194 rows      pub:map:currency:type       0 rows
pub:list:pair:futures        94 rows      pub:list:currency:index     0 rows
pub:list:pair:securities     28 rows      pub:list:pair:index         0 rows
pub:map:currency:undl        95 rows      pub:info:pair:securities    0 rows
```

**A record would cost the venue two sectors.**
`src/exchange/ccxt_connector.py, in market_asset_class` reads
`PRECIOUS_METAL_CODES` and `FIAT_CURRENCY_CODES` only while its `published`
argument is None, so handing it any mapping switches that reading off.

```
XAUT in dollars   published None -> commodities      published {} -> crypto
EUR/USDT   published None -> forex            published {} -> crypto
```

That is the whole of bitfinex's commodities and forex, so an `AssetSectorRecord`
for this venue would be worse than none.

### The venue names its sectors in its own announcements instead

`https://api.bitfinex.com/v2/posts/hist` is bitfinex's own credential-free
announcement feed. 800 posts were read, covering 2019-04-10 to 2026-10-09, and
every non-crypto perpetual is named there by the venue.

| The venue's own words | Date | The code |
| --- | --- | --- |
| "Additional Product Silver (XAGF0:USTF0)" | 2020-10-26 | XAGF0 |
| "Additional Products (euro/tether (EUR/USDt), pound/tether (GBP/USDt) ...)" | 2020-09-01 | EURF0, GBPF0 |
| "Additional Product Tether Gold/bitcoin (XAUTF0:BTCF0)" | 2021-04-09 | XAUTF0 |
| "Additional Products, UK Oil (UKOILF0:USTF0), Palladium (XPDF0:USTF0), Platinum (XPTF0:USTF0)" | 2023-03-15 | UKOILF0, XPDF0, XPTF0 |
| "Additional Products, GERMANY 40 (GERMANY40IXF0:USTF0), SPAIN 35 (SPAIN35IXF0:USTF0), EUROPE 50 (EUROPE50IXF0:USTF0), FRANCE 40 (FRANCE40IXF0:USTF0), UK 100 (UK100IXF0:USTF0)" | 2023-03-29 | five index codes |
| "Additional Products, AUSTRALIA 200 (AUSTRALIA200IXF0:USTF0), HONG KONG 50 (HONGKONG50IXF0:USTF0), JAPAN 225 (JAPAN225IXF0:USTF0)" | 2023-04-05 | three index codes |
| "Additional Products Bitcoin Implied Volatility Index (BVIVF0:USTF0) and Ethereum Implied Volatility Index (EVIVF0:USTF0)" | 2024-04-03 | BVIVF0, EVIVF0 |

Its own Derivatives page carries the family list in the served markup: "Trade
from a range of crypto, commodities, FX, equities and volatility perpetual swaps
on Bitfinex Derivatives with up to 100x leverage and intra-day funding."

`src/trading/scrumming/sizing.py, at CITED_VENUE_BASE_SECTORS` holds those
names, fourteen rows, every one keyed by venue and base code.
`src/trading/scrumming/sizing.py, in venue_base_sector` answers them and
`market_asset_class` reads it ahead of the recording. An index perpetual records
under its index because the sector belongs to the underlying and the contract
form rides on the listing, which is the reading
`src/exchange/ccxt_connector.py, at INDEX_FUTURES_ASSET_TYPES` already takes off
Coinbase's own product label.

### The ticker collision, and the venue's own refutation of it

Five of the nine markets the generic reading called forex are not currency
markets at all. `MNT` is the ISO 4217 code for the Mongolian tugrik and sits in
`src/exchange/ccxt_connector.py, at FIAT_CURRENCY_CODES` for that reason. On
bitfinex it is Mantle.

| Market | Base | The venue's own label | Recorded now |
| --- | --- | --- | --- |
| MNT against the dollar and against USDT | MNT | "Mantle", on a smart-contract network | crypto |
| a dollar stablecoin against the dollar and against USDT | that stablecoin | the venue's own name for it, on the same network | crypto |
| USDT against the dollar | USDT | "Tether USDt" | crypto |
| EUR/USDT, EUR/USDT:USDT | EUR | "Euro" | forex |
| GBP/USDT, GBP/USDT:USDT | GBP | "Pound Sterling" | forex |

Two euro stablecoins, `EURQ` ("Quantoz EURQ") and `EURR` ("StablR Euro"), and
one peso token, `MXNT` ("Tether MXNt"), stay under crypto. Whether a national
currency's token against a dollar stablecoin is a forex market is the open
decision on issue #1192, and nothing here settles it.

**The issue #1192 clause above is overtaken.** It is not edited and not removed.
It read:

> Whether a national currency's token against a dollar stablecoin is a forex
> market is the open decision on issue #1192, and nothing here settles it.

Issue #1192 closed on 2026-10-16. The question is answered per symbol by a
recording rather than by a rule, so each market's sector is a stored value the
platform reads.

```
src/gui/main_tabs/asset_class_surface.py, in symbol_class
    reads     recorded_symbol_classes(venue_id) for the symbol
    fallback  CLASS_CRYPTO when the recording holds no class for it

src/gui/main_tabs/class_filter_surface.py, in market_class
    one sector served   answers it
    several served      narrows by symbol_class
```

Which sector a given token pair is recorded under stays the operator's choice,
so nothing here proposes one.

### The order shape, one endpoint for every sector

Read with the transport replaced, so nothing left the machine and no credential
was used.

```
crypto/dollar spot     buy  market   {"symbol":"t<BASE><QUOTE>","amount":"0.001","type":"EXCHANGE MARKET"}
crypto/dollar spot     sell market   {"symbol":"t<BASE><QUOTE>","amount":"-0.001","type":"EXCHANGE MARKET"}
crypto/dollar spot     buy  limit    {"symbol":"t<BASE><QUOTE>","amount":"0.001","price":"50000","type":"EXCHANGE LIMIT"}
XAUT in dollars        buy  market   {"symbol":"tXAUT:<QUOTE>","amount":"0.01","type":"EXCHANGE MARKET"}
EUR/USDT               buy  market   {"symbol":"tEURUST","amount":"10","type":"EXCHANGE MARKET"}
crypto/USDT perpetual  buy  market   {"symbol":"t<BASE>F0:USTF0","amount":"1","type":"MARKET"}
```

One path, `POST /v2/auth/w/order/submit`, for spot and for derivatives. `amount`
is a unit count in the base currency on both sides and its sign carries the
side, so there is no `side` field. A spot order takes the `EXCHANGE ` prefix and
a derivative order takes the bare type.
`src/exchange/ccxt_connector.py, in declared_order_types` reads "market and
limit" off the venue's own capability map.

**Bitfinex is not a cash-market-buy venue.**
`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` keeps its four. The
venue's own
[Submit Order page](https://docs.bitfinex.com/reference/rest-auth-submit-order)
gives `amount` one description, "Amount of order (positive for buy, negative for
sell)", and publishes no quote-currency size field. Its capability map leaves
`createMarketBuyOrderWithCost` unset while `createMarketOrder` reads True.

### `code_leg` is not needed, and the same reading holds

The separator exists because OKX publishes no base code on a contract type.
Bitfinex publishes the mapping itself, under `pub:map:currency:undl`, which its
own reference calls "Maps derivatives symbols to their underlying currency": 95
rows, `EURF0` to `EUR`, `GBPF0` to `GBP`, `XAUTF0` to `XAUT`. It is missing for
exactly the product types the venue names no underlying currency for: 23 of the
94 derivative bases carry no row, among them all eight equity-index codes, both
volatility-index codes, `UKOILF0`, `XAGF0`, `XPDF0` and `XPTF0`. ccxt strips the
`F0` suffix itself, so the connector reads the base without a separator and
`src/exchange/ccxt_connector.py, at AssetSectorRecord` needs none here.

### Stocks is a no, and the count that shows it

Not one of the 288 markets names a single company's share. Bitfinex publishes
one product-type list, `pub:list:pair:securities`, holding 28 pairs over 14
asset codes: ALKN, ALT11M2507, ALT2612, BMN, BMN2, CALCPB, CH100, CMSTR, CMTPL,
STRCST, TITAN1, TITAN2, TITAN4 and USTBL. The venue's own article for each one
names what it is - a note, a securitisation fund, equity in a protected cell
company holding subordinated debt, a mining note, a treasury-bill wrapper - and
none is a listed share.

Four of those articles carry the same sentence:

> "Important: This token is only available on the Bitfinex Securities platform
> and not the Bitfinex exchange."

and the venue's own
[primary-listing article](https://support.bitfinex.com/hc/en-us/articles/26351974497305-Understanding-Primary-Listing-and-Secondary-Trading-on-Bitfinex-Securities)
places secondary trading on "the Bitfinex Securities markets", with a wallet
balance of $100,000 required of an individual member in each offering.

That platform refuses the operator separately. Its own
[restrictions article](https://support.bitfinex.com/hc/en-us/articles/4405999041945-Bitfinex-Securities-Restrictions-Prohibited-Persons-and-Prohibited-Jurisdictions)
opens the Prohibited Person List with "Any U.S. Person" and states such a person
"will not be able ... to trade securities at Bitfinex Securities."

### Bitfinex, the five sectors with markets and the one without

| Sector | Verdict | The cost |
| --- | --- | --- |
| crypto | yes | nothing. 189 markets |
| commodities | yes | nothing. 9 markets: Tether Gold on four pairs, and the silver, palladium, platinum and UK Oil perpetuals |
| forex | yes | nothing. 4 markets: euro and sterling, spot and perpetual, against USDt |
| indices | yes | nothing. 10 markets: eight equity-index perpetuals and two implied-volatility-index perpetuals |
| futures and perpetuals | yes | nothing. 76 markets, every one a crypto underlying |
| stocks | no | the 28 securities pairs trade on the Bitfinex Securities platform, "not the Bitfinex exchange", and that platform's Prohibited Person List opens with "Any U.S. Person" |

Every market in every sector holds a built variant.
`src/trading/scrumming/sizing.py, in sector_variant` names Crypto, Commodity,
Forex, Index and Futures Scrumming, and
`src/trading/scrumming/sizing.py, in variant_holds_market` held 288 of 288.

Bitfinex publishes no amount step: its precision mode is significant digits, so
`src/trading/scrumming/sizing.py, in recorded_unit_rule` answers None on all 288
rows and `src/trading/scrumming/sizing.py, at CITED_UNIT_RULES` holds no
bitfinex row, which leaves every market fractional. The minimum is published and
is recorded - 0.00004 of one crypto base, 0.002 XAUT, 2 EUR, 0.0004 UK 100 - so
`src/trading/scrumming/sizing.py, in tradeable_answer` has the figure it reads.

`src/exchange/timeframes.py, at _AVAILABILITY` needed no change. Its bitfinex
row is exactly the venue's own published set intersected with `ALL_TIMEFRAMES`:
ten of ccxt's thirteen, with `1M`, `2w` and `3h` outside the drawn list and
nothing recorded that the venue does not publish.

### The step-five subtraction

| Sector | Venues offered, before | After | Markets bitfinex can act on, before | After |
| --- | --- | --- | --- | --- |
| crypto | 22 | 22 | 0 | 189 |
| stocks | 21 | 21 | 0 | 0 |
| commodities | 18 | 18 | 0 | 9 |
| forex | 8 | 9 | 0 | 4 |
| indices | 15 | 15 | 0 | 10 |
| futures and perpetuals | 16 | 16 | 0 | 76 |

Every before-count of markets is zero because the connect threw.
`src/gui/main_tabs/asset_class_surface.py, in known_venues` holds 26 ids and
`src/gui/main_tabs/init_wizard_surface.py, in exchange_ids` holds the same 26,
so the Exchanges tab and the first-run wizard offer the same set. The Add form's
set and the screen's set are identical in all six sectors, because both narrow
that one list. `src/core/log_paths.py, in gate_log_path` composes
`trade/gate/bitfinex/<sector>/gate.log` for each of the five sectors with
markets.

Three readings that did not move, driven in the same run: Gate.io 5640 base
codes with 607 naming a family, Bitget 3789 with 3151, OKX 687 with 311 and OKX
US 413 with 111, every sector count identical to the figures those units
recorded. `CITED_VENUE_BASE_SECTORS` holds 14 rows and all 14 name bitfinex, so
no other venue can read it.

The full readings are in
[../audits/2026-10-10_bitfinex_wired_sectors/REPORT.md](../audits/2026-10-10_bitfinex_wired_sectors/REPORT.md).

Two limits, stated plainly. No reading used a credential, so nothing here proves
the venue accepts a live order from this program. And the venue refuses a United
States person an account on every one of its sectors, so every yes above is an
order path the program can form and not a trade this operator's account can
place.

## 2026-10-10 - Gemini records four sectors, and the venue serves every state

Gemini connected and recorded nothing. Every one of its 345 markets was skipped
by one comparison. The comparison is fixed, the venue now records 347 markets
across four sectors, and its own User Agreement serves a resident of all fifty
states.

### The one comparison that hid four connections

`src/exchange/ccxt_connector.py, in get_markets` skipped a market whose own
record answered anything falsy under `active`. The default `True` in that read
fires only when the key is **absent**. ccxt sets the key for gemini and sets it
to `None`, and `not None` is True, so all 345 markets were skipped,
`src/exchange/market_rules_store.py, in record_venue` wrote no row, and the four
sectors `venue_classes` offers read zero markets each.

`src/exchange/ccxt_connector.py, in is_listed_market` is the one reader now.
It refuses a market only where the venue's own field reads `False`, so a venue
that published no answer keeps every market it lists.

```
ccxt market['active'], per venue, read 2026-10-10
coinbase   1156 markets   True 1148, False 8
kraken     1460 markets   True 1365, False 95
gateio     6679 markets   True 6677, False 2
bitget     4265 markets   True 4258, False 7
okx        4569 markets   True 4561, False 8
okxus      1152 markets   True 1152
bitfinex    288 markets   True 288
gemini      345 markets   None 345
```

These read the predicate: `in listed_records`, `in asset_info` and
`in fetch_product_page` in the connector,
`src/exchange/market_inspector_fetcher.py, in trading_products`, and
`src/gui/preflight_check.py, in check_symbol` with its view model in
`src/gui/main_tabs/preflight_check_surface.py, in PreflightModel._inspect_market`. The two pre-flight
readers also told a published `False` from a published nothing for the first
time: `active_reported` now reads the field's value rather than the key's
presence, so a gemini market reads "not reported" instead of "No".

```
the predicate, one record of each shape
  no key               True
  active True          True
  active None          True
  active False         False
  active 0             True
  active empty string  True
```

**The filter is venue-generic, so every recorded venue was driven before and
after.** Not one row moved anywhere but gemini.

```
            markets before   after    sector counts
coinbase              2148    2148    identical
kraken                1365    1365    identical, 95 delisted rows still skipped
gateio                6677    6677    identical
bitget                4258    4258    identical
okx                   4561    4561    identical
okxus                 1152    1152    identical
bitfinex               288     288    identical
gemini                   0     347    four sectors, from none
```

The Market Inspector moved with it.

```
                     bases before   trading before   bases after   trading after
gemini                        158                0            82             82
kraken                        677              633           677            633
coinbase                      411              407           411            407
```

Gemini's before-count of 158 bases held 77 codes the venue publishes on no row,
which the next section explains. All 158 read not trading, because
`src/exchange/market_inspector_fetcher.py, in _product_trades` read `bool(None)`.

### The cause sits one level deeper, and it cost two more readings

ccxt's gemini parser never asks gemini for its own symbol details.
`options['fetchMarketsFromAPI']['fetchDetailsForAllSymbols']` is False by
default, so the parser reads a market id string against a library-held quote
list. That branch never sets a status, which is where `active` comes from, and
the quote list omits `RLUSD`.

Gemini publishes `RLUSD` as the quote currency on 77 of the 348 rows its own
`GET /v1/symbols/details/all` serves. `2ZRLUSD` ends in the dollar's code, so the parser read
the base as `2ZRL`, a code gemini publishes on no row. The market id stayed
`2zrlusd`, so an order still routed, and two commodity rows were lost:
`PAXGRLUSD` read base `PAXGRL`, which no metal table answers. ccxt's own broken-
pair list also dropped `eurusd` and `eurusdc`, and gemini serves both as
`"status":"open"` today.

`src/exchange/ccxt_connector.py, at GEMINI_QUOTE_CURRENCIES` is ccxt's own list
with `RLUSD` ahead of the dollar's own code, so the longer quote matches first.
`src/exchange/ccxt_connector.py, at GEMINI_BROKEN_PAIRS` is ccxt's own list
without those two euro pairs; the entries kept are the ones a renamed currency
code would duplicate a symbol for, `MATIC` reading as `POL` and `EFIL` as `FIL`.
Both reach the venue through
`src/exchange/ccxt_connector.py, at EXCHANGE_OPTIONS`, which is keyed by venue
id, so no other venue can read them.

```
                markets  commodities  crypto  forex  futures_perps  duplicate ids
ccxt's own list      345            6     320      6             13            none
the venue's own      347            8     318      8             13            none
```

77 symbols moved onto the legs gemini publishes, 2 markets were gained, 0 were
lost, and no market id changed.

### The venue serves a resident of every state

OVERTAKEN, quoted whole:

> | gemini | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |

True today: four sectors, not crypto spot alone, and the absence of a refusal is
now a positive reading. Gemini's own
[User Agreement](https://www.gemini.com/legal/user-agreement) landing page
states "Your use of the Gemini platform is governed by the user agreement that
corresponds to your state of residence: Residents of ID, LA, NY, OH, TX are
subject to the terms of the Gemini Trust Company, LLC User Agreement. Residents
of AL, AK, AZ, AR, CA, CO, CT, DE, FL, GA, HI, IL, IN, IA, KS, KY, ME, MD, MA,
MI, MN, MS, MO, MT, NE, NV, NH, NJ, NM, NC, ND, OK, OR, PA, PR, RI, SC, SD, TN,
UT, VT, VA, WA, DC, WV, WI, WY are subject to the Gemini Moonbase, LLC User
Agreement." Five states in the first group and forty-five in the second: all
fifty, plus the District of Columbia and Puerto Rico. **No state is excluded.**

Both agreements were read whole, 185,392 and 206,930 characters, and neither
refuses a United States person. The only refusal names sanctioned countries:
"you may not buy Digital Assets on the Gemini Platform or use any of our
services that we provide if: (i) you are in, under the control of, or a national
or resident of any country or region subject to sanctions or embargoes issued by
OFAC, the U.S. Department of State, the United Nations, the UK's HM Treasury's
financial sanctions regime, or any other applicable government authority".

So gemini stays out of both
`src/exchange/ccxt_connector.py, at US_ACCOUNT_RESTRICTED_EXCHANGES` and
`src/exchange/ccxt_connector.py, at US_IP_BLOCKED_EXCHANGES`. It is the first
venue in this exchange-by-exchange run whose own terms welcome this operator.

The credential shape has one detail the table does not carry. The key must be an
account key: a master key is refused before any request leaves, with
"gemini sign() requires an account-key, master-keys are not-supported".

### The bot's shape fits this venue

OVERTAKEN, quoted whole:

> | gemini | **no** | yes | the venue declares no market order, and the bot names a market order at nine of the thirteen places it names an order type |

True today: the shape fits. `src/trading/bot_container.py, in guarded_place_order`
reads `src/trading/scrumming/sizing.py, in market_replaces_market_order` on every
order and replaces a market order with a limit order priced on the market's own
tick. Driven over all 347 recorded gemini markets at the venue's own last price
from `GET /v1/pricefeed`, every one answers the limit-only mechanic and the
replacement fires on every one.

```
the mechanic venue_variant answers, over 347 gemini markets
at the venue's own last price   the venue declares no market order   347
at $100 a unit                  the venue declares no market order   249
                                smallest order costs more than the excess   98
```

The second row is the control. A price the market does not have moves 98 markets
onto an earlier mechanic, which is why the reading is taken at the venue's own
price and not at a reference one.

### The venue publishes no market order, in its own words

The order-shape table's gemini row reads **no** for a market order and
`not declared` for both cash columns, and the venue's own page now gives the
reason. Gemini's
[Create New Order](https://docs.gemini.com/trading/rest-api/orders/create-new-order)
page states "What about market orders? The API doesn't directly support market
orders because they provide you with no price protection" and names the
substitute: "Instead, use the 'immediate-or-cancel' order execution option,
coupled with an aggressive limit price (i.e. very high for a buy order or very
low for a sell order), to achieve the same result."

The program already composes exactly that. `OrderType.IOC_LIMIT` is sent as a
limit order with `timeInForce` IOC, and ccxt turns that into the venue's own
option array. Read with the transport replaced, so no request left the machine:

```
crypto/dollar spot        buy  limit  {"symbol":"<base><quote>","amount":"0.001","price":"50000","side":"buy","type":"exchange limit"}
crypto/dollar spot        sell limit  {"symbol":"<base><quote>","amount":"0.001","price":"200000","side":"sell","type":"exchange limit"}
crypto/dollar spot        buy  IOC    {"symbol":"<base><quote>","amount":"0.001","price":"999999","side":"buy","type":"exchange limit","options":["immediate-or-cancel"]}
PAXG in dollars           buy  limit  {"symbol":"paxg<quote>","amount":"0.0001","price":"9000","side":"buy","type":"exchange limit"}
AUD in dollars            buy  limit  {"symbol":"aud<quote>","amount":"1","price":"1","side":"buy","type":"exchange limit"}
crypto/stablecoin perp    buy  limit  {"symbol":"<base><stablecoin>perp","amount":"0.0001","price":"200000","side":"buy","type":"exchange limit"}
crypto/dollar spot        buy  market REFUSED  gemini createOrder() allows limit orders only
```

`amount` carries a **unit count in the base currency** on both sides and in
every sector, the spot pair and the perpetual alike, and `type` is always
`exchange limit`. `src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY`
keeps its four members and gemini is not one: the page publishes no quote-
currency size field at all.

### The order-type table carries every sector the venue serves

OVERTAKEN, quoted whole:

> The limit-only variant is built. It sends a limit order where the bot sends a
> market order, and it changes one field. Gemini is its one venue. The order-type
> table cites two pairs, Gemini is the only one of the two declaring no market
> order, and a pair absent from that table declares nothing and is never read as
> declining a type.

True today: the table cites six pairs, four of them gemini. Gemini has one order
endpoint, `POST /v1/order/new`, and one capability map, so the declaration
belongs to the venue and not to one of its sectors. The crypto row alone left
`order_types_for` answering nothing for a gemini commodity, currency or
perpetual market whose record had not been read yet.

```
order_types_for with no record read
sector           gemini        coinbase
crypto           limit only    market and limit
commodities      limit only    None
forex            limit only    None
futures_perps    limit only    None
stocks           None          None
indices          None          None
```

### The venue publishes no asset category, so no record was added

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` keeps its four
rows. Gemini's one bulk product endpoint serves 348 rows and eleven keys, every
key on every row, and none of them is an asset category.

```
base_currency  contract_price_currency  contract_type  min_order_size
product_type   quote_currency           quote_increment  status
symbol         tick_size                wrap_enabled
```

Two of the eleven look like a category and neither is one. `product_type` takes
`spot` on 335 rows and `swap` on 13; `contract_type` takes `vanilla` on 335 and
`linear` on 13. Both name the product form that
`src/exchange/ccxt_connector.py, in is_contract_market` already reads off the
ccxt record. There is no `category`, no `instCategory` and no `symbolType`.

A record would also cost the venue both of its non-crypto sectors.
`src/exchange/ccxt_connector.py, in market_asset_class` reads
`PRECIOUS_METAL_CODES` and `FIAT_CURRENCY_CODES` only while the published sector
is None, so handing it any mapping switches that reading off — the same
arithmetic the bitfinex row records.

Control for the absence: `/v1/instruments`, `/v1/assets`, `/v1/currencies`,
`/v1/categories`, `/v1/products` and `/v1/symbols/categories` each answered HTTP
404, while `/v1/symbols/details/all` and `/v1/network/btc` each answered 200 with
rows. The probe could find a page that exists.

`src/exchange/ccxt_connector.py, at AssetSectorRecord` carries `code_leg`
because OKX publishes no base code on a contract type. Gemini publishes
`base_currency`, `quote_currency` and `contract_price_currency` as their own
fields on 348 of 348 rows, the 13 perpetuals included, so there is no code to
split and no record to read it.

### A ticker named a sector, and the venue's own price feed refused it

Eight pairs read forex off gemini's own base and quote codes. Four are not
currency markets. `GET /v1/pricefeed` is gemini's own credential-free feed:

| market | the venue's own price | what it is | sector recorded |
| --- | --- | --- | --- |
| AUDUSD | 0.70147668 | the Australian dollar | forex |
| EURUSD | 1.15087 | the euro | forex |
| USD1USD | 0.99935 | a dollar token at par | crypto |
| USDCUSD | 0.99983 | a dollar token at par | crypto |
| USDTUSD | 0.999 | a dollar token at par | crypto |
| PAXGUSD | 4201.22 | a troy ounce of gold | commodities |
| XAUTUSD | 4175.2197 | a troy ounce of gold | commodities |

`USD1`, a dollar stablecoin and `USDT` all redeem onto the dollar in
`src/exchange/ccxt_connector.py, at TOKEN_UNDERLYING_CODES`, and all three are
quoted against the dollar, so no pair holds two currencies.
`src/trading/scrumming/sizing.py, at CITED_VENUE_BASE_SECTORS` gains three
gemini rows, beside the three bitfinex rows that undo the same collision. `AUD`
and `EUR` need no row: the venue prices both at the cross rate, which is what
`FIAT_CURRENCY_CODES` already answers. Pax Gold and Tether Gold need none
either, because `TOKEN_UNDERLYING_CODES` redeems both onto `XAU`.

Control, run through the production reader: `market_asset_class` with the venue
named answers crypto for all three dollar tokens and forex with it unnamed,
while `venue_base_sector` answers nothing for `("gemini", "AUD")`, for gemini
with a crypto base, for `("bitfinex", "USD1")` and for `("", "USDT")`.

### The sectors gemini does not reach, and the venue's own reason

Gemini's own developer navigation names four product families — Spot crypto,
Perpetuals, Stocks and Prediction Markets — and no index family.

**Stocks is a no, and the venue says why.** 0 of its own 348 published rows
names a company share. Gemini sells stocks and publishes no order interface for
them. Its own [Stocks](https://docs.gemini.com/products/stocks) page states
"Stocks on Gemini — Trade stocks in the Gemini UI today. API trading and
developer documentation are coming soon." and "API availability: Stocks are
currently available in the Gemini UI. API trading and developer documentation
are coming soon." Its own legal index carries a "Gemini Galactic Markets User
Agreement" under a "Gemini Stocks" group, so the product is real and the door
this program walks through is not built.

**Indices is a no.** 0 of 348 rows names an index, and no index family is
published. Prediction Markets carries a taxonomy with Crypto, Sports,
Commodities and Weather, and a prediction contract pays $1.00 or $0.00 on an
event, so it is not a market in any sector `ASSET_CLASSES` draws.

`src/gui/main_tabs/asset_class_surface.py, at EXTRA_VENUE_CLASSES` offers gemini
under neither sector, and both counts are now grounded in the venue's own pages.

### What each sector records

| Sector | Markets | What they are | Variant |
| --- | --- | --- | --- |
| crypto | 322 | spot pairs against eleven quotes: the dollar, GUSD, RLUSD, a dollar stablecoin, USDT, EUR, GBP, SGD and three crypto bases | Crypto Scrumming, built |
| commodities | 8 | Pax Gold and Tether Gold, each on four quotes | Commodity Scrumming, built |
| forex | 4 | the Australian dollar and the euro, each against the dollar and against a dollar stablecoin | Forex Scrumming, built |
| futures and perpetuals | 13 | linear perpetuals on seven crypto bases | Futures Scrumming, built |

`src/trading/scrumming/sizing.py, in sector_variant` names a built variant for
every one of the 347 markets and `variant_built` refuses none.
`src/trading/scrumming/sizing.py, in recorded_unit_rule` reads 345 of them as
fractional and 2 as whole: one crypto base's two perpetuals, in GUSD and in a dollar stablecoin, whose published
amount step is 1.0. `src/exchange/timeframes.py` offers the venue seven
timeframes and that row is exact — the recorded set equals ccxt's published set,
nothing either way.

The read paths each sector needs are declared on the venue's own capability map:
`fetchBalance`, `fetchMyTrades`, `fetchOpenOrders`, `fetchOHLCV`, `fetchTickers`,
`fetchOrder` and `cancelOrder` all True. Two read False and both belong to one
sector: `fetchPositions` and `fetchClosedOrders`. A perpetual position is read
through the balance and the trade list, not through a position list.

### The step-five subtraction for gemini

| Sector | Venues offered, before | After | Markets gemini can act on, before | After |
| --- | --- | --- | --- | --- |
| crypto | 22 | 22 | 0 | 322 |
| stocks | 21 | 21 | 0 | 0 |
| commodities | 18 | 18 | 0 | 8 |
| forex | 9 | 9 | 0 | 4 |
| indices | 15 | 15 | 0 | 0 |
| futures and perpetuals | 16 | 16 | 0 | 13 |

Every before-count of markets is zero for the one comparison this section opens
on. No offered count moved, because
`src/gui/main_tabs/asset_class_surface.py, at EXTRA_VENUE_CLASSES` already held
gemini's four sectors. `src/gui/main_tabs/asset_class_surface.py, in known_venues`
holds 26 ids and `src/gui/main_tabs/init_wizard_surface.py, in exchange_ids`
holds the same 26, so the Exchanges tab and the first-run wizard offer the same
set, and the Add form's set equals the screen's set in all six sectors.

`src/core/log_paths.py, in gate_log_path` composes
`trade/gate/gemini/<sector>/gate.log` for each of the four sectors with markets.
Four real decisions were written through `LogManager.log_gate_decision` with the
home redirected: `gate_writer_keys` opened four distinct pairs, each file holds
one line, each row names its own sector in its own `asset_class` field, and
`gate_log_files` lists all four, so a reader follows the writer.

The full readings are in
[../audits/2026-10-10_gemini_wired_sectors/REPORT.md](../audits/2026-10-10_gemini_wired_sectors/REPORT.md).

Three limits, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program; the order bodies are
what the library composes, not what gemini acknowledged. Gemini's 85 markets
quoted in its own GUSD and 77 quoted in RLUSD read crypto, because whether a
national currency against a dollar stablecoin is a forex market is this issue's
second open decision and belongs to the operator. And ccxt's own gemini parser
still reads a library-held pair table rather than the venue's own symbol details,
so a published amount step or minimum that the library has not refreshed is a
reading this program cannot correct from here.

## KuCoin, read on 2026-10-11

KuCoin is the fifth venue to publish its own asset categories, and the first to
publish them on two hosts under two field names. One ccxt id loads both:
`src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` holds `kucoin`, and
`load_markets` returns 1659 markets — 968 spot, 690 perpetual and 1 dated. All
1659 publish `active` True, so `is_listed_market` skips none.

OVERTAKEN, quoted whole:

```
| kucoin | crypto, stocks, commodities, futures_perps |
```

True today: six sectors. `src/gui/main_tabs/asset_class_surface.py, at
EXTRA_VENUE_CLASSES` gains forex and indices for kucoin, so
`venue_classes` answers crypto, stocks, commodities, forex, indices and
futures_perps.

The indices half of the sentence above is overtaken, and it is kept as written.
`venue_classes` answers crypto, stocks, commodities, forex and futures_perps for
KuCoin, because no KuCoin market records under indices.

OVERTAKEN, quoted whole:

```
| kucoin | crypto spot | no refusal recorded, 2026-08-28 | key, secret and passphrase | `src/exchange/ccxt_connector.py, in PASSPHRASE_EXCHANGES` |
```

True today: the terms refuse a United States account, and the credential shape
is unchanged. `src/exchange/ccxt_connector.py, in US_ACCOUNT_RESTRICTED_EXCHANGES`
gains the id, which makes it six venues. KuCoin's own Terms of Use article 17(5)
requires that the user "is not a resident of or registered in, any of the
Restricted Locations", and defines those to "include the United States
(including its territories such as Puerto Rico, Guam, the Northern Mariana
Islands, American Samoa, etc)". Its article 102 adds "The Platform does not
offer its services outside the Turks and Caicos Islands."
`src/exchange/ccxt_connector.py, in US_IP_BLOCKED_EXCHANGES` does not gain it:
all eight kucoin public endpoints answered HTTP 200 from a United States
address, so the refusal sits on the account and not on the address.

### Where the sector comes from

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` now holds a
tuple of records per venue rather than one record, because kucoin needs two.

| host | path | rows | the code field | the sector field | its words |
| ---- | ---- | ---- | -------------- | ---------------- | --------- |
| `api.kucoin.com` | `/api/v2/symbols` | 968 | `baseCurrency` | `market` | USDS 867, one crypto base's own zone 50, ALTS 20, DeFi 16, Stocks 5, KCS 4, FIAT 4, Meme 2 |
| `api-futures.kucoin.com` | `/api/v1/contracts/active` | 691 | `baseCurrency` | `assetClass` | CRYPTO 527, STOCK 155, METAL 6, COMMODITY 3 |

The futures host names the exchange behind each equity contract as well:
`marketType` reads NASDAQ on all 155 and `subMarketType` reads US.STOCK on 134,
HK.STOCK on 15, KR.STOCK on 5 and JP.STOCK on 1.

Of the eight spot words, one names a family: `Stocks` holds the five xStock
pairs. `FIAT` names the quote and not the base — its four rows are two crypto
bases, a dollar stablecoin and USDT, each against the euro — so it maps onto
`NO_PUBLISHED_FAMILY`, because reading it as forex off the base code would make
every crypto pair in that word a currency
pair. `CRYPTO` and `Stocks` each resolve through
`src/trading/ata_spm.py, in asset_class_named` on their own, so every word of
both vocabularies is named in the record and none resolves by accident.

The spot record reads first and the futures record second.
`src/exchange/ccxt_connector.py, in _read_asset_sector_rows` leaves only a code
that already holds a non-empty sector untouched, so PAXG and XAUT take the METAL
row over the empty spot grouping. KuCoin publishes `baseCurrency` on every row
of both hosts, so neither record needs a `code_leg`, which is where OKX's record
differs.

`src/exchange/ccxt_connector.py, in _published_asset_sectors` answers 1047 asset
codes for kucoin and names a family on 169 of them: 160 stocks and 9
commodities.

### What the record moves

| Sector | Markets before | After |
| ------ | -------------- | ----- |
| crypto | 956 | 958 |
| stocks | 0 | 160 |
| commodities | 8 | 12 |
| forex | 14 | 2 |
| futures and perpetuals | 681 | 527 |
| indices | 0 | 0 |

Stocks is the gain: 155 equity perpetuals and the 5 spot xStock pairs.
Commodities gains copper, Brent crude, WTI crude and natural gas, which no code
set in this program recognises and the venue's own METAL and COMMODITY words
do. Futures and perpetuals falls because 154 of its contracts were a stock or a
commodity reading as a plain perpetual.

Forex falls from 14 to 2, and 12 of the 14 were wrong. The cost is named: once a
venue publishes any sector map, `src/exchange/ccxt_connector.py, in
market_asset_class` stops reading `PRECIOUS_METAL_CODES` and
`FIAT_CURRENCY_CODES`, which is the same arithmetic that kept bitfinex and
gemini from taking a record at all. Here the record wins 164 markets and loses
2, and the 2 are recovered by a citation at the grain of the market.

### A base code is the wrong grain for three of its markets

`src/trading/scrumming/sizing.py, at CITED_VENUE_MARKET_SECTORS` is new, keyed
by venue and unified symbol, and `in venue_market_sector` answers it.
`market_asset_class` reads it ahead of `venue_base_sector`. Three rows, all
kucoin, each the venue's own word.

| market | its sector | why no base code can carry it |
| ------ | ---------- | ----------------------------- |
| BNC/USDT | crypto | BNC is two assets. The spot token is the one kucoin's own `/api/v3/currencies` calls "Bifrost". The perpetual BNCUSDTM carries `assetClass` STOCK, `marketType` NASDAQ and `subMarketType` US.STOCK, and prices off `binance_index`, `binance_futures` and `finnhub`, an equity vendor |
| a dollar stablecoin against the euro | forex | that stablecoin also bases a pair against USDT, a dollar token against a dollar token, which holds no second currency |
| USDT/EUR | forex | USDT also bases a pair against that stablecoin, the same case |

KuCoin names the three legs by the stablecoin's own name, "Tether" and "Euro" on its own currency
list, and groups both euro pairs under its own spot word FIAT. They are the legs
of the bitfinex EUR/USDT row this program already reads as forex, swapped.

Of the 169 codes the record names, 8 are also a spot base. BNC is the one where
the two assets differ. The other 7 agree with the record: "Apple xStock",
"Circle xStock", "Robinhood xStock", "MicroStrategy xStock", "Tesla xStock",
"PAX Gold" and "Tether Gold".

### The ticker collision, settled from the venue's own pages

Eleven kucoin bases carry a code `FIAT_CURRENCY_CODES` holds for a national
currency, and nine of them are not a currency market.

| base | its only markets | kucoin's own words | read before | true |
| ---- | ---------------- | ------------------ | ----------- | ---- |
| AMD | AMD/USDT:USDT | `assetClass` STOCK, `marketType` NASDAQ, no currency row | forex | stocks |
| NOK | NOK/USDT:USDT | `assetClass` STOCK, `marketType` NASDAQ, `subMarketType` US.STOCK | forex | stocks |
| RON | RON/USDT:USDT | `assetClass` CRYPTO, priced off okex, binance, gateio and mexc | forex | futures_perps |
| SCR | SCR/USDT, SCR/USDT:USDT | `fullName` "Scroll" | forex | crypto |
| BOB | BOB/USDT | `fullName` "bob" | forex | crypto |
| MNT | MNT/USDT | `fullName` "Mantle Network" | forex | crypto |
| USD1 | USD1/USDT | `fullName` its issuer's name and the dollar's code | forex | crypto |
| USDS | USDS/USDT | `fullName` "USDS Stablecoin" | forex | crypto |
| a dollar stablecoin | against USDT, spot and perpetual | `fullName` the stablecoin's own name | forex | crypto |
| USDT | against that stablecoin | `fullName` "Tether" | forex | crypto |
| that stablecoin, USDT | each against the euro | the stablecoin's own name and "Tether" against "Euro" | forex | forex |

NOK is the sharpest. KuCoin's currency list calls NOK "Norwegian Krone", because
NOK is a deposit currency there. Its only market is the perpetual NOKUSDTM,
whose own record reads STOCK and NASDAQ. That contract is Nokia, not the krone.
AMD has no currency row at all and the same contract shape.

### The order shape

Two order paths, one per host, read with `ex.fetch` replaced so nothing left the
machine. No credential was used and no order was placed or previewed.

| sector | endpoint | the size field | what it counts |
| ------ | -------- | -------------- | -------------- |
| crypto, stocks (spot), commodities (spot), forex | `POST api.kucoin.com/api/v1/hf/orders` | `size` | a unit count in the base currency |
| futures and perpetuals, stocks (perp), commodities (perp) | `POST api-futures.kucoin.com/api/v1/orders` | `size` | a lot count, with the bot's `leverage` |

A contract order takes the futures route with the bot's margin mode and
leverage. The futures Add Order page's example body names both, and a cross
order first sets its cross leverage through Modify Cross Margin Leverage.

Code: `src/exchange/ccxt_connector.py, in kucoin_margin`

`size` carries the same unit on the buy and on the sell, in every sector.
`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` keeps its four
members and kucoin is not one, which is the reading the brief asked for: the
venue publishes a cash field beside the unit field on the same endpoint. Its own
Add Order page describes `size` as "Specify quantity for currency" and offers
both on a market order as "(Select one out of two: size or funds)", with the
funds field named as cash in the Hold section: "For market price buy/sell orders
that require specific funds, we will hold the required funds in from your
account." ccxt sends `funds` only when the caller passes a `cost` parameter, and
`src/exchange/ccxt_connector.py, in place_order` builds its `extra_params` from
the client order id, the time in force and the fields the venue's own record
names. None of them is `cost`, so no order this program places can carry it. A
market buy was read on the wire as `size` 0.001 against a sell's `size` 0.001.

A third route exists for a Unified Trading Account, and it states the unit in a
field of its own. `POST api.kucoin.com/api/ua/v1/unified/order/place` carries
`sizeUnit`, and the venue's own page says "`UTA | SPOT |` `size` required. Unit
controlled by `sizeUnit`. Market Order: `BASECCY` (default) or `QUOTECCY`.
Limit Order: `BASECCY` only". The composed body carries `BASECCY` on a spot
order and `UNIT` on a futures order. ccxt asks kucoin which account mode is in
force before every order, so the route follows the operator's own account, and
both routes send a count.

`src/exchange/ccxt_connector.py, in declared_order_types` reads "market and
limit" off kucoin's own capability map, where `createMarketOrder` is True, and
stamps it on all 1659 recorded markets.
`src/trading/scrumming/sizing.py, at CITED_VENUE_ORDER_TYPES` gains a row for
each of the five sectors kucoin records a market in, as the fallback for a
market whose record was never read. Indices gains no row, because no market
selects it. `in order_types_for` answered "market and limit" for all 1659.

KuCoin is the first venue in this program whose capability map holds no False.
All seventeen read True, `fetchPositions`, `fetchPosition`, `fetchClosedOrders`
and `setLeverage` among them, so every read path each sector needs is declared.

### The contract carries its own size

All 691 kucoin contracts publish an amount step of 1 and a minimum of 1, so
`src/trading/scrumming/sizing.py, in recorded_unit_rule` reads every one as
`WHOLE_UNITS`. Each also publishes a `multiplier`, which ccxt carries as
`contractSize` and `src/exchange/base.py, at MarketRules` records as
`contract_size`: 0.01 for the Apple perpetual, 0.001 for the bitcoin perpetual,
0.01 for the WTI perpetual. 686 of the 1659 recorded rules carry one, which is
the first venue reading to fill that field from a live venue.

The venue's own futures page names three size fields and explains the lot:
`qty` is "Specified in **base currency** and must be an integer multiple of the
multiplier", `valueQty` is "Specified in **quote currency**", and `size` is the
lot. ccxt sends `size`, so a kucoin contract order counts lots.

`in market_unit_rule`, driven over all 1659 markets: futures and perpetuals 527
whole; stocks 155 whole and 5 fractional, the 5 being the spot xStock pairs;
commodities 9 whole and 3 fractional; forex 2 fractional; crypto 760 fractional
and 198 whole.

### The variant

`src/trading/scrumming/sizing.py, in sector_variant` names a built variant for
every one of the 1659 markets, and `in variant_built` answers True for all 1659.
At a reference price of $100 and a scrum excess of $500: Futures Scrumming 527,
Stock Scrumming 160, Crypto Scrumming 513, Commodity Scrumming 12, Forex
Scrumming 2, and Whole Unit Scrumming 445, the last being the markets whose
smallest order costs more than the excess.

### Indices is offered and records nothing

0 of kucoin's 1659 markets reads as an index, and 0 of the twelve words its two
hosts publish names one. The venue lists thirteen index-fund and sector-fund
contracts — SPY, QQQ, IWM, TQQQ, SQQQ, SOXL, SOXS, UVXY, XLE, EWJ, EWY, EWZ and
KORU — and publishes `assetClass` STOCK on every one. This is the third venue to
do that: bitget publishes `symbolType` stock on RSPYUSDT and RQQQUSDT, and OKX
publishes `instCategory` 3 on SPY and QQQ. The sector offers the venue and the
recording answers nothing under it, exactly as those two read.

The heading and the last sentence above are overtaken, and both are kept as
written. Indices no longer offers KuCoin. A venue is now listed only under a
sector where it trades a market.

The control for that count: the same search over the same 691 futures rows found
the 6 METAL contracts and the 3 COMMODITY contracts it reports, and found 155
STOCK rows. Seven invented paths on the same host answered 404 while
`/api/v3/currencies` answered 200 with 2261 rows, so the search could find a
page that exists.

### The step-five subtraction for kucoin

| Sector | Venues offered, before | After | Markets kucoin can act on, before | After |
| --- | --- | --- | --- | --- |
| crypto | 22 | 22 | 956 | 958 |
| stocks | 21 | 21 | 0 | 160 |
| commodities | 18 | 18 | 8 | 12 |
| forex | 9 | 10 | 14, 12 of them wrong | 2 |
| indices | 15 | 16 | 0 | 0 |
| futures and perpetuals | 16 | 16 | 681 | 527 |

A KuCoin contract order in these counts goes out with the bot's margin mode and
leverage.

Two offered counts move, because forex and indices gained the id. The Add form's
set equals the screen's set in all six sectors, measured both ways with nothing
on either side, because `src/gui/main_tabs/settings_dialog_surface.py, in
exchange_status_rows` draws `venues_for_class` itself.
`src/gui/main_tabs/asset_class_surface.py, in known_venues` holds 26 ids and an
invented id is in none of them.

`src/core/log_paths.py, in gate_log_path` composes
`trade/gate/kucoin/<sector>/gate.log` for each of the six sectors. Six real
decisions were written through `LogManager.log_gate_decision` with the home
redirected: six distinct writer pairs opened, each file holds one line, each row
names its own sector in its own `asset_class` field, and `gate_log_files` lists
all six, so a reader follows the writer. A sector nothing was written for has no
file, which is the control.

`src/exchange/market_inspector_fetcher.py` needed no change. `trading_products`
already reads kucoin: 814 bases, 814 trading, none not trading. A connector with
no market table answers 0 bases, which is the control. `src/exchange/timeframes.py`
needed no change either — ccxt publishes fourteen granularities for kucoin and
`ALL_TIMEFRAMES` draws eleven, which is exactly the row — and only its comment
changed, because it stated a belief where a measurement belongs.

The full readings are in
[../audits/2026-10-11_kucoin_wired_sectors/REPORT.md](../audits/2026-10-11_kucoin_wired_sectors/REPORT.md).

### Five markets refuse, and the refusal is the built one

KuCoin lists 5 coin-margined contracts: the bitcoin, ether, solana and ripple
perpetuals settled in their own base, and one dated bitcoin future expiring
2026-12-25. `src/exchange/ccxt_connector.py, in quote_contract_size_shapes`
answers a cash amount on both sides of each, so
`src/trading/scrumming/sizing.py, in size_shape_refusal` names the cause on the
buy and on the sell: "the venue permits a cash amount alone on a buy of this
product, and every built variant sizes a unit count rather than a cash amount in
the quote currency". The 686 USDT-margined contracts return an empty refusal,
which is the control. KuCoin is the second venue whose own records select the
cash-amount variant this issue's row 6 leaves unbuilt, and the market is still
read and still charted.

The dated contract is the other half. `MarketRules.expires` reads True for it
alone, so `in venue_variant` answers the expiry mechanic and the close path this
issue's row 5 built applies to one kucoin market.

This issue's second open decision does not bite here. KuCoin lists no token for
a national currency other than the dollar: of the ten codes in
`src/exchange/ccxt_connector.py, at TOKEN_UNDERLYING_CODES`, only PAXG, XAUT,
USD1, a dollar stablecoin, USDS and USDT base a kucoin market, and no euro, sterling, Australian
dollar or Singapore dollar token is listed.

Two limits remain, stated plainly. No reading used a credential, so nothing here
proves the venue accepts a live order from this program; the order bodies are
what the library composes, not what kucoin acknowledged. And the venue will not
give a United States resident an account, in its own words, in every one of its
sectors; the program warns on connect and still starts a bot, and whether such
an id stays offered at all is the operator's call.

## Bitstamp reaches five sectors, and a United States account reaches three

OVERTAKEN, quoted whole:

```
| bitstamp | crypto, commodities, forex |
```

True today: `asset_class_surface.venue_classes` answers crypto, commodities,
forex, indices and futures_perps. The venue publishes its own sector word on
each of its twenty perpetual markets, and two of those words name sectors the
screen did not offer.

Bitstamp is the one venue that publishes an asset category and gains no
`VENUE_ASSET_SECTOR_RECORDS` row. Its own `/api/v2/markets/` carries an
`asset_class` on the 20 `PERPETUAL` rows and on none of the 251 `SPOT` rows:

```
asset_class   CRYPTO 13   COMMODITIES 4   ETF 2   FX 1   none 251
market_type   SPOT 251    PERPETUAL 20
```

Its own launch page names the same four families in words — "FX", with the
euro against the dollar, "Equity indices: QQQ, EWY", "Commodities: Gold, Silver, WTI, Brent" and a crypto
list carrying PAXG. So `ETF` names an index and not a company, and the two
markets record under indices.

A record on that endpoint names a sector for 7 of the venue's 123 base codes,
and a record switches off the metal and currency code-set reading for the whole
venue. Driven over all 271 markets, it gains six and costs four.

| the record gains | the record costs |
| ---------------- | ---------------- |
| BRENT, GOLD, SILVER, WTI reach commodities | the pound and the Singapore dollar, each against the dollar, fall from forex to crypto |
| QQQ and EWY reach indices | PAXG against the dollar and `PAXG/EUR` fall from commodities to crypto |

`src/trading/scrumming/sizing.py, at CITED_VENUE_BASE_SECTORS` and
`src/trading/scrumming/sizing.py, at CITED_VENUE_MARKET_SECTORS` take the six
gains at the grain the venue publishes them on and cost nothing.

### What the recording answers, before and after

```
                 before   after
crypto              235     240
forex                15      11
commodities           3       6
futures_perps        18      12
indices               0       2
```

Six of the fifteen markets read as forex before were not currency markets, and
two currency markets were missed. Bitstamp's own `/api/v2/currencies/` settles
each base: it serves 170 rows and names `type` `fiat` on four codes alone —
`EUR` "Euro", `GBP` "British Pound", `SGD` "Singapore dollar" and the dollar's
own code, "U.S. dollar" — and `crypto` on every other.

| market | was | is | the venue's own words |
| ------ | --- | -- | --------------------- |
| `MNT` against the dollar, `MNT/EUR` | forex | crypto | `MNT` is "Mantle", not the Mongolian tugrik |
| `EURC/EUR` | forex | crypto | a euro token against the euro, one currency |
| a dollar stablecoin and USDT, each against the dollar | forex | crypto | the stablecoin's own name and "Tether" against the dollar |
| that stablecoin against USDT | forex | crypto | two dollar tokens, no currency |
| `EURCV` against that stablecoin, `EURCV/USDT` | crypto | forex | "EUR CoinVertible" against a dollar token |
| the PAXG perpetual in dollars | commodities | crypto | the venue files this contract under `CRYPTO` |

The nine remaining currency markets are the euro against the dollar, its
perpetual, the pound and the Singapore dollar against the dollar, that
stablecoin and `USDT` against the euro, `EURC` against that stablecoin, `XSGD`
against the dollar and `XSGD/USDT`.

The last row of the table above is overtaken, and the row is kept as written.
That perpetual now records under futures_perps.
`src/exchange/ccxt_connector.py, in market_asset_class` passes every contract
market through `src/trading/ata_spm.py, in contract_class`, which files a
contract whose sector reads crypto under futures_perps. A standard Scrumming bot
trades crypto, so no contract reaches one.

### A United States account reaches the spot markets and none of the perpetuals

Spot, in the venue's own words:

> Virtual currency services to US residents are provided by Bitstamp USA, Inc.,
> which is licensed to engage in virtual currency business activity by the New
> York State Department of Financial Services.

Its own market list confirms it per entity. `/api/v2/markets/?entity=US_INC`
answers 251 markets, every one spot. The filter is two-sided: the venue's
`BitstampEntityEnum` accepts `US_INC`, `UK_LTD`, `EUROPE_SA` and `UK`, and
refuses twenty other names with "cannot be deserialized to
BitstampEntityEnum". `EUROPE_SA` answers 217 and withholds 34 that `US_INC`
serves, PAXG against the dollar and `PAXG/EUR` among them.

Derivatives, in the venue's own words:

> Derivatives trading is not available to customers in the US, Canada, Japan
> and some other countries.

> Investment services with regards to trading in derivatives are provided by
> Bitstamp Financial Services Ltd., Dalmatinova ulica 2, 1000 Ljubljana,
> Slovenia (BFS). BFS is authorized and supervised by the Slovenian Securities
> Market Agency (ATVP) as a MiFiD investment firm.

So bitstamp sits in neither `US_IP_BLOCKED_EXCHANGES` nor
`US_ACCOUNT_RESTRICTED_EXCHANGES`, the same shape gemini holds, because the
refusal falls on a product and not on the account. The twenty perpetual markets
are offered, read and charted, and a United States account cannot trade them.

No page read names a state excluded from trading. Bitstamp's own Earn pages name
seven for a product this program does not use — "Not available to residents of
Alabama, Hawaii, Idaho, Louisiana, New Jersey, New York and Nevada" — and its
own New York post reads "Quick buy & sell option has landed in New York!". A
state excluded from spot trading is not established, which is not the same as
absent.

### The market buy sizes in units, and the cash route is the one the library does not send

Bitstamp publishes two buy routes, each with its own unit:

| route | the venue's own words |
| ----- | --------------------- |
| Market Buy Order | "Amount in base currency", its example a crypto-dollar pair whose amount is quoted in the crypto base |
| Instant Buy Order | "Amount in counter currency", its example the same pair with the amount quoted in dollars |

`ccxt.bitstamp.create_order` sends `privatePostBuyMarketPair` for a market order
and reaches `privatePostBuyInstantPair` only where the caller names the
`instant` type, which `CCXTConnector.place_order` never composes. So
`src/trading/scrumming/sizing.py, in market_buy_names_cash` answers False for
bitstamp, and `coinbase` answering True on the same call is the control.
Bitstamp is the first venue to publish the cash amount on a route of its own
rather than a field of its own.

### Every sector sizes an order, and none is short a point

Driven over all 278 markets the venue's public list answered on 2026-12-24,
with no credential and no order placed:

```
market_unit_rule        answers for 278 of 278
variant_holds_market    True for 278 of 278
order_types_for         "market and limit" for 210, "limit only" for 68
venue_variant           "no order-formatting difference" for 210,
                        "the venue declares no market order" for 68
```

Each market's own instant_and_market_orders decides first, and 68 markets read
Disabled. Their market order goes as an immediate-or-cancel limit order, which
carries the venue's own ioc_order flag. Where a market reads Enabled, the
venue's own capability map answers "market and limit", and a row in each of the
five sectors bitstamp records a market in answers before any market is
recorded.

Code: `src/exchange/ccxt_connector.py, in market_order_types`; `src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS`; `src/trading/scrumming/sizing.py, in CITED_VENUE_ORDER_TYPES`

Stocks holds no row and the venue records no market under it: 0 of 271 markets name a single company, and no row publishes a
stock word. That is the one proven no on this venue.

`src/exchange/timeframes.py` needed no change — ccxt publishes twelve
granularities for bitstamp and `ALL_TIMEFRAMES` draws eleven, which is exactly
the row — and only its comment changed, because the row carried no reading.

`src/exchange/market_inspector_fetcher.py` gained eight codes. Bitstamp's own
currency list names each one as a currency or as the token of one, and each
bases a market the scan would otherwise pick as a crypto to scrum: `SGD`
"Singapore dollar", `XSGD` "StraitsX Singapore Dollar", `EURCV` "EUR
CoinVertible", `RLUSD` Ripple's dollar token, `USDG` "Global Dollar", `VEUR` "VNX Euro",
`VCHF` "VNX Swiss Franc" and `UST` "TerraUSD". Measured over the dollar-quoted
spot markets of ten venues, 8 markets leave bitstamp's universe, 6 kraken's, 3
gemini's, 2 each on gateio, bitget, okx and okxus, 1 each on coinbase and
kucoin, and none bitfinex's. `GYEN` and `ZUSD` stay out, because bitstamp names
each only by its own ticker.

### The arithmetic, per sector

The Add form draws its venues from `venues_for_class` through
`src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_rows`, so
offered minus connectable is zero on every sector by construction.

```
sector          offered  venue lists  actionable  offered - actionable
crypto              yes          240         240                    0
commodities         yes            6           6                    0
forex               yes           11          11                    0
indices             yes            2           2                    0
futures_perps       yes          12           12                    0
stocks               no            0           0                    0
```

The nine venues this unit's shared paths also serve — coinbase, kraken, gateio,
bitget, okx, okxus, bitfinex, gemini and kucoin — were driven before and after.
Not one sector count moved on any of them. A tampered copy of the same reading
is the control, and the comparison reports it as a difference.

The full readings are in
[../audits/2026-10-11_bitstamp_wired_sectors/REPORT.md](../audits/2026-10-11_bitstamp_wired_sectors/REPORT.md).

### What the reading cannot show

No reading used a credential, so nothing here proves the venue accepts a live
order from this program; the order bodies are what the library composes, not
what bitstamp acknowledged. `www.bitstamp.net` serves every non-API path behind
an Imperva shell that answers a 205-byte body, and it answers 200 for a path
that cannot exist, so no status code from that host was read as a reading. Every
quotation above comes from `www.bitstamp.net/api/v2/...` or from
`blog.bitstamp.net`, each of which serves a real body.

## Crypto.com names a sector on every market, and a United States account reaches the spot ones

OVERTAKEN, quoted whole:

```
| cryptocom | crypto, stocks, futures_perps |
```

True today: `asset_class_surface.venue_classes` answers all six — crypto,
stocks, commodities, forex, indices and futures_perps. The venue publishes its
own sector word on 983 of the 988 markets it lists, and three of those sectors
were offered under nothing.

OVERTAKEN, quoted whole:

```
| cryptocom | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
```

True today: the venue lists crypto spot, equity perpetuals, index perpetuals,
commodity perpetuals, a currency pair and dated bitcoin and ether futures. A
key and a secret are still the whole credential form, because cryptocom is
outside `PASSPHRASE_EXCHANGES`. The refusal is recorded now, and it falls on the
product: crypto.com's own Spot Trading Geo-Restrictions list names 38 locations
and not the United States, while its own Derivatives Trading Geo-Restrictions
list and its own Margin Trading Geo-Restrictions list each name "United States
US / USA".

### The venue publishes the sector, and publishes the vocabulary too

`/public/get-instruments` on `api.crypto.com/exchange/v1` serves 988 rows and 18
fields. One field is the sector, and the venue's own reference page lists every
word it can hold:

> product_type — Product type of the instrument. Possible values: COMMODITIES,
> EQUITY_IND, CURRENCIES, DIGITAL_CURRENCIES, EVENTS, EQUITY, PRE_IPO. Only
> returned if applicable.

Six of the seven words sit on a live market:

```
DIGITAL_CURRENCIES  812     EQUITY  131     EQUITY_IND  28
COMMODITIES           8     PRE_IPO   3     CURRENCIES   1
EVENTS                0     no field  5
```

`EVENTS` names the venue's prediction markets, which the asset taxonomy does not
draw, so it maps onto no family. The five rows carrying no field are the "only
if applicable" clause: four dated futures and one spot pair.

The venue's own help page names the same families in words:

> New market tags, Stocks, Commodities, Equity Index ETFs and Pre-IPO are added
> under the perpetual market

So `EQUITY_IND` names an index and not a company, and `PRE_IPO` names a company:

> Pre-IPO Perpetuals on Crypto.com Exchange let you take a position on a private
> company's value before it goes public.

### The record gains 169 markets and costs nothing

`src/exchange/ccxt_connector.py, at VENUE_ASSET_SECTOR_RECORDS` gains a cryptocom
row on its own instrument list, keyed on `base_ccy` with `product_type` as the
sector. It names a sector for 171 of the venue's 587 base codes. Driven over all
988 markets, 178 move.

| the record gains | the record corrects |
| ---------------- | ------------------- |
| 129 equity perpetuals reach stocks | the AMD perpetual in dollars leaves forex for stocks — AMD is Advanced Micro Devices, not the Armenian dram |
| 3 pre-IPO perpetuals reach stocks | the NOK perpetual in dollars leaves forex for stocks — NOK is Nokia, not the Norwegian krone |
| 28 index perpetuals reach indices | `USD1`, `USDS` and `USDT`, each against the dollar, leave forex for crypto, each a dollar token against the dollar |
| 4 commodity perpetuals reach commodities | |

A record switches off the metal and currency code-set reading for the whole
venue, which costs nine markets. Three rows in
`src/trading/scrumming/sizing.py, at CITED_VENUE_BASE_SECTORS` take all nine
back: PAXG and XAUT each base four markets that redeem for gold, and EURC bases
one that holds a euro token against the dollar.

`src/trading/scrumming/sizing.py, at CITED_VENUE_MARKET_SECTORS` gains no row.
Of the venue's 587 base codes, three crypto codes carry two `product_type`
words, and both words resolve to the same empty family, so no base code on
this venue names two sectors.

### What the recording answers

```
                before   after
crypto             558     561
stocks               0     134
futures_perps      411     247
indices              0      28
commodities         12      16
forex                7       2
                   ---     ---
                   988     988
```

### A United States account reaches 569 of the 988 markets

Every stocks market, every indices market, every futures_perps market and eight
of the fourteen commodities markets are contracts. The venue's own derivatives
list refuses a United States person, so a United States account reaches the 569
spot markets alone: 561 crypto, 6 commodities and 2 forex. Those markets are
still offered, read, charted and sized in all six sectors, and a United States
account cannot trade the 419 contracts.

Spot, in the venue's own words:

> Please note that users from the following regions are restricted from
> participating in Spot Trading: Afghanistan ... Venezuela, Yemen, Zimbabwe

The United States is not a row on that list. Its own U.S. Exchange terms name
the entity and the one state it leaves out:

> The Crypto.com Exchange Services (described below) are provided to you by
> Foris DAX, Inc., a Delaware corporation and registered money services
> business.

> "Available Jurisdiction" means all eligible U.S. jurisdictions where the
> Exchange is available for your use, except New York.

Derivatives, in the venue's own words:

> The following locations are restricted from trading derivatives: ... United
> Kingdom GB / GBR, United States US / USA, US Virgin Islands VI / VIR ...

So cryptocom sits in neither `US_IP_BLOCKED_EXCHANGES` nor
`US_ACCOUNT_RESTRICTED_EXCHANGES`, the same shape bitstamp and gemini hold,
because the refusal falls on a product and not on the account. Unlike bitstamp,
New York is a state the venue's own terms name as excluded.

### The market buy sizes in units, and the cash field is the one the library does not send

Crypto.com publishes both units on one order endpoint:

| field | the venue's own words |
| ----- | --------------------- |
| `quantity` | "Order quantity. For MARKET BUY can use notional instead." |
| `notional` | "Amount to spend; for MARKET BUY only (alternative to quantity)" |

The trading library writes `quantity` on every order it composes and holds no
branch that sets `notional`. Composed with no credential and nothing sent, a
market buy reads `quantity` 0.001 and a market sell reads `quantity` 0.001, so
cryptocom gains no membership in
`src/trading/scrumming/sizing.py, at CITED_CASH_MARKET_BUY` and its size stays a
unit count.

### The order types, and the order shape

`src/trading/scrumming/sizing.py, at order_types_for` answered nothing for all
six sectors on this venue. It now answers "market and limit" in all six, which
is what the library's own capability map declares and what the venue's own order
page states in one line: "Order type: LIMIT or MARKET". One endpoint,
`POST /private/create-order`, serves a spot pair, a perpetual and a dated future
alike.

```
crypto/dollar spot  market buy   {'instrument_name': '<BASE>_<QUOTE>', 'side': 'BUY',
                           'quantity': '0.001', 'broker_id': 'CCXT',
                           'spot_margin': 'SPOT', 'type': 'MARKET'}
AAPL perpetual      market buy   {'instrument_name': 'AAPLUSD-PERP', 'side': 'BUY',
                           'quantity': '1', 'broker_id': 'CCXT',
                           'type': 'MARKET'}
```

A contract carries no `spot_margin` field, and that is the whole difference
between the two shapes.

### The ten dated contracts

Crypto.com lists ten dated futures beside its 409 perpetuals: five bitcoin and
five ether, expiring 2026-10-30, 2026-11-27, 2026-12-25, 2027-03-26 and
2027-06-25. `src/trading/scrumming/sizing.py, at venue_variant` reads "the venue
expires this market on a date" on exactly those ten and "no order-formatting
difference" on the other 978, and
`src/trading/scrumming/sizing.py, at variant_holds_market` reads true for 988 of
988.

### Timeframes and the Market Inspector universe

`src/exchange/timeframes.py, at available_timeframes` needed no change.
Cryptocom publishes twelve granularities and the platform's own list draws ten of
them, which is exactly the row it already carried. The two it leaves are `2w`
and `1M`, and `2h` is the one the platform holds that cryptocom does not publish.

`src/exchange/market_inspector_fetcher.py, at STABLECOIN_DENYLIST` gains nothing.
Crypto.com publishes no public currency list with a name or a type field: its
eleven public endpoints carry prices, books, trades, valuations, settlement
prices, insurance and risk parameters, and the risk list names 638 base codes
with haircuts and no names. The denylist already removes 7 of the venue's 537
dollar-quoted spot markets, and the two codes left that name a dollar, `USD1`
and `USDU`, carry no venue word that grounds either, so neither is added.

### What the cryptocom reading cannot show

No credential was used, so nothing above proves cryptocom accepts a live order
from this program; the order bodies are what the library composes, not what
cryptocom acknowledged. `crypto.com/exchange/...` serves a 5,373-byte application
shell for any path, including one that cannot exist, so no reading came from that
host. Every quotation above comes from `api.crypto.com/exchange/v1`, from
`exchange-developer.crypto.com`, from `static2.crypto.com`, from
`help.crypto.com` or from crypto.com's own product-news posts, and each of those
hosts answers 403 or 404 for a path that cannot exist.

## MEXC names its own trade zones, and all six sectors hold a market

OVERTAKEN, quoted whole:

```
| mexc | crypto, stocks, futures_perps |
```

True today: `asset_class_surface.venue_classes` answers all six — crypto,
stocks, commodities, forex, indices and futures_perps. The venue groups every
market it lists into its own named trade zones, and those zones name commodities,
forex and indices as well as the three the screen already offered.

OVERTAKEN, quoted whole:

```
| mexc | crypto spot | no refusal recorded, 2026-08-28 | key and secret | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES` |
```

True today: the venue lists crypto spot, tokenised equities and equity funds on
spot, gold and silver tokens on spot, three national currencies on spot, and
equity, index, commodity and currency perpetuals on its contract host. A key and
a secret are still the whole credential form, because mexc is outside
`PASSPHRASE_EXCHANGES`. The refusal line is unchanged and still reads "no refusal
recorded", and the reason is now measured rather than assumed: mexc's own Help
Center serves a JavaScript shell on both of its hosts and carries no refusal
clause either way, while every one of its public endpoints answered a United
States address.

### The venue publishes the sector on both of its hosts

Two credential-free lists carry it. Neither needs a key.

| host and path | rows | the sector field | rows carrying it |
| ------------- | ---- | ---------------- | ---------------- |
| `api.mexc.com/api/v3/exchangeInfo` | 1890 | `conceptPlates` | 1890 |
| `api.mexc.com/api/v1/contract/detail` | 1197 | `conceptPlate` | 1028 |

The spot list names its rows under `symbols` and not under `data`, which every
earlier venue used, so `AssetSectorRecord` gained a `rows_key` naming the key one
venue carries its rows under. The contract list names its rows under `data` as
before. mexc's own contract reference documents `conceptPlate` on the instrument
record and prints two of its words in the response example,
`mc-trade-zone-grey` and `mc-trade-zone-pow`; it publishes no list of the whole
vocabulary, so every word below was read off a live row.

The spot zones, as the venue spells them:

```
Tokenized Stocks      165 markets      Precious Metals     10
Robinhood Ecosystem    62              Defense & Energy    10
Stock Meme Tokens      51              Prediction Market    7
                                       Pre-IPO              2
                                       Metals               1
                                       Crude Oil            1
```

Thirty-three further words name a crypto theme — `Innovation` on 1384 markets,
`Main` on 273, `MEME` on 215, `AI` on 129 and so on.

The contract zones:

```
mc-trade-zone-Stock           469      mc-trade-zone-metals          13
mc-trade-zone-stockindex       66      mc-trade-zone-Forex            8
mc-trade-zone-ETF              61      mc-trade-zone-preipo           6
mc-trade-zone-Commodities      19      mc-trade-zone-OIL              4
mc-trade-zone-metalsfutures    17      mc-trade-zone-japanstock      10
```

Forty-five further words name a crypto theme, and `mc-trade-zone-tradfi` on 500
markets names no one family: its rows span stocks, commodities, forex and
indices, so it is recorded as naming nothing.

### A word is not a sector just because it sounds like one

Four of the venue's own words read as a sector and are not. Each one is recorded
as naming nothing, and the venue's own market names settle each one.

| the word | its markets | what they are |
| -------- | ----------- | ------------- |
| `Stock Meme Tokens` | 51 | "Boner Coin", "Send Nudes", "Stonks" — meme tokens |
| `mc-trade-zone-stockmeme` | 4 | the same four codes on the contract host |
| `mc-trade-zone-robinhood` | 5 | "PONS", "MEMEROBINHOOD", "DELTA" — meme tokens |
| `mc-trade-zone-Chinese` | 4 | Chinese-language meme tokens |

Two more name a real family and are recorded under it. `mc-trade-zone-japanstock`
holds Toyota, Sony, SoftBank, Murata, Advantest and five more, so it records
under stocks. `mc-trade-zone-preipo` holds OpenAI, Anthropic, Polymarket, Oura,
Moonshot and YMTC — private companies — so it records under stocks as well,
which is the reading crypto.com's own `PRE_IPO` word took.

### The venue writes the general zone before the specific one

`mc-trade-zone-Stock` sits ahead of `mc-trade-zone-stockindex` and
`mc-trade-zone-ETF` in the same row's own list, on every one of the 66 rows that
carries either. `_read_asset_sector_rows` takes the first word that names a
family, so one record would call all 66 index funds equities and never reach the
venue's own index word.

mexc therefore holds three records instead of one, and the records read in order:

```
1  the spot list        names the spot zones
2  the contract list    names the specific families; the stock zone names nothing
3  the contract list    names the stock zone alone
```

A code the second record already named keeps its sector, so SPY, QQQ, the S&P 500
and the Nasdaq-100 perpetuals record under indices while the other 392 stock-zone
codes record under stocks. This is the one place a venue in this issue publishes
both a general and a specific word on one market, and it is why
`VENUE_ASSET_SECTOR_RECORDS` holds a tuple per venue.

### What the record gains, and what it costs

Driven over all 3087 markets `ccxt.mexc.load_markets` serves, with no credential
and no order placed:

```
                 before   after
crypto             1869    1705
stocks                0     562
futures_perps      1175     697
indices               0      71
commodities           9      36
forex                34      16
```

679 markets move. 661 reach a sector no reading gave them before. The 18 that
leave forex are 18 corrections, not 18 losses, and the venue's own name field and
its own price feed settle every one:

| base code | the venue's own name | mexc price against USDT | the currency's rate |
| --------- | -------------------- | ----------------------- | ------------------- |
| `MNT` | "Mantle" | 0.5613 | a tugrik near 0.00028 |
| `SCR` | "Scroll" | 0.02577 | a rupee near 0.068 |
| `TOP` | "TOP Network" | 0.0000695 | a pa'anga near 0.42 |
| `RON` | "RONIN" | — | a leu near 0.23 |
| `BOB` | in the venue's zone named for one crypto base's ecosystem | 0.004636 | a boliviano near 0.145 |
| `COP` | in the venue's `DeFi` zone | 0.0003055 | — |
| the dollar's code, `USD1`, a dollar stablecoin, `USDS` | dollar tokens quoted in dollar tokens | 1.001 and near | — |
| `ALL` | priced off `BINANCE_FUTURE` alone | — | — |

Three codes the same reading drops are the real cost, and three
`CITED_VENUE_BASE_SECTORS` rows take them back:

| base code | the venue's own evidence |
| --------- | ----------------------- |
| `PLN` | `fullName` reads "Polish Zloty" and `PLNUSDT` reads 0.2546 |
| `ARS` | `ARSUSDT` reads 0.0006163, the Argentine peso, in the `Stablecoins` zone |
| `MXN` | `MXNUSDT` reads 0.0564, the Mexican peso, in the same zone |

Two `CITED_VENUE_MARKET_SECTORS` rows take two more, at the grain the venue
publishes them on. A dollar stablecoin bases four spot markets and one
perpetual, and only its euro pair at 0.893 and its real pair at 5.025 hold a
national currency, so the base code cannot carry them — the reading KuCoin's own
row for that stablecoin against the euro already took.

A third market row is the one base code mexc's two hosts give to two different
assets. Spot `EWT` is "Energy Web", a crypto token; contract `EWT_USDT` is the
iShares MSCI Taiwan fund and carries `mc-trade-zone-stockindex`. Driven over all
3087 markets it is the only such code, and no contract market takes its sector
from the spot record.

With all six rows in place the record costs nothing: every market that leaves a
sector leaves one the venue's own data refutes.

### The six points, per sector

| sector | market list | order route | order shape | position and fill | candles | variant |
| ------ | ----------- | ----------- | ----------- | ----------------- | ------- | ------- |
| crypto | 1705 spot markets | `POST /api/v3/order` | `symbol`, `side`, `type`, `quantity` or `quoteOrderQty` | `fetch_balance`, `fetch_my_trades` | 1m to 1w, eight granularities | Crypto Scrumming |
| stocks | 164 spot, 398 contract | spot route; contract route under maintenance | same | same | same | Stock Scrumming |
| commodities | 13 spot, 23 contract | spot route; contract route under maintenance | same | same | same | Commodity Scrumming |
| forex | 8 spot, 8 contract | spot route; contract route under maintenance | same | same | same | Forex Scrumming |
| indices | 71 contract | contract route under maintenance | `symbol`, `vol`, `type`, `openType`, `side` | `fetch_positions` | same | Index Scrumming |
| futures_perps | 697 contract | contract route under maintenance | same | same | same | Futures Scrumming |

### The spot market buy carries a cash amount, and the sell carries a count

mexc's own New Order page names both units as alternatives on one order:

> base on different type, some params are mandatory:
> LIMIT — quantity, price. MARKET — quantity or quoteOrderQty

Which one the venue receives is decided by this program, not by the venue.
`ccxt.mexc.create_spot_order_request` writes `quantity` on a market order priced
None and `quoteOrderQty` of `amount` times `price` on a market order carrying a
price, and `src/exchange/ccxt_connector.py, in place_order` fetches a ticker and
supplies that price on a MARKET BUY alone. Composed with no credential reaching
the venue:

```
crypto/EUR buy  market  price None     quantity=0.001
crypto/EUR buy  market  price 50000    quoteOrderQty=50
crypto/EUR sell market  price None     quantity=0.001
crypto/EUR buy  limit   price 50000    quantity=0.001  price=50000
```

So mexc joins `CITED_CASH_MARKET_BUY`, the fifth member, and it is the first
venue there whose unit is set by the price this program supplies rather than by
the venue's own default. Its contract route takes no cash field at all: the same
composition on a crypto perpetual in USDT read
`{"symbol":"<BASE>_USDT","vol":1.0,"type":6,"openType":2,"side":1}` on both sides.

### The contract order route, in the venue's two references

mexc's older contract reference, at `mexcdevelop.github.io`, marks six of its own
order endpoints:

```
Order (Under maintenance)
Bulk order (Under maintenance)
Cancel the order (Under maintenance)
Cancel the order according to the external order ID (Under maintenance)
Cancel all orders under a contract (Under maintenance)
Trigger order (Under maintenance)
```

That reference documents `POST api/v1/private/order/submit`, and not the path
`ccxt` composes, `POST /api/v1/private/order/create`. The venue's current Place
Order page, at `www.mexc.com/api-docs`, documents that path and carries no notice
of maintenance. Both are on `api.mexc.com`, and the contract list itself carries
`apiAllowed` — true on 1168 of its 1197 markets and false on 29.

The order `ccxt` composes does not match the current page in its side, its type
and its leverage, so every MEXC contract order is refused before it is sent.
Every sector except indices and futures_perps also holds spot markets, which
reach the spot route. The refusal leaves indices and futures_perps no market
that trades, and leaves each of the other four its spot markets.

Code: `src/exchange/ccxt_connector.py, in MEXC_CONTRACT_REFUSAL`

### The eight connections

| # | the connection | mexc |
| - | -------------- | ---- |
| 1 | a connector exists and is registered | `SUPPORTED_EXCHANGES` holds `mexc`; an invented id does not |
| 2 | offered under every sector it serves | `venues_for_class` answers mexc on all six; an invented venue on none |
| 3 | the operator can enter its credentials | the Exchanges tab draws a mexc button on all six and the Add form names "Mexc (mexc)" on each |
| 4 | a Start press builds its connector | `CCXTConnector("mexc")` builds; an invented id raises `ValueError` |
| 5 | its market rules record on connect | `record_venue` wrote 3087 rows and `recorded_classes` read all six sectors back |
| 6 | its orders carry the shape the venue publishes | `market_order_types` reads each spot market's own orderTypes: 32 of 1536 name no MARKET and read limit only, read 2026-12-24; every other market reads "market and limit"; every contract order is refused before it is sent |
| 7 | a built variant selects for it | `variant_holds_market` reads true on all 3087 markets; 10 inverse perpetuals still refuse on `size_shape_refusal` |
| 8 | its gate decisions log under it | `gate_log_path` composes `trade/gate/mexc/<sector>/gate.log` for all six |

Connection 5 needed a repair. `ccxt.mexc.fetch_currencies` calls
`spotPrivateGetCapitalConfigGetall`, a signed endpoint, and carries ccxt's own
comment that "this endpoint requires authentication while fetchCurrencies is a
public API method by design ... and fallback to generating the currencies from
the markets". Driven against a credential mexc refuses that endpoint for,
`load_markets` raised `BadRequest: {"code":10072,"msg":"Api key info invalid"}`
and recorded no market at all. `mexc` now sits in `DISABLE_FETCH_CURRENCIES`
beside `coinbase`, so a key without the wallet scope still loads 3087 markets.

### Ten coin-margined perpetuals still refuse

`ccxt.mexc` sets its own `fetchMarkets` option to spot and linear swap, and ten
inverse perpetuals load anyway, each on a crypto base against the dollar. Each
is margined in the coin it tracks, so
`src/trading/scrumming/sizing.py, in permits_size_shapes` reads true and the only
shape the record leaves is a cash amount in the quote currency, on the buy and on
the sell alike. `size_shape_refusal` answers for all ten:

> the venue permits a cash amount alone on a buy of this product, and every built
> variant sizes a unit count rather than a cash amount in the quote currency

That is this issue's row 6, and mexc is the second venue after binance to select
it. The ten read and chart and refuse an order; the other 3077 size.

### The arithmetic

```
sector          offered  mexc markets  actionable  offered - actionable
crypto               22          1705          22                     0
stocks               21           562          21                     0
commodities          20            36          20                     0
forex                12            16          12                     0
indices              19            71          19                     0
futures_perps        17           697          17                     0
```

The offered set and the Add form's set are read from one superset,
`src/gui/main_tabs/asset_class_surface.py, in known_venues`, narrowed by
`src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_rows`, so
offered minus connectable is zero on every sector by construction.

The eleven venues this unit's shared paths also serve — coinbase, kraken, gateio,
bitget, okx, okxus, bitfinex, gemini, kucoin, bitstamp and cryptocom — were
driven before and after, twice each and minutes apart. Not one sector count
moved on any of them, in either pair. A tampered copy of the same reading is the
control, and the comparison reports it as a difference.

### The verdict, three words only

```
crypto           yes
stocks           yes
commodities      yes
forex            yes
indices          yes-if
futures_perps    yes-if
```

Each yes-if names the same first cost: every MEXC contract order is refused until
the derivative sectors build the side, type and leverage the current Place Order
page names, and every market in those two sectors is a contract. futures_perps
names a second cost of its own: 10 of its 697 markets are coin-margined inverse
perpetuals whose only permitted shape is a cash amount, which this issue's row 6
has not built, so those ten read and chart and refuse an order. The other 687 and
all 71 index markets size, and the send then refuses them. What waits is that
contract order, and a variant that sizes a cash amount. Neither sector is a "no",
because the door exists.

The full readings are in
[../audits/2026-10-11_mexc_wired_sectors/REPORT.md](../audits/2026-10-11_mexc_wired_sectors/REPORT.md).

### What the mexc reading cannot show

No credential was used, so nothing above proves mexc accepts a live order from
this program; the order bodies are what the library composes, not what mexc
acknowledged. mexc's own Help Center cannot be read as text: a support article on
`www.mexc.com` serves 93,327 bytes of markup yielding 104 characters, and an
invented article id on the same host serves 93,329 bytes yielding the same 104,
so no refusal clause and no absence of one can be read there. The same reader
pulls 363,926 characters and 37 mentions of "United States" off Coinbase's own
United States user agreement, which is the positive control, and 6,126 characters
off `blog.mexc.com` against 1,925 for that host's own 404, which is the negative
one. Every quotation above comes from `api.mexc.com` or from
`mexcdevelop.github.io/apidocs/`, and each of those answers 403 or 404 for a path
that cannot exist.

## Alpaca, the first broker wired sector by sector

Read 2026-10-11 from Alpaca's own documented API host, its own support articles
and its own credential-free crypto market-data route. No credential was sent and
no order was placed, previewed, priced, amended or cancelled.

A broker is not a library venue. `ccxt.alpaca.fetch_markets` calls a private
route, so the library cannot list this venue's markets without a key and
`src/stocks/alpaca_connector.py, in AlpacaConnector` is the path instead.

### The two vocabularies the venue publishes per asset

Alpaca names a class and an exchange on every asset record, and its own
`/v2/assets` reference carries both lists.

| vocabulary | the words | how many reach a sector |
| ---------- | --------- | ----------------------- |
| `AssetClass` | us_equity, us_option, crypto, crypto_perp, treasury, corporate, global_equity, us_index, us_equity_chain, ipo | 6 of 10 |
| `Exchange` | AMEX, ARCA, BATS, NYSE, NASDAQ, NYSEARCA, OTC, CRYPTO | every one an equity venue, or crypto |

`src/stocks/alpaca_connector.py, in ASSET_CLASS_SECTORS` maps the six that
reach one. `us_option` names a product the platform draws no sector for,
`treasury` and `corporate` are bonds, and `us_equity_chain` names an option
chain rather than a market, so each records no sector at all.

### What the sector record gained and cost

Before this unit, `src/stocks/broker_base.py, in record_markets` called
`record_venue` with no `classes`, so every broker market recorded under no
sector and the wizard's sector filter read each one as crypto.

```
74 published asset records written
before  0 of 74 carry a sector
after  74 of 74 carry a sector
        crypto 72, commodities 1, stocks 1
```

The one commodity is PAXG against the dollar, Pax Gold, and
`src/trading/scrumming/sizing.py, in CITED_VENUE_BASE_SECTORS` carries it,
beside the cryptocom row for the same token. The record costs nothing: of the 73
coin pairs Alpaca's own table marks, 72 keep crypto and the gold token moves to
the sector its redemption names. A control broker naming no sector writes its
row and carries no class, so the field is the reader's answer and not a default.

### The sector a broker is offered under, narrowed to what it serves

`src/stocks/alpaca_connector.py, in broker_serves_sector` answered True for all
six sectors, because `BrokerBase.SECTORS_SERVED` was empty and an empty tuple
narrows nothing. `AlpacaConnector.SECTORS_SERVED` now names the venue's own
four, so forex and futures take no broker route.

| sector | offered | unit rule | session | order types | markets |
| ------ | ------- | --------- | ------- | ----------- | ------- |
| crypto | yes | fractional | continuous | market and limit | 73 |
| stocks | yes | fractional | us_equity | market and limit | the venue's own, 401 without a key |
| commodities | yes | fractional | continuous | market and limit | 1 |
| indices | yes | whole | us_equity | market and limit | 0 recorded, 4 underliers published |
| forex | no | none | none | none | 0 |
| futures_perps | no | none | none | none | 0 |

Every row of the first four was None before this unit except the stocks unit
rule and the stocks session. `src/trading/scrumming/sizing.py, in order_types_for`
answered nothing in all six sectors, which is the sixth venue in a row where
that held.

### The order shape, and which of the two routes this program composes

Alpaca publishes two size fields on one endpoint and takes one or the other.
Quoted from its own order spec:

> `notional` — "dollar amount to trade. Cannot work with `qty`. Can only work
> for market order types and day for time in force."
>
> `qty` — "number of shares to trade. Can be fractionable for only market and
> day order types."

`src/stocks/alpaca_connector.py, in AlpacaConnector.place_order` composes `qty`
and nothing in `src/` writes `notional`, so the size is a unit count on both
sides and every built variant already sizes one. Alpaca therefore takes no row
in `src/trading/scrumming/sizing.py, in CITED_CASH_MARKET_BUY`.

Each size and each limit price goes as a plain decimal string, so a price of
0.00001235 reaches the venue whole and never as 1.235e-05.

Code: `src/stocks/alpaca_connector.py, in plain_decimal`

The whole-share floor is the record's own. `size_increment` reads
`min_trade_increment` first and `WHOLE_SHARE_INCREMENT` where the record reads
`fractionable` False, which `recorded_unit_rule` answers whole units for, which
`VARIANT_WHOLE_UNIT` holds. Driven on the venue's own two published records: a
record with `fractionable` False reads whole and a crypto-dollar pair with
`min_trade_increment` 0.0001 reads fractional. The cash floor is published too:
the venue enforces a minimum notional amount of one dollar for buy entry orders.

### A time in force three of Alpaca's own pages refuse

`src/stocks/broker_exchange.py, in BROKER_ORDER_TYPES` maps a market order onto
`TimeInForce.DAY`. Alpaca does not accept `day` on a crypto market:

> its order spec — "Crypto trading: gtc, ioc"
>
> its Crypto Spot Trading page — "the supported `time_in_force` values are
> `gtc`, and `ioc`"
>
> its support article dated October 2025 — "Market, Limit, and Stop Limit orders
> are supported while the supported time_in_force values are gtc and ioc"

`src/stocks/alpaca_connector.py, in published_time_in_force` answers the value
the venue takes for the market. Driven on both symbol shapes with no request
sent:

```
crypto/dollar  day -> gtc    AAPL  day -> day
crypto/dollar  gtc -> gtc    AAPL  gtc -> gtc
crypto/dollar  ioc -> ioc    AAPL  ioc -> ioc
```

A whole-share equity order is unchanged, which is the control: the substitution
fires only where the venue publishes a refusal.

### A fraction of a share goes as a day order

Alpaca's Fractional Trading page, read 2026-12-24, supports "market, limit, stop
& stop limit orders" "by setting `time_in_force` to `day`". A limit order comes
in as `gtc`, so `published_time_in_force` names `day` for an equity quantity
that carries a fraction. Driven through the order path with no request sent:

```
equity, 1.5 shares   limit   gtc -> day
equity, 2 shares     limit   gtc -> gtc
```

Code: `src/stocks/alpaca_connector.py, in published_time_in_force`; `src/stocks/alpaca_connector.py, in fractional_quantity`

### An equity limit price on the venue's decimals

Quoted from Alpaca's Orders at Alpaca page, read 2026-12-24:

> "Limit price >=$1.00: Max Decimals= 2"
>
> "Limit price <$1.00: Max Decimals = 4"
>
> "Orders received in excess of the minimum price variance will be rejected."

The asset record gives `price_increment` as "Field available for crypto only",
so the step comes from that page. An equity record carries a 0.01 step, and a
0.0001 step below $1.00. The order path moves each limit price onto the step its
own price takes:

```
20.123456    ->  20.12
0.51234567   ->  0.5123
500.123456   ->  500.12
```

Code: `src/stocks/alpaca_connector.py, in asset_rules`; `src/exchange/base.py, in MarketRules.price_step`

### The broker fill ledger

OVERTAKEN, quoted whole:

> **No fill ledger.** Neither broker publishes a filled-trade history.
> `get_my_trades` raises, and
> `src/trading/scrumming/reconciliation.py`, in
> `refresh_exchange_position_health`, answers False for an exchange that cannot
> serve it. A broker bot's venue-side realised profit, fee total, cost basis and
> unrealised figure therefore have no reading. The order path is unaffected: the
> ladder sizes from the recorded market rules and the bot's own lots.

True today: that is Robinhood's absence and not Alpaca's. Alpaca publishes
`GET /v2/account/activities/{activity_type}`, and `FILL` is the first of the 42
words its own `ActivityType` enum holds. The record carries every field
`src/exchange/base.py, in Trade` declares except the fee.

| `Trade` field | Alpaca's own field, in its own words |
| ------------- | ------------------------------------ |
| `id` | `id`, "always in \"::\" format" |
| `symbol` | `symbol`, "The symbol of the security being traded" |
| `side` | `side`, "buy or sell" |
| `amount` | `qty`, "The number of shares involved in the trade execution" |
| `price` | `price`, "The per-share price that the trade was executed at" |
| `timestamp` | `transaction_time`, "The time at which the execution occurred" |
| `fee` | no field on a fill |

`src/stocks/broker_base.py, in BrokerBase.list_fills` is the route every broker
answers and `PUBLISHES_FILL_HISTORY` is the declaration that decides whether it
is read. `src/stocks/alpaca_connector.py, in AlpacaConnector.list_fills`
composes the venue's own query — `page_size`, `after`, `until` — and
`src/stocks/broker_exchange.py, in broker_trade` reads one record into a
`Trade`. Driven on the record Alpaca's own reference publishes as its example:

```
id 20220202135509981::2d7be4ff-...  symbol AAPL  side buy
amount 2.0  price 174.78  fee 0.0  timestamp 1643828109.981482
```

Three two-sided controls. A blank record reads amount 0.0, price 0.0 and
timestamp 0.0, so a string field is read and a missing one is not invented. A
record whose side reads `sell` answers sell. And a broker declaring
`PUBLISHES_FILL_HISTORY` False still raises its own sentence, "Nosector
publishes no filled-trade history", while the publishing broker answers one
trade, and the same call narrowed to another market answers none.

So three of the four blank figures now have a reading — realised profit, cost
basis and the unrealised figure — and the fee total does not. That last one is
Alpaca's own absence, named in its own words: the fee is posted as its own
activity, `FEE` a fee in dollars and `CFEE` "Crypto fee", and
"Fees are currently calculated and posted end of day. If you query on same day
of trade you might not get results." No fee reaches a fill, so `Trade.fee` is
0.0 however the ledger is paged.


### The page cap, and the false "complete" it would have produced

Alpaca caps one activity page at 100 records and `src/exchange/fill_history.py,
in FILL_PAGE_LIMIT` asks for 500. `src/exchange/fill_history.py, in
FillHistory.refresh` reads a page shorter than what it asked for as the end of
the ledger and sets `complete` True. A single-page read of a 250-fill ledger
would therefore have answered 100 records and been recorded as the whole
history — a false completeness on the figures a broker bot reports.

`src/stocks/alpaca_connector.py, in AlpacaConnector.list_fills` walks the
venue's own `page_token` instead, until the caller's record count is held, until
a page comes back short, or until `FILL_PAGES_MAX` pages. Driven over a served
ledger with no request sent:

```
ledger size   records answered   pages walked   FillHistory complete
          3                 3              1    True
        100               100              2    True
        250               250              3    True
        600               500              5    False
       5000               500              5    False
```

The 250 row is the repair: 250 of 250 and `complete` True, where one page
answered 100 of 250 and `complete` True. The 600 and 5000 rows are the honest
refusal: the caller asked for 500, got 500, and `complete` reads False because
the ledger is longer.

The route takes no symbol of its own, so one market's fills are found by reading
the whole account's activity. Two controls on that: a 300-fill ledger holding
only another market answers **0** records over 4 pages and still terminates, and
an empty ledger answers **0** over 1 page. A walk that stops on
`FILL_PAGES_MAX` logs the truncation by name rather than returning quietly.
`fill_page_size(500, ceiling=None)` answers 500 and `fill_page_size(500)`
answers 100, so the page cap and the record count are two separate numbers.
### Who may hold an account

Alpaca is the first venue on this page whose own pages **require** a US person
rather than refusing one. Quoted whole from its own support article:

> "For U.S. Residents — If you are a U.S. resident, you will need to meet the
> following requirements to open an Alpaca account: Be at least 18 years old,
> Have a valid Social Security Number (not a Taxpayer Identification Number),
> Have a legal U.S. residential address within the 50 states or Puerto Rico: Be
> a U.S. citizen, U.S. permanent resident, or hold a valid U.S. visa."

Its own Domestic (USA) Accounts page lists 54 state codes for a US tax resident
— all 50 states, the District of Columbia and three Armed Forces codes — and
excludes none. Its Account Application, Margin Agreement and Customer Agreement,
33 pages and 103,748 characters, carries no refusal of a US person: "United
States" appears 6 times and each one defines a US person or waives a foreign
venue. `alpaca` therefore stays out of both refusal sets in
`src/exchange/ccxt_connector.py`.

One condition is unread, and it is named rather than reported absent. Alpaca's
own Crypto Spot Trading page states "cryptocurrency trading is open to select
international jurisdictions and some U.S. jurisdictions" and links to a region
list at `alpaca.markets/support/what-regions-support-cryptocurrency-trading`,
which answers 404. No article in the venue's own 24-category support index
publishes that list. The state condition on the crypto sector is **not
established**.

### What the forex "no" rests on

The door does not exist, and three readings say so. None of the ten `AssetClass`
words names a currency. Alpaca's own documentation index holds 696 pages across
its four projects and 259 reference endpoints in the US project, of which
"forex" names two and both are rate readings on the Market Data host. And Local
Currency Trading, its one product that touches a currency, trades something
else in its own words: "Local Currency Trading allows customers to trade US
equities in over 15+ local currencies, with FX conversion done on-the-fly."

The control that makes the census honest: the same reading over the same index
finds eight order routes, among them "Create an Order" at `POST /v2/orders`. A
census that finds an order door where one exists, and none here, is naming the
venue rather than its own reach.

### Why futures reads "not established" and not "no"

`crypto_perp` is one of the ten `AssetClass` words. Against it: no perpetual is
named in any of the 696 documentation pages or 259 endpoints, and no
credential-free route prices one. Two readings that looked like evidence turned
out to be the reading method and not the venue. A 401 on
`data.alpaca.markets/v1beta1/crypto-perps/...` answers the same 401 at the same
172 bytes for an invented family on the same prefix, so it is the host's auth
gate and names no path. And the crypto bar route's own symbol pattern
`^[A-Z]+x?/[A-Z]+$` admits a lowercase `x`, the tokenised-equity convention, but
`AAPLx` and the invented `ZZZZ`, each against the dollar, both answer
`{"bars":{}}` at 11 bytes while PAXG against the dollar answers 121 bytes with a
price of 4185.0. An empty answer
carries nothing; a priced one does.

### The arithmetic, offered minus connectable on Alpaca

```
sector          offered  alpaca markets  actionable  offered - actionable
crypto               22              73          22                     0
stocks               21   the venue's own         21                     0
commodities          20               1          20                     0
forex                12               0          12                     0
indices              19               0          19                     0
futures_perps        17               0          17                     0
```

The stocks count is the venue's and not this page's: `/v2/assets` answers 401
with no credential and no public route enumerates Alpaca's equities, so the
figure is left unnamed rather than invented.

### The Alpaca verdict, three words only

```
crypto           yes
stocks           yes
commodities      yes
forex            no
indices          yes-if
futures_perps    not established
```

`forex` is a proven no and the first on this page. `indices` names its cost:
an index reaches an order as an index option, the contract list is
`/v2/options/contracts` and `AlpacaConnector.list_assets` reads `/v2/assets`, so
no index symbol records today. What the operator must do is the venue's own
sentence: "Contact your Customer Success Manager for pricing and the steps to
enable index options. Enablement is at the correspondent and the end account."
The index-fund share is reachable now and records under stocks, which is where
Alpaca's own class word puts it.

The full readings are in
[../audits/2026-10-11_alpaca_wired_sectors/REPORT.md](../audits/2026-10-11_alpaca_wired_sectors/REPORT.md).

### What the Alpaca reading cannot show

No credential was used, so nothing above proves Alpaca accepts a live order from
this program; the order bodies are what this tree composes, not what Alpaca
acknowledged. The equity market list was never read: `/v2/assets` answers 401
without a key, so the stocks sector's count is the venue's own. The 73 coin pairs
come from the venue's own support table dated March 2026 and not from its order
API. Every quotation above comes from `docs.alpaca.markets`,
`alpaca.markets/support` or `files.alpaca.markets`, and on the first of those an
invented slug answers 404 at 340,348 bytes against 487,170 to 824,486 for a real
page. On the marketing root an invented path answers 200 at 81,029 bytes under
the title "Alpaca - 404 not found", so nothing is quoted from that host on status
alone. The negative control for the refusal reading is Coinbase's own United
States user agreement, which answers 363,665 characters with 37 mentions of
"United States" and no refusal.

## Schwab, read from its own pages on 2026-10-11

Schwab is one venue id over three firms, and each firm carries its own sectors
and its own eligibility rule. Every figure below comes from a Schwab host with
no credential sent and no order placed, previewed, priced, amended or cancelled.

| the firm Schwab's own pages name | the sectors it carries |
| --- | --- |
| Charles Schwab & Co., Inc. | stocks |
| Charles Schwab Futures and Forex LLC | commodities, indices, futures, forex, crypto futures |
| Charles Schwab Premier Bank, SSB | crypto spot |

### Which host answers, and which answer carries no information

| host | a real path | an invented path | does the status name a path |
| --- | --- | --- | --- |
| `www.schwab.com` | 200, 339,131 to 675,191 bytes | 404, 360,187 bytes | yes |
| `api.schwabapi.com/trader/v1/` | 401, 161 bytes | 404, 172 bytes | yes |
| `api.schwabapi.com/marketdata/v1/` | 401, 22 bytes | 404, 22 bytes | yes |
| `disclosures.schwab.com` | 200, 244,557 to 637,505 bytes | 403, 111 bytes | yes |
| `contentdelivery.schwab.com` | 200, 150,309 bytes | 404, 0 bytes | yes |
| `developer.schwab.com` | 200, 55,033 bytes | 200, the same bytes | no |
| the developer portal's content API | 401, 83 bytes | 401, 83 bytes | no |

A plain request is refused on every Schwab host. With a browser user agent the
retail pages and the documents answer, and the two bottom rows still do not: the
developer portal serves one JavaScript shell for a real product page and an
invented slug alike, and the content behind it answers the same 401 at the same
byte count for both. **Schwab publishes its order spec on no credential-free
route.** What the portal does publish is its own sitemap, naming 33 pages and 6
API products: account and client data, advisor services, data aggregation, tax
data, Trader API commercial and Trader API individual. There is no futures
product, no forex product and no crypto product among the six.

### The order route, censused on the host whose status discriminates

Eighteen paths were tried under `/trader/v1/` and ten under `/marketdata/v1/`.

| what exists | what does not |
| --- | --- |
| `/trader/v1/accounts` | `/trader/v1/accounts/{n}/previewOrder` |
| `/trader/v1/accounts/accountNumbers` | `/trader/v1/accounts/{n}/positions` |
| `/trader/v1/accounts/{n}/orders` | `/trader/v1/accounts/{n}/balances` |
| `/trader/v1/orders` | `/trader/v1/accounts/{n}/activities` |
| `/trader/v1/accounts/{n}/orders/{id}` | `/trader/v1/futures/orders` |
| `/trader/v1/accounts/{n}/transactions` | `/trader/v1/forex/orders` |
| `/trader/v1/accounts/{n}/transactions/{id}` | `/futures/v1/orders` |
| `/trader/v1/userPreference` | `/forex/v1/orders` |
| the ten `/marketdata/v1/` readings | `/crypto/v1/orders` |

**One order route serves the whole venue**,
`POST /trader/v1/accounts/{accountNumber}/orders`. There is no futures order
route and no forex order route.

One reading on this host was the measurement and not the venue.
`/marketdata/v1/futures/quotes` and `/marketdata/v1/forex/quotes` each answer
401, which reads like two gated data families. An invented word answers the same
401 at the same 22 bytes on the same shape, because that path is the
single-symbol quote route and its symbol matches any word. Neither answer names
a futures or a forex family, and the two that do name one are
`/marketdata/v1/forex/pricehistory` and `/marketdata/v1/futures/chains`, both
404.

### The products, from Schwab's own two tables

Its futures-markets page names ten product families itself and gives every
product a symbol, a multiplier, a minimum tick size, a settlement word and its
trading hours. The table holds 163 rows over **139 unique contracts**: each of
the 24 rows under Micros repeats a row in another family, and no symbol sits
under Micros alone.

| Schwab's own family | contracts | the sector it reaches |
| --- | --- | --- |
| Single Stock | 55 | stocks |
| Agriculture | 22 | commodities |
| Stock Indices | 14 | indices |
| Metals | 11 | commodities |
| Energy | 9 | commodities |
| Crypto | 8 | crypto |
| Currency | 8 | forex |
| Interest Rates | 7 | none this platform draws |
| Softs | 5 | commodities |
| Micros | 24 | each repeats another family's row |

Per sector that is stocks 55, commodities 47, indices 14, crypto 8, forex 8 and
7 under Interest Rates, and 55 + 47 + 14 + 8 + 8 + 7 = 139.

Its currency table, headed "Currency pairs available at Schwab", lists **70
spot pairs over 19 currency legs**. The table renders 11 of the 12 rows it
declares, and the page's own headline reads "Access to over 65 currency pairs".

### The sector each market reaches

- **crypto** — 8 dated contracts over four crypto underliers, a full-size and a micro contract on each. Spot crypto is a separate account at Charles Schwab Premier Bank, and its own FAQ reads "you cannot currently buy and sell individual cryptocurrencies through a Schwab brokerage account".
- **stocks** — "most U.S.-listed stocks and ETFs", beside the 55 single-stock futures.
- **commodities** — 47 contracts, `/GC` gold, `/SI` silver, `/HG` copper, `/CL` crude, `/NG` natural gas, `/ZC` corn, `/ZW` wheat, `/ZS` soybean, `/LE` live cattle and `/HE` lean hog among them.
- **indices** — 14 contracts: `/ES` and `/MES` on the S&P 500, `/NQ` and `/MNQ` on the Nasdaq-100, `/RTY` and `/M2K` on the Russell 2000, `/YM` and `/MYM` on the Dow, `/VX` and `/VXM` on the VIX, `/NKD` and `/MNK` on the Nikkei 225, `/EMD` on the S&P Mid-Cap 400, `/MME` on MSCI Emerging Markets.
- **forex** — 70 spot pairs beside 8 contracts: `/E7`, `/J7`, `/M6E`, `/M6A`, `/MCD`, `/M6B`, `/MSF` and `/DX`.
- **futures and perpetuals** — all 139 contracts, every one dated. Schwab lists no perpetual: the word names none of the 139 rows.

The crypto entry above is overtaken, and it is kept as written. Those eight
contracts now record under futures_perps:
`src/stocks/schwab_connector.py, in asset_sector` passes the family's sector
through `src/trading/ata_spm.py, in contract_class`. No Schwab market records
under crypto now, because its spot crypto sits in an account no interface
reaches.

Schwab is now off the crypto list as well. `SchwabConnector.SECTORS_SERVED` names
five sectors, and `venue_classes` answers stocks, commodities, forex, indices and
futures_perps.

### The size unit, and the two the venue offers

Schwab publishes two size units on its equity order and names both: "Place
trades in dollar or share amounts". Its own fractional-shares page sets the
floor, "Own fractional shares of most U.S.-listed stocks and ETFs for as little
as $1", and its brokerage account agreement sets the grain, "Schwab calculates
the quantity, unit price, and market price out to four decimal places if
necessary". **This program composes the share count**, so a Schwab equity order
carries a unit count and `market_buy_names_cash` answers False for it.

Its spot crypto account is the one Schwab market whose buy is a cash amount,
quoted whole from section 5.3 of the Cryptocurrency Account Agreement: "When a
Trade Order is entered, the notional U.S. dollar value of the purchase or the
quantity of Cryptocurrencies for the sale, plus applicable fees, will be
deducted from your Account's available balance." That account has no order route
at all, so no order this program places can carry that unit, and Schwab stays out
of `CITED_CASH_MARKET_BUY`.

Its 70 spot currency pairs trade in lots, which its own page sizes: "Standard
lots represent 100,000 units and mini lots represent 10,000 units", with
"1,000-unit increments, also known as 'micro lots'". **Each lot is a whole number
of units**, so `WHOLE_UNITS` holds a currency lot and `UNIT_RULES` needs no third
member.

### The order types, which Schwab states per session

Its own Extended Hours Trading page names the regular session's types and the
extended session's in two sentences:

- regular session — "Many order types and conditions are accepted, including: market, limit, stop-limit, all-or-none, etc."
- extended session — "Only limit orders are accepted."

`session_order_types` in `src/trading/scrumming/sizing.py` answers the second,
and `market_replaces_market_order` reads it at the moment of the order, so a
market order into a US equity session outside normal hours becomes a limit order
before it is sent. The record `BotContainer._get_market_rules` caches carries one
answer for the whole day, so the session is read at the order site and not off
that record.

Its Cryptocurrency Account Agreement publishes both types for the crypto sector
in section 5.7: "If you place a market order, you agree to pay or receive the
prevailing market price at execution" and "If you submit a limit order, you agree
to pre-fund the amount of such limit order". Commodities, forex, indices and
futures hold no order-type row, because no Schwab page read names an order type
for a futures or a forex market: of the 1637 pages its own sitemap lists, 88 name
futures and 59 name forex, and the phrase "market order" appears on none of those
read. That is an absence recorded as not established, never as a refusal.

### The sessions, four of them, and only one matching a declared word

| sector | Schwab's own hours | the declared word |
| --- | --- | --- |
| stocks | a regular session, an "After-hours session: 4:05 p.m. to 8:00 p.m.", a 13-hour window, a 24-hour window | `us_equity` |
| commodities, indices, futures | "6 p.m. ET Sunday to 5 p.m. Friday" | neither |
| crypto | "5:02 p.m. ET on Friday to 5 p.m. Friday", with "a two-hour halt between 3 a.m. and 5 a.m. ET every Saturday" | neither |
| forex | "23 hours per day, 5 days per week", "6:00 p.m. ET on Sunday through 5:00 p.m. ET on Friday" | neither |

`CITED_VENUE_SESSIONS` holds one Schwab row and five sectors hold none. Citing
either declared word for the other four would claim hours Schwab does not
publish; an absent row claims nothing and leaves the recorded step governing.

### Who may hold the account

Three firms, three rules, and two of them name a state.

The site, on every page: "This site is designed for U.S. residents. Non-U.S.
residents are subject to country-specific restrictions."

The forex page: "Forex accounts are not available to residents of Ohio or
Arizona."

The Cryptocurrency Account Agreement, section 1.9, quoted whole:

> "Available Only to U.S. Residents — Accounts are available exclusively to
> residents of all 50 United States except New York and Louisiana. New York and
> Louisiana State residents (as defined under applicable state law) are not
> currently eligible to open an Account. Customers residing in U.S. territories
> or foreign countries are also not eligible to open an Account."

The same agreement repeats it in section 10.1 as a warranty the holder gives:
"You are a U.S. resident who is eighteen years of age or older and not a resident
of New York or Louisiana, as defined y relevant state law, or any U.S.
territory." The Futures Client Agreement names no state and no residency
refusal.

**This inverts the Alpaca reading twice.** Alpaca requires a US address "within
the 50 states or Puerto Rico" and excludes no state. Schwab requires a US
resident, refuses four states across two sectors, and refuses every U.S.
territory, Puerto Rico among them.

### The ticker collision on an equities venue

| code | the equity | the currency | which reading wins, and how the venue says so |
| --- | --- | --- | --- |
| `NOK` | Nokia, a listed ADR | the Norwegian krone, a base currency on `NOK/SEK` and `NOK/JPY` and a quote leg on 7 more pairs | both, and the symbol says which: a bare code is an equity and a slashed pair is a currency market |
| `AMD` | Advanced Micro Devices, and `/SAMD0` under Single Stock | the Armenian dram | the equity; `AMD` names none of the 70 pairs |
| `COP` | ConocoPhillips, and `/SCOP0` under Single Stock | the Colombian peso | the equity; `COP` names none of the 70 pairs |
| `SGD` | none | the Singapore dollar, a leg on 4 pairs | the currency; `SGD` bases no Schwab equity |

`NOK` is the first code in this issue that is genuinely both on one venue.
Schwab's own symbology settles it with no cited row:
`currency_pair_symbol` in `src/stocks/schwab_connector.py` reads a currency
market only where a member of `CURRENCY_LEGS` sits on both sides of the
separator, and `futures_symbol` reads a contract only where the leading slash
sits, so a bare code can only be the equity. `STABLECOIN_DENYLIST` in
`src/exchange/market_inspector_fetcher.py` is read over a venue's own tickers,
and a broker publishes none through that path, so none of its codes touches a
Schwab symbol.

### The fill ledger, and the four figures

`/trader/v1/accounts/{n}/transactions` exists and
`/trader/v1/accounts/{n}/activities` does not, so the transaction list is the
only fill ledger Schwab publishes. Its record's fields are published nowhere a
credential-free reader reaches, so `SchwabConnector.PUBLISHES_FILL_HISTORY` is
False and `BrokerExchange.get_my_trades` raises its own sentence. A reader
written against field names this program never read would name fields it never
saw, and none of the four figures — realised profit, cost basis, the unrealised
figure, the fee total — is read for Schwab today. The paging shape is **not
established** for the same reason.

### TD Ameritrade, measured again

| the reading | the answer |
| --- | --- |
| DNS for `developer.tdameritrade.com` | no record at all |
| `www.tdameritrade.com` | Schwab's own authorization wall |
| "tdameritrade" in Schwab's own sitemap | 0 of 1637 pages |
| "ameritrade" in Schwab's own sitemap | 0 of 1637 pages |
| control, an invented word | 0 of 1637 |
| control, "futures" | 88 of 1637 |

`tdameritrade` names no venue that exists. The id stays in `EQUITY_VENUES` until
the row that reshapes the Exchanges tab removes it, and the reading sits beside
it in `src/gui/main_tabs/asset_class_surface.py`.

### Overtaken sentences on this page

OVERTAKEN, quoted whole:

> "| schwab | crypto, stocks, commodities, indices, futures_perps |"

True today: schwab is offered under all six sectors. `venues_for_class("forex")`
holds it, because its own tables list 70 spot currency pairs and 8 Currency
contracts and the screen offered none of those 78 markets.

OVERTAKEN, quoted whole:

> ```
> "| Schwab | **no** | **no** | the Trader API places no fractional order, and no connector exists |"
> ```

True today: a connector exists. `src/stocks/schwab_connector.py, in
SchwabConnector` answers `BrokerBase` and `BROKER_CONNECTORS` holds the
`schwab` id. Whether the Trader API places a fractional order is **not
established**: Schwab's own equity pages state "Place trades in dollar or share
amounts" with a $1 floor, and its order body's fields are served only to a
signed-in developer, so neither this page's "no" nor its opposite can be read
from a credential-free host.

OVERTAKEN, quoted whole:

> ```
> "| Schwab | yes | no | the Trader API places no fractional order at all. Schwab Trader API developer portal, read 2026-09-24 |"
> ```

True today: the developer portal cannot be read without signing in. It answers
200 at 55,033 bytes for a real product page and for an invented slug alike, and
the content behind it answers 401 at 83 bytes for both, so no sentence can be
quoted from it. The fractional order is **not established**, and the fractional
equity is published: "Own fractional shares of most U.S.-listed stocks and ETFs
for as little as $1".

### What the Schwab reading cannot show

No credential was used and no developer account was registered, so nothing above
proves Schwab accepts an order from this program. **The order body's fields were
never read**, which is why `SchwabConnector.place_order` raises instead of
composing one. No market list was read either: `/trader/v1/accounts` and every
`/marketdata/v1/` route answer 401 without a token, so the 139 contracts and the
70 pairs come from Schwab's own retail tables and not from its API. One act
settles all six sectors at once — registering for the Trader API Individual
product on `developer.schwab.com` and reading the order spec it serves there.
The positive control for every census above is that the same reading finds the
doors that do exist: 8 trader routes, 10 market-data routes, 88 futures pages and
59 forex pages, where an invented word finds 0.

## 2026-10-11 — Interactive Brokers, all six sectors and a published order body

`ibkr` is the first broker whose order body this program composes. Schwab serves
its order spec only to a signed-in developer, so
`src/stocks/schwab_connector.py, in SchwabConnector.place_order` raises. Interactive
Brokers serves a complete OpenAPI document on a credential-free route, so
`src/stocks/ibkr_connector.py, in IbkrConnector.place_order` sends a real body.

Every figure below was read on 2026-10-11 from the firm's own hosts, with no
credential sent, no order placed or previewed, and no account registered.

### The one document every answer comes from

| the reading | the answer |
| --- | --- |
| `api.ibkr.com/gw/api/v3/api-docs` | 200, 939,918 bytes, no credential |
| its own title and version | "IB REST API", openapi 3.0.0, version 2.41.0 |
| paths it names | 179 |
| order routes among them | **1** |
| `api.ibkr.com/v1/api/<a real route>` | 401, 49 bytes |
| control, `api.ibkr.com/v1/api/<an invented route>` | 401, **49 bytes** |
| `www.interactivebrokers.com/<a real product page>` | 200, 217,058–303,618 bytes |
| control, `www.interactivebrokers.com/<an invented page>` | **404**, 17,287 bytes |
| control, an invented host | 000, no DNS record |

The API host's status names no path: a real route and an invented one answer the
same 401 at the same byte count. The document names the routes instead, and the
product host's status does discriminate.

### The one order route, and the fields its own schema marks required

`POST /v1/api/iserver/account/{accountId}/orders`, `operationId`
`submitNewOrder`, with a JSON array of order tickets under `orders`.

| field | its own description | what this program sends |
| --- | --- | --- |
| `conid` | "IB contract ID of the instrument" | the record's own contract id |
| `orderType` | "IB order type identifier" | `MKT`, `LMT`, `STP` or `STP LMT` |
| `side` | enum `BUY`, `SELL` | the bot's own side |
| `tif` | enum `DAY`, `IOC`, `GTC`, `OPG`, `PAX` | what `published_time_in_force` names |
| `quantity` | "Quantity of the order ticket in units of the instrument" | the unit count `sized_order` floored |

Four more fields the same schema publishes reach the body where the market calls
for them: `secType`, `price`, `auxPrice` and `manualIndicator`.
`src/stocks/ibkr_connector.py, in order_body` composes all nine and raises
`ValueError` for a side or an order type the document does not name.

### The reply message an order can answer with

The order route can answer with an order reply message in place of an order id.
The document's own example carries message id `o354`: "You are submitting an
order without market data." Its "Confirm Order Reply Message" route,
`POST /v1/api/iserver/reply/{replyId}`, takes `{"confirmed": true}`, which
"proceeds with order submission". The connector confirms each reply message it
is answered with until an order id comes back. A message id it has already
confirmed ends the loop, and the answer then raises, naming the message.

```
o354, then an order id            2 requests   order placed
o354, then o163, then an order id 3 requests   order placed
o354, then o354 again             2 requests   raises
```

Code: `src/stocks/ibkr_connector.py, in IbkrConnector.place_order`; `src/stocks/ibkr_connector.py, in reply_prompt`

### The field that would have cost every futures order

Quoted whole from `manualIndicator`'s own description in that document:

> "For all orders for US Futures products, clients must submit this flag to
> indicate whether the order was originated manually (by a natural person) or
> automatically (by an automated trading system transmitting orders without human
> intervention). Submit a True value to indicate a manually originated order, and
> submit a False value to indicate an automated order. Orders for USFUT products
> that do not include this field will be rejected."

This platform transmits with no human intervention, so
`src/stocks/ibkr_connector.py, in MANUAL_ORDER` is False and
`MANUAL_INDICATOR_SECTORS` names the three sectors whose markets are contracts.
An order into commodities, indices or futures_perps carries the flag.

### Fractional shares, and the page that refuses them

| ibkr's own page | its own sentence |
| --- | --- |
| Fractional Trading | invest as little as one dollar |
| the same page's Get Started list | Trader Workstation, IBKR Mobile on four devices, Client Portal |
| order-type Notes & Limitations | "Interacive Brokers APIs do not support fractional or cash quantity trading with exception to Cryptocurrencies and Forex trading." |
| the minimum-order FAQ | "You can place trades with an order size as low as 1 share, 1 contract, 1 unit of currency." |

Six platforms reach a fraction of a share and the API is not one of them. The
order schema's own `quantity` is `type: number`, which permits a decimal, so the
schema allows what the page refuses. The reading that satisfies both is that the
fraction is a platform feature, so `CITED_UNIT_RULES[("stocks", "ibkr")]` is
`WHOLE_UNITS`. This inverts alpaca and schwab, which are both fractional.

### The unit rule per sector

| Sector | rule | the venue's own figure |
| --- | --- | --- |
| crypto | fractional | "The minimum order size is .00000001." |
| stocks | whole | "an order size as low as 1 share" |
| commodities | whole | "Efficient Pricing in Quantities as Small as 1 Ounce" |
| forex | fractional | "units of the first currency of the pair", no step named |
| indices | whole | one contract, each carrying its own multiplier |
| futures_perps | whole | one contract, each carrying its own multiplier |

`src/stocks/ibkr_connector.py, in size_increment` writes the same step per
market off the record's own security type, so `PAXG` records under commodities
and still steps at the crypto route's own fraction.

### The crypto market buy that cannot carry a unit count

Quoted whole from ibkr's own Cryptocurrency Trading page:

> "Please be aware that no other order types are available for Crypto orders."

| side | order types | time in force |
| --- | --- | --- |
| BUY | "LMT Order Using 'quantity' or 'totalQuantity' values." and "MKT Orders using 'cashQty' value." | LMT takes "DAY", "GTC", "IOC"; "MKT Orders only support 'IOC'." |
| SELL | "LMT Order Using 'quantity' or 'totalQuantity values." and "MKT orders using 'quantity' or 'totalQuantity' values." | the same two rules |

A crypto market buy names a cash amount and nothing else, and this platform
sizes a unit count, so `CITED_VENUE_ORDER_TYPES[("crypto", "ibkr")]` is
`ORDER_TYPES_LIMIT_ONLY` and
`src/trading/scrumming/sizing.py, in market_replaces_market_order` raises every
crypto market order onto the record's own tick.
`src/stocks/ibkr_connector.py, in published_time_in_force` names `IOC` on a
crypto market order, which is the only value the page allows there.

A crypto bot names its market as `BASE/QUOTE`, a crypto base against the dollar, and the venue keys every record by
contract id. The connector asks the search route for the base's contract whose
sections name `CRYPTO`. It then reads that contract's record and names it with
the symbol.

A stock bot names its market as a bare code, which is how the venue writes a
company. The connector asks the same route with `secType=STK`, the first value
of the route's own enum, and takes the first row whose sections name `STK`. The
route's own example answers `IBM` with its NYSE listing first. Driven with no
request sent: `XYZ` went out as `symbol=XYZ&secType=STK` and its record was
held.

Code: `src/stocks/ibkr_connector.py, in IbkrConnector.list_assets`; `src/stocks/ibkr_connector.py, in search_contract_id`; `src/stocks/ibkr_connector.py, in symbol_class`

### A defect this reading found in a shared function

`market_replaces_market_order` read the market's own declaration through
`venue_variant`, which answers one mechanic per market and tests four things
ahead of `MECHANIC_LIMIT_ONLY`. Spot gold found it: `CMDTY` is on ibkr's own
Limit Order product list and on no market one, so its record declares
`ORDER_TYPES_LIMIT_ONLY`, and at $4,100 an ounce
`MECHANIC_SMALLEST_ORDER_OVER_EXCESS` won first and a market order would have
gone to a venue that publishes none for it. The record's own declaration is now
read at that site directly.

Driven over 432 record shapes — four declarations, three sessions, two expiries,
two shape sets, three prices and three moments: **88 answers moved and every one
of them is a record declaring "limit only"** that one of three earlier mechanics
had claimed. Every mover went False to True, so no market lost a limit order it
already had. Controls: a record declaring "market and limit" never moves, a
record declaring nothing never moves, and a record carrying a corrupt
declaration never moves.

### The order types per sector

| Sector | the row | the venue's own source |
| --- | --- | --- |
| crypto | limit only | its Cryptocurrency Trading page's own per-side rule |
| stocks | market and limit | `STK` is on both its Market Order and Limit Order product lists |
| commodities | market and limit | `FUT` is on both lists; the `CMDTY` record itself declares limit only |
| forex | market and limit | `CASH` is on both lists |
| indices | market and limit | `FUT` is on both lists |
| futures_perps | market and limit | `FUT` is on both lists |

Its Market Order page lists "BOND, CFD, EFP, CASH, FUND, FUT, FOP, OPT, STK,
WAR" and its Limit Order page lists "BOND, CASH, CFD, CMDTY, FUT, FOP, OPT, STK,
WAR". `CMDTY` is on the second and not the first, which is the whole difference.

### The session, in the venue's own words

Interactive Brokers answers its own clients on its own Trading Outside Regular
Trading Hours page:

> "It is not possible to submit market orders outside of RTH, including a stop
> loss."

> "Only Day Limit orders are allowed in the US overnight trading session."

> "It depends on the product you are trading. Futures are available outside RTH.
> US stocks are not."

So `CITED_VENUE_SESSIONS` holds one ibkr row, `(stocks, ibkr)` as
`SESSION_US_EQUITY`, and the five other sectors hold none.
`src/stocks/ibkr_connector.py, in asset_session` writes the same word per market
off the record's own `isUS` field, so a market listed outside the US publishes no
session. Driven on one US equity at two hours of Thursday 2026-10-08: at 10:40 ET
the session reads regular, the unit rule is unchanged and the market order
stands; at 18:00 ET the session reads after hours, the unit rule is whole and the
market order becomes a limit at the record's own tick.

### The settlement delay, the first above zero

| Sector | days | the venue's own sentence |
| --- | --- | --- |
| stocks | 1 | "all US equities settle on a T+1 basis since May 2024" |
| forex | 2 | "Fast settlement, typically in T+2 (trade date plus two days)" |

`CITED_VENUE_SETTLEMENT` held one row before this, coinbase crypto at zero. Its
other four ibkr sectors hold no row, because no ibkr page read names a day count
for a futures contract, a spot-gold trade or a crypto trade.

### The four figures a broker could not answer

`src/stocks/broker_exchange.py, in BrokerExchange.get_my_trades` raised for every
broker, and alpaca settled three of four with the fee named as its own absence.
Interactive Brokers publishes all four.

| the figure | its own field | the route |
| --- | --- | --- |
| realised profit | `realizedPnl` | `GET /v1/api/portfolio/{accountId}/position/{conid}` |
| cost basis | `avgCost` and `avgPrice` | the same route |
| the unrealised figure | `unrealizedPnl`, and `upl` | the same route, and `GET /v1/api/iserver/account/pnl/partitioned` |
| the fee total | **`commission`** | `GET /v1/api/iserver/account/trades` |

`broker_trade` set `fee=0.0` on every record and its own docstring gave the
reason: a broker "names no fee on a fill". That is false of this venue, whose
execution record carries "Commissions incurred by the execution" among its 28
fields. `src/stocks/broker_exchange.py, in FILL_FEE_FIELD` is now read, and
`src/stocks/ibkr_connector.py, in fill_record` maps `commission` onto it. Driven
on the venue's own example execution: the fee reads 1.01 in dollars, and a record
naming no fee still reads 0.0 with an empty currency.

### The fill ledger — a window, not a walk

Alpaca caps a page at 100 and a short page read as the end. Schwab's cap was
never established. Interactive Brokers publishes neither a page nor a cap.

| the reading | the answer |
| --- | --- |
| route | `GET /v1/api/iserver/account/trades` |
| parameters it declares | **1**, `days` |
| its own ceiling | "up to a maximum of 7" |
| a page token, page size, cursor or offset | **0** of the 179 paths' parameters for this route |
| the response | a bare array of execution objects |

There is nothing to walk. `src/stocks/ibkr_connector.py, in list_fills` asks for
the days a caller's floor needs, capped at seven, and logs
`FILL_WINDOW_NOTE` so no reader takes a short answer for the whole history.
`POST /v1/api/pa/transactions` reaches further back, defaulting to 90 days, and
its own `conids` field "Only supports one contract id at a time", so it is a
per-market route and not a ledger.

### Eligibility — the widest account of the three brokers, and four states on one sector

| the rule | the venue's own sentence |
| --- | --- |
| the account | "IBKR accepts applications from citizens or residents of most countries except those of countries prohibited by the U.S. Office of Foreign Assets Control (OFAC)." |
| crypto | 103 eligible countries, opening with "United States" and holding Puerto Rico, Guam, American Samoa, Northern Mariana Islands and United States Virgin Islands |
| commodities | "US Gold is only available to legal residents of the United States. US Gold is not available to legal residents of Arizona, Montana, New Hampshire, and Rhode Island." |
| fund shares | "US Mutual Funds are only available to customers who are U.S. legal residents and have a U.S. address." |
| stocks, forex, indices, futures_perps | no state and no residency refusal on any page read |

Alpaca **requires** a US address in the 50 states or Puerto Rico. Schwab serves
US residents only and refuses New York, Louisiana, Ohio, Arizona and every US
territory across two sectors. Interactive Brokers requires no US residency for
the account, serves five US territories its crypto FAQ names, and refuses four
states on one sector alone.

Eight further crypto disqualifiers are its own words: an address in an
unsupported country, an account in IB-AU, IB-CAN, IB-IN, IB-JP or IB-SG, a tax
residence in an unsupported country, an identity document from one, "any
connection to China", an organisation owner in one, "US TINs starting with 9",
and a non-conforming US grantor trust. Crypto is also not offered in an IRA or a
UK ISA or SIPP.

The census, over all 13 ibkr pages read, counting ten state names across the
whole page rather than a window:

| page | state names | control, an invented state |
| --- | --- | --- |
| the US Spot Gold page | Arizona 1, Montana 1, New Hampshire 1, Rhode Island 1, New York 1 | 0 |
| the stocks page | New York 1 | 0 |
| the crypto page | New York 3 | 0 |
| the products page | New York 2 | 0 |
| the other 9 pages | none | 0 |

Positive control: the one page carrying a refusal gives all four of its states to
the same instrument. Every "New York" hit outside that page was read in its own
sentence and **none is a refusal** — each names the New York Stock Exchange or
the New York State Department of Financial Services.

### The ticker collision, and the dot that settles it

| code | the equity reading | the currency reading | which wins, and why |
| --- | --- | --- | --- |
| `NOK` | Nokia, a listed ADR | the Norwegian krone, 1 of ibkr's own 28 currency legs | **both, and the symbol says which.** A bare code is the equity; a pair is two codes joined by a dot |
| `SGD` | none | the Singapore dollar, the second leg of its own example, the dollar against the Singapore dollar | the currency |
| `AMD` | Advanced Micro Devices | the Armenian dram | the equity. `AMD` names 0 of the 28 legs |
| `COP` | ConocoPhillips | the Colombian peso | the equity. `COP` names 0 of the 28 legs |

`src/stocks/ibkr_connector.py, in currency_pair_symbol` takes the venue's own
symbology: a dot with a member of `CURRENCY_LEGS` on each side. Driven on seven
codes: `NOK`, `SGD`, `AMD`, `COP` and AMD dotted to the dollar each answer
False, and the dollar dotted to `NOK` and `NOK.SEK` each answer True, so a bare
`NOK` record reads stocks and the dollar-krone record reads forex. One base-keyed row is needed and it is not a
collision: `("ibkr", "PAXG")` records commodities, because the token is on ibkr's
own 20-token crypto table and redeems for gold.

### Indices reach an order as the contract, never as a CFD

| the reading | the answer |
| --- | --- |
| `IND` on its Market Order product list | absent |
| `IND` on its Limit Order product list | absent |
| `IND` in the nine-word order-status vocabulary | absent |
| `products-cfds.php` | 200, titled "Home \| Interactive Brokers LLC" |
| "CFD" in that page's body | **0** |
| control, its six other product pages | each answers its own title |

The US entity publishes no CFD product page while publishing six others, so the
index route is the index future. Its own futures page names the two index
families itself, Equity Indices and Volatility Indices.

### The futures families, and the sector each one reaches

ibkr's own futures page names eleven families. `src/stocks/ibkr_connector.py, in
FUTURES_FAMILY_SECTORS` maps eight of them.

| family | sector |
| --- | --- |
| Agriculture, Energy, Metals, Softs | commodities |
| Equity Indices, Volatility Indices | indices |
| Cryptocurrency | crypto |
| Currencies | forex |
| Fixed Income, Interest Rates | no sector this platform draws |
| E-mini and Micro E-mini Futures | a size family whose products repeat a product in another family |

The Cryptocurrency row above is overtaken, and the row is kept as written. A
contract on that family now records under futures_perps:
`src/stocks/ibkr_connector.py, in asset_sector` passes the family's sector
through `src/trading/ata_spm.py, in contract_class`.

**No perpetual.** The word names **0** of the 13 ibkr pages read, where
"futures" names 265, "currency" 137, "gold" 72 and "index" 24. So futures_perps
is dated contracts alone, which is what schwab reads too.

### Row 11 — the currency lot, settled by the venue the row names

Issue row 11 reads that only Interactive Brokers documents a currency security
type and "it sizes by the second currency's notional". The first half is right
and the second is the option, not the default. Quoted whole from its own
minimum-order FAQ:

> "Forex order quantity is by default defined in terms of units of the first
> currency of the pair. The concept of Forex lots does not apply at IBKR."

Its own FX Pairs page says the same twice: "Symbol: Specify the target currency.
For orders, this will dictate the quantity value." and "Currency: Specify the base
currency forex pair. This will dictate size with cash quantity trades." So
`quantity` is a unit count of the first currency and `cashQty` is the
alternative. The row's conclusion holds — `UNIT_RULES` needs no third member —
and the reason it gives needs replacing.

The 25,000 figure is a spread penalty and not a floor: "a minimum size of"
$25,000 "or equivalent, is imposed on all IdealPro orders. Orders below this size
are considered odd lots… Odd lot marketable limit orders will still be accepted."
So `MarketRules.min_amount` carries no ibkr forex row.

### Row 16 — two ids, one firm

| the reading | the answer |
| --- | --- |
| `www.ibkr.com` | 200, redirects to `www.interactivebrokers.com` |
| bytes each host serves | 240,678, the same page |
| `api.ibkr.com` | 200, the firm's own API host |
| control, an invented host | 000, no DNS record |
| files in `src/` naming `ibkr` | 2 |
| files in `src/` naming `interactivebrokers` | 1, on one line |
| sectors `venues_for_class` offers `ibkr` | 6 |
| sectors it offers `interactivebrokers` | 1 |

The firm's own short domain redirects onto its own long one, so neither name
reaches a second venue. `ibkr` is the id this unit builds on: it is the API
host's own name, it holds the `EXTRA_VENUE_CLASSES` row for five sectors, and it
keys every sizing row and every gate log. **Neither id is removed here.**
Removing an id reshapes the Exchanges tab, which is its own row, and the reading
now sits beside both in `src/gui/main_tabs/asset_class_surface.py`.

### The eight connections, driven

Driven with the home redirected and no venue contacted.

| # | the connection | the answer |
| --- | --- | --- |
| 1 | the id in the broker registry | `BROKER_CONNECTORS` holds `alpaca`, `ibkr`, `robinhood`, `schwab`; an invented id answers None |
| 2 | the venue offered under each sector | all six, and `broker_serves_sector` True on all six; an invented sector answers False |
| 3 | a credential form on the Exchanges tab | the form's set equals the offered set in all six sectors, difference 0 |
| 4 | a Start press builds a bot | `BrokerExchange(IbkrConnector())` answers `exchange_id` `ibkr` and a paper route |
| 5 | market rules recorded on connect | 9 records in, 9 rows written, 8 sectors read back, the ninth a `BOND` naming none |
| 6 | the order shape | 8 bodies composed; two controls raise `ValueError` |
| 7 | a built variant selects | all 8 sector-bearing markets hold a built variant |
| 8 | gate decisions log under the venue | `trade/gate/ibkr/<sector>/gate.log` for all six |

The order bodies, read off the composition with nothing sent:

```
crypto  market buy   {"conid":479624278,"orderType":"MKT","side":"BUY","tif":"IOC","quantity":2.0,"secType":"CRYPTO"}
crypto  limit buy    {"conid":479624278,"orderType":"LMT","side":"BUY","tif":"DAY","quantity":2.0,"secType":"CRYPTO","price":100000.0}
AAPL  market buy   {"conid":265598,"orderType":"MKT","side":"BUY","tif":"DAY","quantity":2.0,"secType":"STK"}
USGOLD limit buy   {"conid":69067924,"orderType":"LMT","side":"BUY","tif":"DAY","quantity":2.0,"secType":"CMDTY","price":4100.0,"manualIndicator":false}
dollar.SGD market buy {"conid":37928772,"orderType":"MKT","side":"BUY","tif":"DAY","quantity":2.0,"secType":"CASH"}
ES    market buy   {"conid":495512563,"orderType":"MKT","side":"BUY","tif":"DAY","quantity":2.0,"secType":"FUT","manualIndicator":false}
```

The variant each market selects, driven at $100 a unit:

| market | sector | variant | mechanic |
| --- | --- | --- | --- |
| a crypto base | crypto | Crypto Scrumming | the venue declares no market order |
| PAXG | commodities | Commodity Scrumming | the venue declares no market order |
| AAPL | stocks | Whole Unit Scrumming | the venue's smallest order costs more than the excess |
| USGOLD | commodities | Whole Unit Scrumming | the venue's smallest order costs more than the excess |
| the dollar against the Singapore dollar | forex | Forex Scrumming | no order-formatting difference |
| ES | indices | Index Scrumming | the venue expires this market on a date |
| GC | commodities | Commodity Scrumming | the venue expires this market on a date |

### The arithmetic, offered minus actionable

```
sector          offered  Add form  order_types  unit rule   difference
crypto               22        22  limit only   fractional           0
stocks               21        21  market+limit whole                0
commodities          20        20  market+limit whole                0
forex                13        13  market+limit whole*               0
indices              19        19  market+limit whole                0
futures_perps        17        17  market+limit whole                0
```

`order_types_for` answered None for all six ibkr sectors before this entry and
answers a cited row for all six now. `unit_rule` answered None for all six and
answers a rule for all six. The forex row reads fractional, and the asterisk
marks the one sector whose step the venue publishes nowhere, so the record
carries no step and the cited row governs.

### What the Interactive Brokers reading cannot show

No credential was used and no account was registered, so nothing above proves
this venue accepts an order from this program. The order **body** is published
and was read; the **market list** was not, because every `/v1/api/` route answers
401 without a token. So the product counts above come from ibkr's own retail
pages and its own FAQ service, not from its API, and
`IbkrConnector.list_assets` reads `GET /trsrv/secdef` for the contracts the
operator's own bots name rather than guessing a universe. Two sectors need a
trading permission the operator requests once in Client Portal: Cryptocurrencies,
whose "final approval will be determined by Cryptocurrency Service Providers",
and Metals with the "United States" box checked. The positive control for every
census above is that the same reading finds the doors that do exist: 179 paths,
one order route, nine required and optional order fields, 20 crypto tokens, 28
currency legs and eleven futures families, where an invented word finds 0.

### Overtaken sentences the Interactive Brokers reading replaces

OVERTAKEN, quoted whole:

> ```
> "| Interactive Brokers | **no** | **no** | a quantity order rounds down to
> whole shares, and no connector exists |"
> ```

True today: a connector exists. `src/stocks/ibkr_connector.py, in IbkrConnector`
answers `BrokerBase` and `BROKER_CONNECTORS` holds the `ibkr` id, so a Start
press on any of its six sectors builds it through `BrokerExchange`. The
whole-shares half of the sentence is right and the venue's own API page now says
so in words: "Interacive Brokers APIs do not support fractional or cash quantity
trading with exception to Cryptocurrencies and Forex trading."

OVERTAKEN, quoted whole:

> ```
> "| Interactive Brokers | yes | no | a quantity order rounds down to whole
> shares, and a fraction is reached only by naming a cash amount. Interactive
> Brokers TWS API documentation, read 2026-09-24 |"
> ```

True today: a fraction is reached by naming a cash amount on a crypto or a
currency market and on nothing else. The same sentence of its own API page
refuses both the fraction and the cash amount everywhere else, and its own
Fractional Trading page lists the six platforms a fraction is reached from —
Trader Workstation, IBKR Mobile on four devices, and Client Portal — with the
API among none of them.

OVERTAKEN, quoted whole:

> ```
> "| Interactive Brokers, Schwab, tastytrade, E\*TRADE, Webull, TD Ameritrade,
> Fidelity | stocks | no | no module names any of the seven |"
> ```

True today: a module names two of the seven. `src/stocks/ibkr_connector.py` and
`src/stocks/schwab_connector.py` each hold a `BrokerBase` subclass, and
`BROKER_CONNECTORS` keys `alpaca`, `ibkr`, `robinhood` and `schwab`. The other
five are unchanged.

OVERTAKEN, quoted whole:

> ```
> "| Interactive Brokers | equities, funds, futures and 100 or more currency
> pairs | yes, US broker | a TWS session, shape not stated by the pages read |
> `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; Interactive Brokers TWS API
> documentation, read 2026-09-24 |"
> ```

True today: the shape is stated, and it is a REST order and not a TWS session.
The venue's own OpenAPI document publishes `POST
/v1/api/iserver/account/{accountId}/orders` with the five fields its schema
marks required — `conid`, `orderType`, `quantity`, `side`, `tif` — on a
credential-free route of 939,918 bytes.

OVERTAKEN, quoted whole:

> ```
> "| Interactive Brokers | a share or contract quantity | not stated by the
> pages read; a minimum price increment is published per contract | not stated
> by the pages read; an oversized order is refused with error 201 | Interactive
> Brokers TWS API order limitations and minimum increment pages, read 2026-09-24
> |"
> ```

True today: the minimum order size is stated, and it is none. Quoted whole from
its own minimum-order FAQ: "Nearly every product offered by IBKR has NO minimum
order size. You can place trades with an order size as low as 1 share, 1
contract, 1 unit of currency." Three exceptions follow in the same answer, and
one of them is forex: "Forex order quantity is by default defined in terms of
units of the first currency of the pair. The concept of Forex lots does not
apply at IBKR." The price increment half is unchanged, and the venue's own
contract record publishes it as `incrementRules`.

### A count this unit stated without counting

OVERTAKEN, quoted whole:

> "| crypto | 103 eligible countries, opening with "United States" and holding
> Puerto Rico, Guam, American Samoa, Northern Mariana Islands and United States
> Virgin Islands |"

True today: the list holds **106** rows, not 103. The six names above are each
on it, and the figure 103 was written from an estimate rather than from a count
of the answer `POST /tws.proxy/faq/content` returns for `question_id` 182858938.
Counted since, by splitting that answer at its own sentence "Even if a client
resides in one of the above listed countries" and counting the bullet rows above
it: 106. Every other reading on this page about that clause stands — the United
States is the first row, five US territories are on it, eight disqualifiers
follow it, and no state is excluded.

## tastytrade, read from its own hosts on 2026-10-11

The fourth broker, and the second whose order body this program composes. Every
reading below is from tastytrade's own hosts, its own 16 OpenAPI documents, its
own agent-docs corpus and its own product pages. No credential was sent, no
order was placed, previewed, priced, dry-run, amended or cancelled, and no
developer account or OAuth application was registered.

### The spec is published, in sixteen pieces

`developer.tastytrade.com/openapi/<area>.json` serves **16 OpenAPI 3.1.0
documents, 1,372,922 bytes over 84 paths**, every one on a credential-free
route, and an invented area name answers 404 at 558 bytes. Beside them sit
`llms-full.txt` at 1,046,135 bytes and a Postman collection at 89,904 bytes.
Schwab serves its order spec to a signed-in developer alone and
`SchwabConnector.place_order` raises; tastytrade publishes every field, so
`src/stocks/tastytrade_connector.py, in order_body` composes a real ticket.

Two of its hosts carry no path information and both have a replacement.
`api.tastyworks.com/instruments/…` answers the same 401 at the same 83 bytes for
`cryptocurrencies` and for `invented-zzzqqq`, so no route census is possible
there and the OpenAPI documents name the routes instead. `support.tastytrade.com`
serves one JavaScript shell of 739,255 bytes, byte-identical for a real article
id and an invented one, with only the status differing; the detours searched and
shut are `/support/solutions/articles/…` at 401, `/api/v2/solutions/articles/…`
at 401, `tastyworks.freshdesk.com` at 404, `/s/article/<name>` at 404,
`/webruntime/api/…` at 401, and the Aura endpoint answering a 1,452-byte
redirect page.

Two of its routes answer live data with no credential at all.
`GET /symbols/search/{symbol}` returns real instrument records carrying
`instrument-type`, `price-increments`, `trading-hours` and a futures product's
dated `contract-codes`, and an invented symbol returns an empty `items` array.
`GET /market-time/equities/sessions/current` and its futures siblings return the
venue's own session hours, and an invented path under `/market-time/` answers
404 at 13 bytes.

### The order route, and the six fields it requires

One route serves every sector: `POST /accounts/{account_number}/orders`,
`operationId` `postAccountsAccountNumberOrders`, summary "Submit Order". Three
fields are required on the order and three on each leg.

| field | where | the schema's own words |
| --- | --- | --- |
| `order-type` | order, required | `Limit`, `Market`, `Marketable Limit`, `Notional Market`, `Stop`, `Stop Limit` |
| `time-in-force` | order, required | `Day`, `Ext`, `Ext Overnight`, `GTC`, `GTC Ext`, `GTC Ext Overnight`, `GTD`, `IOC` |
| `legs` | order, required | an array of leg objects |
| `action` | leg, required | `Buy`, `Sell`, `Buy to Open`, `Sell to Close`, and three more |
| `instrument-type` | leg, required | eight words, listed below |
| `symbol` | leg, required | the venue's own symbology |
| `quantity` | leg | "Required for all orders but notional market" |
| `price` with `price-effect` | order | a magnitude and a direction, `Credit` or `Debit` |
| `automated-source` | order | "If the order was placed from an automated source" |

**Every figure is a decimal string, not a number.** The schema says so on each
one: "Decimal value serialized as a JSON string (e.g. \"150.25\")". Interactive
Brokers declares its `quantity` as `type: number`; this one declares
`type: string, format: decimal`, so `src/stocks/tastytrade_connector.py, in
decimal_text` writes a plain decimal and a crypto step of 1e-08 reaches the
venue as `0.00000001` and never in exponent form.

**`automated-source` is `manualIndicator` read the other way round.** Interactive
Brokers' flag reads False to mean an automated order and tastytrade's reads True,
and this platform transmits with no human intervention, so
`src/stocks/tastytrade_connector.py, in AUTOMATED_SOURCE` is True on every order.

**`price-effect` is a field no venue in this manual has had before.** A price on
this venue is a magnitude and its direction is a separate enum word, so a buy
limit carries `Debit` and a sell limit carries `Credit`.

### Two instrument vocabularies, and the difference is a sector

`instrument-type` appears twice in the same document with two different widths.

| the enum | words | sites |
| --- | --- | --- |
| an order leg | 8: `Cryptocurrency`, `Equity`, `Equity Option`, `Event Contract`, `Fixed Income Security`, `Future`, `Future Option`, `Liquidity Pool` | 7 |
| an order condition | 14: the eight above plus `Bond`, `Currency Pair`, `Equity Offering`, `Index`, `Unknown`, `Warrant` | 16 |

The six in the wide list and not the narrow one can trigger a condition and
cannot be an order leg. The venue says the same in prose on its own Instruments
& Symbology page: "An **instrument** is any single tradeable security at
tastytrade: an equity, equity option, future, future option, or
cryptocurrency." And its route census says it a third time: over all 84 paths,
the names holding `currency-pair` number **0** and `index` **0**, where
`instrument` names 22, `order` 12 and `quote` 3.

Its own live data names five types, read over 52 prefix queries and 791 records:
Equity 494, Future 296, Cryptocurrency 1, and `Index` and `Currency Pair` on an
exact symbol — `SPX`, `VIX`, `NDX`, `RUT`, `XSP` and `DJX` all read `Index`, and
six currency pairs, four of them on the dollar with `SGD/JPY` and `EUR/GBP`, all
read `Currency Pair`. So those two types are real markets that take no order, and
`src/stocks/tastytrade_connector.py, in tradable_market` keeps them out of the
recording while `in order_body` raises on a leg naming one.

### The nine futures families, and the 68 product codes

tastytrade's own Available Futures Products page names nine families and 68
product codes, and **68 of 68 answer live** on its own credential-free
`/symbols/search/` route as `instrument-type` `Future`, each with its own
`price-increments` and a list of dated `contract-codes`. Two invented codes
answer nothing.

| the venue's own family | contracts | sector |
| --- | --- | --- |
| Equity Index | 12 | indices |
| Volatility | 2 | indices |
| Foreign Currency | 11 | forex |
| Energy | 9 | commodities |
| Metals | 10 | commodities |
| Agriculture | 6 | commodities |
| Livestock | 2 | commodities |
| Cryptocurrency | 5 | crypto |
| Interest Rate | 11 | no family sector; each records under futures_perps |

12 + 2 + 11 + 9 + 10 + 6 + 2 + 5 + 11 = **68**. Per sector: commodities 27,
indices 14, forex 11, crypto 5, and 11 whose family names no sector this
platform draws. `src/stocks/tastytrade_connector.py, in FUTURES_PRODUCT_SECTORS`
holds the 57 codes whose family names one, and
`in MARKET_SECTOR_SECTORS` reads the record's own `market-sector` field ahead of
them.

The Cryptocurrency row and the crypto count above are overtaken, and both are
kept as written. Those five contracts now record under futures_perps:
`src/stocks/tastytrade_connector.py, in futures_sector` passes each answer
through `src/trading/ata_spm.py, in contract_class`.

**No perpetual.** The word names **0** of the 29 venue files read, where
"futures" names 725, "currency" 327, "crypto" 325 and "fractional" 55, and an
invented word names 0. The baseline control is the venue's own 404 page, which
carries "futures" 11 from its site navigation alone.

### An equity order carries whole shares

Quoted whole:

> "tastytrade does not carry a fractional quantity for automated trading."

True today for a quantity order. The Orders page, read 2026-12-24, gives a leg's
quantity as "Whole number, or decimal for crypto". A fraction of a share comes
only through a `Notional Market` order, which names a dollar value, and this
platform sizes a count of shares. So every equity takes a whole-share step,
whatever its own `is-fractional-quantity-eligible` reads, and a market whose
share costs more than the excess trades under Whole Unit Scrumming. Driven
through the order path with no request sent: a 3.5-share order went out as 3
shares, and the $500 market read Whole Unit Scrumming.

Code: `src/stocks/tastytrade_connector.py, in size_increment`

OVERTAKEN, quoted whole:

> ```
> "| tastytrade | **no** | **no** | no fractional quantity for automated trading, and no connector exists |"
> ```

True today: a connector exists.
`src/stocks/tastytrade_connector.py, in TastytradeConnector` answers `BrokerBase`
and `src/stocks/alpaca_connector.py, in BROKER_CONNECTORS` holds its id, so
`broker_connector_class` answers it and a Start press builds it through
`BrokerExchange`. The fractional half stands, as above.

OVERTAKEN, quoted whole:

> "Schwab, tastytrade and E\*TRADE take the whole-share order that shape
> produces."

True today for tastytrade: it takes a whole-share order for every equity, as
above. The cash amount that sentence describes is a separate order type on this
venue — `Notional Market`, with `value` and `value-effect` — and it is the only
route to a fraction.

### A price on the equity's own tick

The venue's Instruments schema, read 2026-12-24, describes an equity's
`tick-sizes` as "Tick sizes for the equity. Each entry gives a tick value and,
when the tick applies only below a price level, a threshold." The row with no
threshold sets the price step, and each row with one adds a lower step below its
threshold. On the schema's own example, a price under $1.00 steps by 0.0001 and
every other price by 0.01. Driven through the order path: 20.123456 went out as
20.12 and 500.123456 as 500.12.

Code: `src/stocks/tastytrade_connector.py, in tick_rows`; `src/stocks/tastytrade_connector.py, in tier_rule`

### The sectors, and the one the screen was missing

OVERTAKEN, quoted whole:

> "| tastytrade | crypto, stocks, commodities, indices, futures_perps |"

True today: five sectors. **Forex** is added, and crypto is not offered,
because its own Orders page reads "Cryptocurrency trading is currently disabled
through the API." `EXTRA_VENUE_CLASSES` carries four of them and stocks arrives
from `EQUITY_VENUES`.

Code: `src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES`; `src/stocks/tastytrade_connector.py, in TastytradeConnector.SECTORS_SERVED`

Forex is the sector the screen missed: beside the 11 Foreign Currency contracts the venue's own data names a
`Currency Pair` instrument type and six of six probed pairs answer it.

Spot forex is a different firm and takes no order here. Quoted whole from its own
forex pages: "Forex trading offered by **tastyfx LLC** ("tastyfx"), an affiliate
company of tastytrade, Inc. ("tastytrade"). Both companies are under common
control through IG US Holdings, Inc. **tastytrade and tastyfx are separate legal
entities, have separate businesses and are not responsible for each other's
products, services, or policies.**" And tastytrade's own role on that page: it
"is engaged in the business of **introducing** customer foreign exchange
("Forex," or "FX") accounts to tastyfx, LLC ("tastyfx"), a CFTC-registered
retail foreign exchange dealer". So the sector's order is the currency future,
and the 11 contracts take the one order route every other futures market takes.

Indices reaches an order the same way, through the index future. Its own
`/learn/trading-products/other-products/indices/` page is titled "Indices
Trading: Trade Index Options & Futures", and the index itself is an `Index`
record, which no order leg holds. The control is the same route on `GLD`, the
SPDR Gold Shares ETF, which answers `Equity` with `etf` true: a fund share is an
order leg and an index is not.

### The crypto sector, read whole

Its own Available Cryptocurrencies page names **26 coins**, each against the
dollar and traded "through Zero Hash". **26 of 26 answer live** as `Cryptocurrency`, and two
invented coins answer nothing.

The four tokens it names for funding are not markets. It accepts four dollar
stablecoins "when funding an individual crypto-enabled account", and **0 of the
4** answer as a market against the dollar. So
`src/trading/scrumming/sizing.py, in CITED_VENUE_BASE_SECTORS` gains no row for
them, and `PAXG` and `XAUT` name 0 of the 26, so no gold-token row either.

The session and the settlement are both on its own crypto page. "Since
cryptocurrencies trade **24/7/365** and do not take a break like stock, options,
and futures, settlement times will vary depending on the day that a position is
closed. Trades closed before anytime on Sunday and those closed before 12am CT
Monday thru Wednesday will settle **T+2**. Trades placed before 12am CT Thursday
and Friday will settle **T+4**. Trades closed on Saturday (at any time) will
settle **T+3**." `CITED_VENUE_SETTLEMENT` holds one float per pair, so the row is
the longest of the three, 4.0: a shorter figure would let a Thursday sale fund a
buy the venue has not funded.

The fee is a rate. Its own pricing table charges **0.75%** per total purchase to
open or to close on its two largest coins, and "All other cryptocurrencies **1%**".

### The session, and the door a time in force opens

`GET /market-time/equities/sessions/current` answers without a credential and
publishes the equity hours.

| the venue's own field | UTC | Eastern |
| --- | --- | --- |
| `start-at` | 12:15 | 08:15, the pre-market open |
| `open-at` | 13:30 | 09:30, the regular open |
| `close-at` | 20:00 | 16:00, the regular close |
| `close-at-ext` | 00:00 next day | 20:00, the extended close |

That is `SESSION_US_EQUITY` exactly, and
`src/trading/scrumming/sizing.py, in CITED_VENUE_SESSIONS` carries the row.
**The extended window is reached by a time in force, not by an order type.** The
`tif` enum holds `Ext`, `Ext Overnight`, `GTC Ext` and `GTC Ext Overnight` beside
`Day` and `GTC`, and `Equity.overnight-trading-permitted` flags the overnight
door per equity. `src/stocks/broker_exchange.py, in BROKER_ORDER_TYPES` sends
`Day` on a market order and `GTC` on a limit order, and neither is an `Ext` word,
so an order this platform composes works inside the regular session alone.

Its own stocks page does publish the wider door — "**24/5 TRADING. $0
COMMISSIONS.** Get around-the-clock access to hedge and speculate" — and naming
that as this platform's session would claim hours its own order cannot use.

**Nothing on the venue's own pages restricts an order type outside hours.** Its
`/learn/markets/industry/extended-hours-trading/` page says "**Most** brokerage
firms accept only limit orders during extended hours", a statement about firms
and not about tastytrade, so that restriction is **not established** and this
manual claims none. Schwab publishes its own restriction in prose and Interactive
Brokers in a staff answer; this venue publishes a field instead.

The futures sessions name neither declared word: `open-at` 22:00 UTC and
`close-at` 21:00 UTC, so the four futures sectors hold no session row and the
recorded step governs.

### The four blank figures, and the fourth refused in writing

| the figure | tastytrade's own field | the route |
| --- | --- | --- |
| realised profit | `realized-today`, `realized-day-gain` | `GET /accounts/{account_number}/positions` |
| cost basis | `average-open-price` | the same positions route |
| the fee total | a route of its own | `GET /accounts/{account_number}/transactions/total-fees` |
| the unrealised figure | **none** | — |

Quoted whole from its own Positions & Balances page: "**The API does not return a
live profit/loss figure.** You compute it using **mark** (current value of one
unit) against a cost basis". `src/stocks/tastytrade_connector.py, in
TastytradeConnector._position` computes it from the venue's own `mark` against
its own `average-open-price`, the arithmetic that page gives.

**The fee is six fields, not one.** `Transaction` publishes `commission`,
`clearing-fees`, `regulatory-fees`, `proprietary-index-option-fees`,
`currency-conversion-fees` and `other-charge`, each paired with its own `-effect`
enum of `Credit`, `Debit` or `None`, plus `is-estimated-fee`, "Whether the fees
on this transaction are estimated rather than final".
`src/stocks/tastytrade_connector.py, in fee_total` sums them with each effect
applied, and `in fill_record` writes the sum onto the one name
`src/stocks/broker_exchange.py, in broker_trade` reads.

And it publishes an unsettled figure directly:
`AccountBalance.unsettled-cryptocurrency-fiat-amount` with its own `-effect`,
beside `total-settle-balance`, `cash-settle-balance` and `margin-settle-balance`.

### The paged ledger, with the total published

| the route | `per-page` default | `per-page` maximum |
| --- | --- | --- |
| `/accounts/{n}/transactions` | 250 | 2000 |
| `/accounts/{n}/balance-snapshots` | 250 | 2000 |
| `/accounts/{n}/orders` | **10** | 200 |
| `/accounts/{n}/orders/live` | 100 | 200 |
| `/customers/{id}/orders` | **10** | 200 |
| `/instruments/equities` | 1000 | 1000 |
| `/instruments/equities/active` | 1000 | 5000 |
| `/instruments/futures` | 1000 | 1000 |
| `/instruments/future-products` | 1000 | 1000 |
| `/accounts/{n}/positions` | no page parameter | one answer |
| `/instruments/cryptocurrencies` | no page parameter | one answer |
| `/instruments/quantity-decimal-precisions` | no parameter at all | one answer |

**A short page cannot lie here, because the venue publishes `total-pages`.** Its
own pagination guide states the stop condition word for word: "you are on the
last page when `page-offset + 1 >= pagination.total-pages`". It also states the
rate discipline — "**Keep `per-page` modest and page steadily rather than
hammering the endpoint** — a burst of rapid requests can earn an HTTP 429" — and
its own example asks `per-page=250`, so
`src/stocks/tastytrade_connector.py, in TastytradeConnector.list_fills` asks the
venue's own default and stops on the venue's own total.

**The open-orders default is 10**, which is the alpaca page defect in a new
shape: a reader taking the default reads ten orders and reads a fleet's book as
ten rows. `src/stocks/tastytrade_connector.py, in ORDER_PAGE_SIZE` asks the
published maximum of 200 instead.

### Eligibility, with no state named anywhere

OVERTAKEN, quoted whole:

> ```
> "| tastytrade | equities, options, futures and crypto, through one API | yes, US broker | not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; tastytrade API documentation, read 2026-09-24 |"
> ```

True today: the credential is a two-field OAuth pair and the venue requires no US
person. Quoted whole from its own International Accounts page: "**International
customers are welcome to open individual margin, individual cash, and joint
accounts with tastytrade.** We do not support international entity accounts at
this time." Alpaca requires a US address in the 50 states or Puerto Rico, Schwab
serves US residents only and refuses four states by product, Interactive Brokers
refuses no US person and names four states for US Gold, and tastytrade requires
neither and names none.

The credential is the OAuth2 pair its own authentication page names: a grant's
**refresh token**, which "do not expire", and the application's **client
secret**, exchanged at `POST /oauth/token` for an access token "valid for 15
minutes". Every request must carry a `User-Agent` in `product/version` form or
the venue answers 401 with an HTML body even on a valid token.

The state census ran over the whole of each of the 29 venue files and not a window.
"New York" names 21 of them and every one of its 24 hits is the Zero Hash
licensing disclosure in the shared footer — "licensed to engage in Virtual
Currency Business Activity by the New York State Department of Financial
Services" — which appears on the venue's own 404 page too. "Louisiana", "Ohio",
"Arizona", "Montana", "New Hampshire", "Rhode Island", "Puerto Rico", "50
states" and "not available to residents" each name **0** of the 29, and so does
an invented state name. Positive control: the same instrument over the same
whole-page window on Charles Schwab's own forex page finds "Ohio" 1, "Arizona" 1
and "not available to residents" 1, and the invented state name 0.

Two permissions are per product and each is a permission rather than a refusal.
Quoted whole from its own Trading Permissions page: "To trade futures on
tastytrade, you must have "**The Works**"", its most comprehensive margin
approval; and "Cryptocurrency trading is **currently available exclusively for
individual accounts**. To start trading cryptocurrencies, simply log in to your
account and enable cryptocurrency trading."

### The ticker collision, settled by the venue's own symbology

| code | the equity reading | the currency reading | which wins, and why |
| --- | --- | --- | --- |
| `NOK` | "Nokia Corporation Sponsored American Depositary Shares", XNYS, `Equity` | the Norwegian krone, a leg of its dollar pair and `NOK/SEK` | both, and the symbol says which |
| `SGD` | none — the exact code answers no record | the Singapore dollar, a leg of `SGD/JPY`, "SGD/JPY Spot Forex Pair" | the currency, and only as a leg |
| `AMD` | "Advanced Micro Devices, Inc. - Common Stock", XNAS, `Equity` | the Armenian dram | the equity; `AMD` legs 0 of its own pairs |
| `COP` | "ConocoPhillips Common Stock", XNYS, `Equity` | the Colombian peso | the equity; `COP` legs 0 of its own pairs |

tastytrade writes a currency market as two codes joined by a slash, a crypto
market the same way with the dollar as its quote, a futures contract with a leading slash,
and an equity as a bare code. So
`src/trading/scrumming/sizing.py, in CITED_VENUE_MARKET_SECTORS` needs **0**
tastytrade rows, and `src/exchange/market_inspector_fetcher.py, in
STABLECOIN_DENYLIST` touches nothing here: its 30 codes name 0 of the venue's 26
crypto codes and 0 of its 57 sector-bearing futures product codes, where the
control `SGD` is in the set.

### Where the answer is nothing

- **`CITED_CASH_MARKET_BUY`** gains **0** rows. The venue does publish a cash amount, as an order type of its own rather than as a rule: `Notional Market` with `value` and `value-effect`, and `legs[].quantity` "Required for all orders but notional market". The unit count is the default on all six types.
- **`CITED_VENUE_MARKET_SECTORS`** and **`CITED_VENUE_BASE_SECTORS`** gain **0** rows each, for the symbology reason above.
- **a stocks settlement row** gains **0**. Nothing on the 20 tastytrade.com pages read names an equity settlement period.
- **a candle route** — **0** of the 84 published paths holds `candle`, `bar` or `ohlc`. The 3 holding `histor` are `/accounts/{n}/net-liq/history` and two `/market-metrics/historic-corporate-events/` routes, and none is a bar route; the control is `quote`, which names 3. The venue's candles are Candle events on its DXLink streamer — "you supply a period and type in the symbol (for example `AAPL{=5m}`) plus a `fromTime` Unix-epoch timestamp" — behind `GET /api-quote-tokens` and capped at **100** Candle subscriptions a session, which is a WebSocket this connector does not open.
- **a REST quote without a funded account** — `/market-data/by-type` states its own gate: "The combined number of symbols across all type parameters is capped at **100** per request… **Available to funded account holders only; no delayed quotes are served over REST.**"
- **options, bonds, prediction markets, warrants and liquidity pools** map to no sector this platform draws. tastytrade is an options-first firm — its own pages list 5 futures-option families and 6 option-chain routes — and this connector records neither option type.
- **an idempotency key** — the venue states its own absence: "tastytrade has **no idempotency-key header and does NOT deduplicate retried submissions**". `external-identifier` is the correlation handle, and `src/stocks/broker_exchange.py, in BrokerExchange.place_order` hands it the platform's `client_order_id`, so a retry carries the id of the send it repeats.

### The paper route, and what it is

`HAS_PAPER_ROUTE` is True and the route is `api.cert.tastyworks.com`, "a full
copy of the tastytrade API backed by simulated money" where "Orders placed in the
sandbox **never reach a real market**". Its own page states the cost: "**Fill
behaviour is derived from the order type and price**, and nothing else" — a
market order "Always fills, at a price of **$1**", a limit under $3 fills, a
limit at $3 or above "Goes `Live` and never fills" — and "**Market data is not
served.** `/market-data` and `/market-metrics` return HTTP 502 on every route".
That host answered 502 on this unit's own probe. A client registered in one
environment does not work in the other.

### The verdict, per sector

| sector | verdict | the cost |
| --- | --- | --- |
| crypto | no | its own Orders page reads "Cryptocurrency trading is currently disabled through the API." |
| stocks | yes | — |
| commodities | yes-if | futures needs "The Works" |
| forex | yes-if | futures needs "The Works"; the spot door is a different firm |
| indices | yes | the index future, not the index |
| futures_perps | yes-if | futures needs "The Works" |

The arithmetic, offered against actionable, driven with the home redirected and
no venue contacted: crypto 22 offered and 22 on the Add form, stocks 21 and 21,
commodities 20 and 20, forex 14 and 14, indices 19 and 19, futures_perps 17 and
17, a difference of **0** in all six.
`src/gui/main_tabs/settings_dialog_surface.py, in exchange_status_rows` iterates
`venues_for_class` itself, so the form cannot differ from the offer.
`broker_serves_sector("tastytrade", …)` answers True on the five sectors it
serves and False on crypto, and the connector composes no order on a
cryptocurrency leg.

Code: `src/stocks/alpaca_connector.py, in broker_serves_sector`; `src/stocks/tastytrade_connector.py, in ORDER_LEG_INSTRUMENT_TYPES`

## Webull, read from its own hosts on 2026-10-11

Webull is the fifth broker wired sector by sector and the first whose fractional
rule has a ceiling. All six sectors reach an order through one route, and forex
is the sector the screen did not offer.

### What this page said before, and what is true now

OVERTAKEN, quoted whole:

> | Webull | equities | yes, US broker | not stated by the pages read | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES`; the fractional-support table TradersPost publishes for the brokers it connects, read 2026-09-24 |

True today: Webull publishes its own OpenAPI documentation at
`developer.webull.com/apis/`, credential-free, and
`developer.webull.com/apis/llms.txt` indexes **223** entries each with a `.md`
twin. The credential is an App Key and an App Secret, applied for as an
individual, with an optional second factor verified in the Webull app. The
products are five, in the venue's own words: "We support stocks, options,
futures, crypto, and event contracts."

OVERTAKEN, quoted whole:

> | webull | crypto, stocks, commodities, indices, futures_perps |

True today: **crypto, stocks, commodities, forex, indices, futures_perps** —
all six. `EXTRA_VENUE_CLASSES` gains `forex`, and the sector is named on the
venue's own futures page, in its own product navigation: "Nano Futures Micro
Futures Equity Index Futures **FX Futures** Metals Futures Energy Futures
Interest Rates Futures Agricultural Futures CME Crypto Futures CDE Crypto
Futures". Its own Trading API page names seven asset classes: "indices, interest
rates, currencies, agriculture, metals, energies, and crypto."

OVERTAKEN, quoted whole:

> | Webull | a share quantity | two decimal places of a share | not stated by the pages read | the fractional-support table TradersPost publishes for the brokers it connects, read 2026-09-24 |

True today: a share quantity, **one whole share**, and the fraction exists only
below one share. Quoted whole from the venue's own Stock Trading page: "Only
`MARKET` orders are supported for fractional trading. The quantity must be
between 0 (exclusive) and 1 (inclusive), and the order value must be at least
$5." Its own `total_cash_amount` field closes the other entry shape: "Amount
must be less than the price of 1 share." Its own instrument profile carries
`fractionable` per equity, so the eligibility is per security and the ceiling is
venue-wide.

OVERTAKEN, quoted whole:

> | Webull | yes | yes | two decimal places on a share quantity, which is finer than one dollar on any share this fleet holds. The fractional-support table TradersPost publishes, read 2026-09-24 |

True today: an excess under one share cannot be sold, because a scrum of 1.57
shares cannot be sent as 1.57. `CITED_UNIT_RULES` carries
`(stocks, webull): WHOLE_UNITS`, and the recorded step is one share.

OVERTAKEN, quoted whole:

> | Webull | yes | **no** | nothing constructs a connector for it, and none exists |

True today: `src/stocks/webull_connector.py, in WebullConnector` is the
connector, `src/stocks/alpaca_connector.py, in BROKER_CONNECTORS` registers it
under `webull`, and `src/gui/main_window.py, in _connect_broker_for_bot` builds
it on a Start press.

OVERTAKEN, quoted whole:

> | Interactive Brokers, Schwab, tastytrade, E\*TRADE, Webull, TD Ameritrade, Fidelity | stocks | no | no module names any of the seven |

True today: four of the seven now have a module — Interactive Brokers, Schwab,
tastytrade and Webull. E\*TRADE, TD Ameritrade and Fidelity still have none.

### The fractional rule, which has now inverted five times

| broker | the grain | the answer |
| --- | --- | --- |
| Alpaca | venue-wide | fractional, nine decimal places |
| Schwab | venue-wide | fractional in the app, and the Trader API places none |
| Interactive Brokers | venue-wide, with two exceptions | the APIs place none except crypto and forex |
| tastytrade | per equity | a millionth of a share on Apple, one share on Nokia |
| Webull | per equity, with a ceiling | eligible per symbol, **capped at one share**, `MARKET` only, $5 minimum |

Carrying any of the first four onto Webull would have cost a refused order on
every scrum above one share.

### The eight connections, Webull

| # | the connection | the symbol |
| --- | --- | --- |
| 1 | registered | `src/stocks/alpaca_connector.py, in BROKER_CONNECTORS` |
| 2 | offered per sector | `src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES` |
| 3 | credential form | `src/gui/settings_dialog.py, in _create_exchange_tab`, narrowing `known_venues` |
| 4 | Start builds a bot | `src/gui/main_window.py, in _connect_broker_for_bot` |
| 5 | market rules recorded | `src/stocks/broker_base.py, in record_markets` |
| 6 | order shape | `src/stocks/webull_connector.py, in order_body` |
| 7 | a built variant selects | `src/trading/scrumming/sizing.py, in VARIANTS_BUILT` |
| 8 | gate decisions log | `src/core/log_paths.py, in gate_log_path` |

Driven with the home redirected and no venue contacted: `BROKER_CONNECTORS`
holds six ids and `broker_connector_class("webull")` answers the class while an
invented id answers None; `venues_for_class` offers the venue in **6 of 6**
sectors and an invented id in **0**; `known_venues` holds it and the wizard
offers **26** venues; `broker_serves_sector` answers True on all six sectors and
False on an invented one; `record_markets` wrote **7** rule rows and read back
six sectors, and an empty asset list wrote **0** rows rather than erasing them;
a built variant holds every one of the six; and
`trade/gate/webull/<sector>/gate.log` exists for all six with `gate_log_files`
listing **6**, while a sector never written is listed **0** times.

### The order body, one route for every sector

`POST /trading/orders/place` on `api.webull.com`, sandbox
`api.sandbox.webull.com`. Its own schema marks nine fields required in each item
of `new_orders`: `client_order_id`, `combo_type`, `entrust_type`,
`instrument_type`, `market`, `order_type`, `side`, `symbol` and
`time_in_force`. `instrument_type` is the only field that changes between a
share order and a contract order.

| field | stocks | crypto | the four futures sectors |
| --- | --- | --- | --- |
| `instrument_type` | `EQUITY` | `CRYPTO` | `FUTURES` |
| `entrust_type` | `QTY` | `QTY` | `QTY`, the only one published |
| `support_trading_session` | `ALL` | not sent | not sent |
| `time_in_force` on a market order | `DAY` | `IOC`, the only one published | `DAY` |
| order types | 5 published | 3 published | 5 published |

Quoted whole on the futures shape: "For futures, only quantity orders are
supported." Quoted whole on the crypto market order: "When the order type is
MARKET: time_in_force only supports IOC."

### The signature, and the venue's own proof of it

Every route takes an HMAC-SHA1 digest over a string the venue spells out: the
path, then every query parameter and six signing headers sorted by name and
joined as `name=value`, then the uppercase MD5 of the body, URL-encoded, keyed
by the App Secret with `&` appended. Quoted whole: "`x-signature` and
`x-version` do **not** participate in signing."

The venue publishes a worked example and its answer: "If your output matches
`kvlS6opdZDhEBo5jq40nHYXaLvM=`, your implementation is correct."
`src/stocks/webull_connector.py, in signature_self_proof` reproduces it, and
`connect` runs that proof before it sends anything, so a signature defect is
named rather than read as a bad credential. Driven: the digest matches, one
wrong key byte gives a different digest, and dropping the body gives a third.

### The fee, which this venue publishes

`GET /trading/orders/get` carries `commission.actual_commission` and every
`fees[].actual_value`. `GET /trading/orders/historical-orders/list` carries
neither, so `list_fills` reads the detail per fill and the walk is bounded at
**50** reads, that route's own rate limit being 2 requests in 2 seconds. A fill
left unread keeps no fee rather than a zero, and the count is logged.

Its own fee schedule publishes the components: "Webull does not charge
commissions for trading stocks, ETFs and options listed on U.S. exchanges", "SEC
Fee $0.0000206 \* Total Trade Volume Sells Only", "Consolidated Audit Trail Fee
$0.000003 \* Total Trade Volume Buys & Sells", and "Equity algo order types
$0.0050 per share".

### The four blank figures

| figure | the answer |
| --- | --- |
| cost basis | `cost_price` on `GET /trading/assets/positions/list` |
| the unrealised figure | `unrealized_profit_loss`, and `total_unrealized_profit_loss` on the balance |
| fee total | `commission.actual_commission` plus `fees[].actual_value` on the order detail |
| realised profit | **not published** |

The fourth is a count. Across the **34** pages of the venue's own documentation
this unit read, a field named `realized…` appears **0** times, and the control,
`unrealized…`, appears **6**. The balance route does publish
`total_day_profit_loss`, which is a day figure and not a realised one.

### The paged ledger, which cannot report itself complete here

| what | the answer |
| --- | --- |
| page size parameter | none published on any orders route |
| continuation | `pagination_key`, a cursor |
| end condition | "If absent, indicates this is the last page." |
| earliest `start_time` | 2018-05-21 |

There is no cap to mis-state and no short page to misread, which is the defect
Alpaca and tastytrade both carried in different shapes. The route states why a
page length is never the end test: "If orders are group orders, they will be
returned together, and the number of orders returned on one page may exceed the
page_size." `ORDER_PAGES_MAX` bounds the walk at 100 pages and the count is
logged, so a bounded walk is never read as a whole history.

### The session, which changes the size and not the type

| session | what it is | what it allows |
| --- | --- | --- |
| `CORE` | "Regular market hours only (9:30 AM – 4:00 PM ET)" | every published order type |
| `ALL` | "Extended hours including pre-market and after-hours" | the session every order this platform composes names |
| `NIGHT` | "Night trading session only" | **whole shares only**, on the symbols `overnight_trading_supported` marks |

Quoted whole from the venue's own Overnight Trading page: "You can now trade
Select Stocks (whole shares only) and ETFs anytime with Overnight Trading."
Schwab's own page restricted the order **type** outside the session; this one
restricts the **size**. `src/trading/scrumming/sizing.py, in session_unit_rule`
already reads a session before a step, so the rule lands where the earlier
reading built the seam.

### What is refused rather than sized

```
instrument_type words published        5   EQUITY OPTION FUTURES CRYPTO EVENT
mapped to a sector                     3   EQUITY CRYPTO FUTURES
refused by order_body                  2   OPTION EVENT
served futures products               22
with no finer sector than the form     4   10Y 30Y 2YY 5YY, the Micro Yield contracts
```

`OPTION` names options and `EVENT` names Webull's own prediction market, and
neither is a sector this platform draws, so
`src/stocks/webull_connector.py, in order_body` raises on both. The four Micro
Yield contracts take `FUTURES_DEFAULT_SECTOR`, which is the contract form and a
sector this platform does draw — the reading
`src/stocks/ibkr_connector.py, in FUTURES_FAMILY_SECTORS` already takes for the
same family.

### The ticker collision

```
served futures product codes          22
shaped like a US equity ticker        22   every one is three characters
carried as an order symbol             0
```

A futures order's `symbol` is never the bare product code. Quoted whole from the
contract record's own schema: "Futures contract symbol used in trading and market
data, e.g. front-month or continuous contract code such as ESZ5, ESmain, etc."
So `MCD` is McDonald's as an equity symbol and the micro Canadian-dollar contract only as a futures
`code`; the order carries `MCDZ6` or `MCDmain`. `MET`, `SIL` and `MES` read the
same way. The second decider is `instrument_type`, required on every order and
on every instrument record, so a symbol never has to carry its sector.

A webull crypto symbol is one token with no separator, `BTCUSD`, and
`STABLECOIN_DENYLIST` in `src/exchange/market_inspector_fetcher.py` is read on a
`base/quote` split that such a symbol never takes.

### US-person eligibility, and the first broker that refuses no state

| product | the legal entity | the states named |
| --- | --- | --- |
| equities | Webull Financial LLC, SEC-registered broker dealer | none |
| futures | Webull Futures LLC, a CFTC-registered Futures Commission Merchant | none |
| crypto | Webull Pay LLC, with Bakkt in three jurisdictions | three, and none refused |

Quoted whole: "Webull now offers live cryptocurrency trading through Webull Pay
LLC. U.S. customers can buy, sell, and hold a wide range of digital assets."
And: "For residents in New York, Guam and Northern Mariana Islands only: Webull
Pay LLC has collaborated with Bakkt Crypto Solutions, LLC ("Bakkt") to provide
you convenient access to cryptocurrency trading." And: "Customers outside of New
York, Guam, or the Northern Mariana Islands: Your crypto assets are held and
safeguarded by Coinbase… Customers in New York, Guam, or the Northern Mariana
Islands: Your crypto assets are managed by Bakkt Crypto Solutions, LLC."

What changes in those three is the provider, the maintenance window and the
floor — $1.00 minimum order in place of $2.00 — not the door. This is the
opposite of Schwab, where forex is closed to Ohio and Arizona and crypto to New
York and Louisiana. Reading it as a refusal would have closed three
jurisdictions that are open.

Futures carry one further clause, quoted whole: "Futures accounts are not
protected by the Securities Investor Protection Corporation (SIPC)."

### What the sizing tables gain

- **`CITED_UNIT_RULES`** gains **6** rows: crypto fractional at the eight decimal
  places the order schema publishes, and stocks, commodities, forex, indices and
  futures_perps whole.
- **`CITED_VENUE_SESSIONS`** gains **2** rows: stocks `us_equity`, and crypto
  `continuous`. The four futures sectors hold none, because each contract keeps
  its own hours.
- **`CITED_VENUE_ORDER_TYPES`** gains **6** rows, all `market and limit`. Crypto
  takes the shortest published list of the three products and a market order is
  still on it.
- **`CITED_CASH_MARKET_BUY`** gains **0** rows. The cash amount is published and
  capped below one share: "AMOUNT (by cash amount, for buying less than 1
  share)."
- **`CITED_VENUE_SETTLEMENT`** gains **0** rows. Across the 34 pages read, the
  words naming settlement number **4** and all four are field names on one
  route — `settled_cash`, `unsettled_cash`, "Settled Cash" and "Unsettled Cash"
  — while an invented settlement phrase names **0**. A field is the figure and
  not the delay.
- **`CITED_VENUE_BASE_SECTORS`** and **`CITED_VENUE_MARKET_SECTORS`** gain **0**
  rows each. The collision is settled by the venue's own `instrument_type` and
  its own contract symbology, and the full coin set sits behind a credential:
  its own credential-free pages name **3** coins of the "70+ crypto assets" they
  claim.

### What is named and not built

- **a market clock** — the Trading API publishes none. Of the 223 indexed
  entries, the one naming a trading calendar sits under the Broker API behind a
  separate credential, so `get_market_status` answers closed and names the
  absence. The session that reaches an order is the one `asset_session` records
  per market.
- **futures market data** — the venue states its own gate: "Access to futures
  market data via OpenAPI requires a paid subscription." Crypto market data is
  free: "no additional subscription is required."
- **options, event contracts and interest-rate yield** — options and event
  contracts map to no sector this platform draws, and the connector records
  neither. The Micro Yield contracts record under the contract form.
- **the roll** — the venue refuses delivery itself: "Physical delivery is **not
  permitted** through Webull — you must close or roll your position before
  expiration." `asset_expiry_ms` reads `last_trading_date`, so
  `expiry_close_decision` closes the position; the roll is still row 5's
  unbuildable half.
- **the second factor** — the venue states what an idle token costs: "`INVALID`
  | No API calls made for 15 consecutive days, or Token does not exist."
  `x-access-token` is written when one is held and the creation flow is not
  driven here.

### The paper route on Webull, and what it is

`HAS_PAPER_ROUTE` is True and the route is `api.sandbox.webull.com`. Its own
Token page states what that environment spares: "Tokens created in the test
environment are valid by default — no 2FA verification is needed." The host
joins the signature, so a signature computed for one host does not work on the
other.

### The Webull verdict, per sector

| sector | verdict | the cost |
| --- | --- | --- |
| stocks | yes | an individual OpenAPI application, approved in 1–2 business days |
| crypto | yes-if | "A crypto account opened through the Webull App", with Webull Pay LLC |
| commodities | yes-if | "A futures-enabled account (open via the Webull App if not already enabled)" |
| forex | yes-if | the same futures permission; the currency future, not spot |
| indices | yes-if | the same futures permission; the index future, not the index |
| futures_perps | yes-if | the same futures permission, with "Sufficient margin in your account" |

Six of six. No sector is a no, and none reads "not established". The fullest
tier is what the code is built against: one individual OpenAPI application on a
margin account with both the futures and the crypto permission enabled, which
the operator requests once and which opens all six sectors through one order
route.

The arithmetic, offered against actionable, driven with the home redirected and
no venue contacted: the screen offered **5** sectors and the platform draws
**6**, a difference of **1**, and that one was forex. After this unit the offered
set is 6, `broker_serves_sector("webull", …)` answers True on all six, and the
difference in both directions is **0**. Before this unit it answered False on all
six, because `BROKER_CONNECTORS` held no `webull` row at all.

## E*TRADE, read from its own hosts on 2026-10-11

Seventh broker in the exchange-by-exchange rhythm. Everything below was read
from `apisb.etrade.com` and `us.etrade.com` with no credential sent, no developer
account registered, and no order previewed, placed, amended or cancelled.

Two corpora were pinned before anything was counted: nine API reference pages on
`apisb.etrade.com/docs/api/`, flattened to 286,604 characters of text, and 32
product, agreement and disclosure pages on `us.etrade.com`, 998,389 characters.
A third was read as a detour, the 275-page `API_Technical_Documentation.pdf` on
`content.etrade.com`, 407,931 characters.

### What this page said about E*TRADE, and what is true now

OVERTAKEN, quoted whole:

> | etrade | stocks, commodities, indices |

True today: E*TRADE serves **all six** sectors and the screen offered three.
Its own navigation names seven products — "Stocks Options Mutual Funds ETFs
Futures Bonds Crypto" — and its own futures product table gives every contract a
symbol and a tick size. `venue_classes("etrade")` now answers crypto, stocks,
commodities, forex, indices and futures_perps.

The sentence above is overtaken, and it is kept as written.
`venue_classes("etrade")` answers stocks, commodities and indices. No E*TRADE
market records under crypto, forex or futures_perps, and its contracts take no
API order.

OVERTAKEN, quoted whole:

> E*TRADE           developer documentation

True today: the line is still correct and now carries a name. The documentation
is at `apisb.etrade.com/docs/api/`, it is served credential-free, and its Order
API reference alone is 686,928 bytes. That is why this connector composes real
order bodies rather than refusing like Schwab's.

### The order route, and why one order is two calls

E*TRADE is the first venue in this tree whose order is a **pair** of calls.
Quoted whole:

> "The Place Order API is used to submit an order after it has been successfully
> previewed."

and on the place body's own `previewIds`:

> "This parameter is required and must specify the numeric preview ID from the
> preview and the other parameters of this request must match the parameters of
> the preview."

So `src/stocks/etrade_connector.py, in place_order` composes one body, sends it to
`POST /v1/accounts/{accountIdKey}/orders/preview.json`, reads the id the venue
answers, and sends the same body to `POST /v1/accounts/{accountIdKey}/orders/place.json`
with `PreviewIds` added and nothing else changed. A preview that names no id
raises and no place goes out.

JSON is published two ways and both are used: an `Accept` header its transactions
routes name in their own enum, and the `.json` path suffix its order routes carry
on their own worked examples.

### The one order door, and the enum that closes it

The order request's own `Product.securityType` enum holds five words — EQ, OPTN,
INDX, MF, MMF — and `EQ` is the only one naming a sector this platform draws.
Everything E*TRADE can be told to trade through its API is a listed share or a
listed fund share.

| census over the 186,658-character Order API reference | occurrences |
| --- | --- |
| `EQ` | 36 |
| `securityType` | 60 |
| `previewId` | 51 |
| `quantityType` | 39 |
| `CRYPTO` | 1, in the order *response* `typeCode` |
| `FUTURES` | **0** |
| `FOREX` | **0** |

`CURRENCY` names 4 and none of them is a pair: the field is the order's own
settlement currency, "The currency used for the order request", one of six: the
dollar, EUR, GBP, HKD, JPY and CAD. Reading that as forex would have been the mistake.

### The fractional rule, which has now inverted six times

E*TRADE grants a fraction, and it grants it to one **side**. Quoted whole from
its own Fractional Shares FAQ:

> "Yes, E*TRADE now offers fractional shares in listed Reg-NMS securities,
> excluding any listed Reg-NMS securities that may be restricted for regulatory
> or other reasons. For eligible listed Reg-NMS securities, you may place a buy
> or buy to cover order for any decimal quantity up to 3 decimals, with a
> minimum notional amount of $5.00."

Its own Order API error 8301 gives the same ceiling from the other direction:

> "Orders with fractional quantities exceeding three decimal places cannot be
> accepted. Please edit your quantity and try placing your order again."

This engine's scrum is a **sale**. A sale carrying a fraction has no permitted
entry shape here, so `src/stocks/etrade_connector.py, in fractional_refusal`
names it and `order_body` raises on it, and the step every equity order takes is
one whole share.

| venue | the fractional rule |
| --- | --- |
| Alpaca | fractional venue-wide |
| Schwab | fractional venue-wide |
| Interactive Brokers | whole venue-wide on the API, fractional in its apps |
| tastytrade | per equity, down to a millionth |
| Webull | capped at one share on both entry shapes |
| E*TRADE | **per side: the buy may be fractional, the sale may not** |

Which symbols are eligible is published nowhere:

> "Fractional share trading will be introduced for a pilot group of securities
> beginning with the S&P 100 and expanding with additional subsequent waves...
> Additional securities may also be restricted, and eligibility can change at any
> time."

### The session, which changes the type and not the size

This venue is Schwab's shape and the mirror of Webull's. Quoted whole from its
own Extended Trading Hours Agreement:

> "Limit Orders Only. For Extended Hours Trading, we accept only limit orders
> (i.e., each order you enter must identify the price, or better, at which you
> seek to trade a particular security). Market orders will not be accepted."

> "Day Orders Only. For an Extended Hours Trading session, we accept only orders
> for execution on the current trading day (i.e., Good-Till-Canceled Orders will
> not be accepted in the Extended Hours Trading Session)."

Its own Disclosure Library names the three windows:

> "the Pre-Market Session (Monday through Friday 4:00 a.m. to 9:30 a.m. ET), the
> After-Market Session (Monday through Friday 4:00 p.m. to 8:00 p.m. ET), and the
> Extended Hours Overnight Session (Sunday through Thursday 8:00 p.m. to 4:00
> a.m.)"

**No size rule is established.** Over the 15,818 characters of that agreement
`odd lot`, `round lot` and `100 shares` each name 0, where `limit order` names 4.
The Order API's own legacy error 1054 reads "Extended-hours orders cannot be
placed in odd lots" and the venue's current agreement does not carry it, so a
round-lot minimum is reported as not established and
`src/trading/scrumming/sizing.py, in session_unit_rule` takes no etrade row.
`session_order_types` carries the type, and
`src/stocks/etrade_connector.py, in session_price_type` raises a market order to
a limit at the body. Which window the order names is read off the moment:
`src/stocks/etrade_connector.py, in _market_session` answers `REGULAR` at 10:40
ET, `EXTENDED` at 05:30 and 18:00, and `EXTO` after 20:00 for a symbol in the
overnight list alone.

### Twenty-two fund shares, named by the venue, and the sector each tracks

One page of E*TRADE's own names a fund by symbol, and it is the overnight list:

> "Trade from Sunday 8 p.m. to Friday 8 p.m. ET (excluding market holidays)
> Available for SPY, QQQ, DIA, GLD, USO, TLT, SLV, UNG, IWM, SH, AGG, DOG, EFA,
> EWA, EWJ, IJH, PSQ, RWM, VTI, XLE, XLF, and XLK"

`src/stocks/etrade_connector.py, in FUND_SECTOR_SYMBOLS` carries 20 of the 22:
GLD, SLV, UNG and USO track a commodity, and sixteen track an index or an index
sector. TLT and AGG track bonds, which is no sector this platform draws, so both
record under stocks.

The same page states the breadth that opens the rest:

> "We offer every ETF sold—along with tools and guidance that make it easy to find
> the right ones for your portfolio."

and names the families:

> "Basket of equities, fixed income, or commodities"

Its crypto page sells the same shape: "Gain exposure to popular cryptocurrencies
via securities and futures."

### The futures table, 90 contracts and the two sectors it opens

E*TRADE's own futures page serves a product table in ten tabs, with a symbol, a
tick size and a tick value on every row. Nine tabs are product groups and the
tenth, Micros, repeats 28 of their rows and adds none.

| group | sector | contracts |
| --- | --- | --- |
| Energy, Metals, Grains, Softs, Livestock | commodities | 43 |
| FX (currency) | forex | 15 |
| Equity Index | indices | 13 |
| Interest rates | futures_perps | 11 |
| Cryptocurrencies | crypto | 8 |

43 + 15 + 13 + 11 + 8 = 90, and the 91st code the pattern matched is a slash and
the dollar's code, a fragment of the name of the micro euro-dollar contract and
not a contract.

**Forex is the sector the screen was missing, seven venues running.** The fifteen
are `/6A` Australian Dollar, `/6B` British Pound, `/6C` Canadian Dollar, `/6E`
Euro, `/6J` Japanese Yen, `/6M` Mexican Peso, `/6N` New Zealand Dollar, `/6S`
Swiss Franc, `/DX`, and the six micros `/M6A`, `/M6B`, `/M6E`, `/MCD`, `/MJY` and
`/MSF`. Eleven tick at 0.0001 and `/MJY` at 0.000001.

There is no spot forex and no currency fund. Over the 32 `us.etrade.com` pages,
998,389 characters: `forex` **0**, `spot forex` **0**, `currency pair` **0**,
`currency ETF` **0**, against `FX (currency)` **1** and `jurisdiction` **41**.

Forex no longer offers E*TRADE. Its fifteen currency contracts take no API order,
and a venue is now listed only under a sector where it trades a market.

### Crypto, which is new on this screen and real at the venue

Quoted whole from E*TRADE's own crypto account page and its FAQ:

> "Buy and sell" [three crypto coins] "with the same best-in-class trading
> experience you enjoy today."

> "Any US-based client or prospective client can login to E*TRADE, open an
> individual brokerage account and a separate, non-brokerage linked zerohash
> crypto account to begin trading crypto."

> "A commission of 0.50% (50 basis points) will be charged on the notional trade
> value. There is no additional spread fee and no markup. Commission is charged by
> zerohash, of which E*TRADE receives a portion."

> "Which platform is crypto trading powered by zerohash available on? E*TRADE web
> and the E*TRADE app. Coming soon to Power E*TRADE platforms."

Two platforms are named and neither is an API. The crypto account is
non-brokerage and at another firm, and the portfolio route's own `securityType`
enum cannot name a coin. So spot crypto exists, is priced, and takes no order
here; the sector's order is the crypto ETP, which is `securityType EQ`.

The heading above is overtaken, and it is kept as written. Crypto no longer offers
E*TRADE. A crypto ETP records under stocks, because
`src/stocks/etrade_connector.py, in FUND_SECTOR_SYMBOLS` names no crypto fund.

### Three legal entities, and the API is published under one

Quoted whole from the footer of every page read:

> "Securities products and investment advisory services offered by Morgan Stanley
> Smith Barney LLC, Member SIPC and a Registered Investment Adviser. Commodity
> futures and options on futures products and services offered by E*TRADE Futures
> LLC, Member NFA. ... All entities are separate but affiliated subsidiaries of
> Morgan Stanley."

and from its own Digital Assets Supplement:

> "your ability to purchase, sell, or transfer digital assets at Zero Hash LLC
> (together with its affiliate Zero Hash Liquidity Services, LLC, 'zerohash')
> through MSSB's E*TRADE from Morgan Stanley online trading platforms"

| product | legal entity | reaches the published API |
| --- | --- | --- |
| equities, ETFs, mutual funds, options | Morgan Stanley Smith Barney LLC | yes |
| futures and options on futures | E*TRADE Futures LLC, Member NFA | no |
| spot crypto | Zero Hash LLC and Zero Hash Liquidity Services, LLC | no |

### The authorization, which is three legs and needs the operator once a day

E*TRADE signs with OAuth 1.0a and publishes every leg. Quoted whole:

> "The signature method used by the consumer to sign the request. The only
> supported value is HMAC-SHA1."

> "The request token must accompany the user to the authorization page, where the
> user will grant your application limited access to the account. The token
> expires after five minutes."

> "By default, the access token expires at the end of the current calendar day,
> US Eastern time."

> "During the current day, if the application does not make any requests for two
> hours, the access token is inactivated. In this inactive state, the access token
> is not valid for authorizing requests. It must be reactivated using the Renew
> Access Token API."

`src/stocks/etrade_connector.py, in begin_authorization` walks leg one and names
the page the operator opens; `complete_authorization` walks leg three with the
five-character verifier that page shows; `renew_authorization` reactivates a
grant gone idle. With only a consumer key and secret stored, `connect` answers
False, names the page, and **contacts no host at all** — the refusal is composed
before any request.

The signature is verified against a published worked example rather than against
belief: `signature_base` reproduces RFC 5849's own base string character for
character, and a tampered method changes it.

The authorization page's own sandbox cell renders empty, as
`https:///request_token`. A probe settles the host instead:
`/oauth/request_token` answers **401 at 718 bytes** on both
`api.etrade.com` and `apisb.etrade.com`, while `/oauth/ZZZ_NO_SUCH_LEG` answers
**404 at 808 bytes**. The differing answer is what names the route.

### The paged ledger, which publishes its own cap

`GET /v1/accounts/{accountIdKey}/transactions` is the fill ledger, and it states
the page size itself:

> "To page through a large number of items, use the count property to specify how
> many items to return in a group (the default is 50), and the marker property to
> specify the starting point."

Its own `count` reads "defaults to 50" and "should be between 1 and 50", and
"History is available for two years". `src/stocks/etrade_connector.py, in list_fills`
asks exactly 50 and stops on the venue's own `moreTransactions` and on an absent
`marker`, never on a page length. Driven both ways: a 50-row page saying more
continues, a 50-row page saying no more stops, and a one-row page saying more
continues. That last case is the defect that lost Alpaca 150 fills and tastytrade
261 rows.

### The fee, and the four figures

Three of the four are published and one is absent.

| figure | the venue's own field |
| --- | --- |
| fee total | `commissions` and `otherFees` on the portfolio, `brokerage.fee` on a transaction detail |
| cost basis | `pricePaid`, `costPerShare`, `totalCost` |
| unrealised | `totalGain`, `totalGainPct`, `daysGain` |
| realised profit | **absent** |

`realized` names **0** of the nine-page API reference, against `commission` 55,
`fee` 50, `totalGain` 15 and `pricePaid` 12. The transactions *list* publishes no
fee either, so `list_fills` reads the detail per fill and
`FILL_FEE_UNREAD_NOTE` records every fill left without one. A commission of zero
is kept as zero, because zero is the venue's own figure for an equity: its own
pricing table reads "Stocks, options, mutual funds, and ETFs $0", against
"Futures contracts $1.50" and "Crypto 0.50% On the dollar value of each trade".

### Candles, which this venue does not publish

E*TRADE's Market API publishes four APIs — Get Quotes, Look Up Product, Get
Option Chains, Get Option Expire Dates — and no price series. Over the 44,571
characters of its two market reference pages the words `bar`, `candle`, `ohlc`
and `history` each name **0** and `quote` names **90**. `get_bars` answers no bar
and logs `NO_BAR_ROUTE`, the shape `src/stocks/tastytrade_connector.py, in get_bars`
already takes.

Every reply key is read in both casings the venue documents. Its property
tables write `accounts`, `accountPortfolio`, `position` and `order` while its
own worked examples write `Accounts`, `AccountPortfolio`, `Position` and
`Order`, so `src/stocks/etrade_connector.py, in keyed` matches without regard to
case and `reply_rows` descends through a list as well as an object. Driven in
both casings, with a record naming neither as the control.

`Look Up Product` is not the symbol route, and its own page says so: "This API is
for searching on the company name, not a security symbol." The symbol route is
`GET /v1/market/quote/{symbols}`, capped at 25 symbols and raised to 50 with
`overrideSymbolCount`, which this connector asks for.

### What E*TRADE refuses rather than sizes

Four words in the venue's own request vocabulary name no sector this platform
draws, and `order_body` raises on each: `OPTN` is an option, `INDX` the index
itself, `MF` a mutual fund and `MMF` a money market fund. `BOND` appears in the
read vocabulary and in no order enum.

The mutual fund carries a second reading. Its own `MFQuantity` object is `cash`,
"The value of the cash quantity in the mutual fund", and `quantityType DOLLAR`
sizes it — which is `VARIANT_CASH_AMOUNT`, the variant `VARIANTS_BUILT` does not
hold. A mutual-fund order is refused by its own security type here and would be
refused by the variant even if it were not.

The eleven interest-rate contracts are **not** over-refused. A dated contract
belongs in the futures sector this platform already draws, which is the reading
`src/stocks/ibkr_connector.py, in FUTURES_FAMILY_SECTORS` and
`src/stocks/webull_connector.py, in FUTURES_CLASS_SECTORS` already take.

### The ticker collision, which does not arise here

Every E*TRADE symbol carries a `securityType` off one enum, so a bare code is
read by the type the venue gives it and never by its spelling. `NOK` is Nokia,
`AMD` is Advanced Micro Devices and `COP` is ConocoPhillips. No currency leg
exists in any route, so no etrade symbol needs
`src/exchange/market_inspector_fetcher.py, in STABLECOIN_DENYLIST`.

### Eligibility, with no state refused anywhere

Over the 32 `us.etrade.com` pages, 998,389 characters: `Ohio` **0**, `Arizona`
**0**, `Louisiana` **0**, `Hawaii` **0**, `Nevada` **0**, `50 states` **0**.
The positive controls on the same corpus are `New York` at **24** — every one an
address or the governing-law clause — and `jurisdiction` at **41**.

`Guam` and `Puerto Rico` name 1 each, and the clause is about mortgages:

> "Residential mortgage loans/ home equity lines of credit may not be available
> in all states; not available in Guam, Puerto Rico and the U.S. Virgin Islands."

Reading that as a trading refusal would have shut three open sectors. The one
non-US clause is the sign-up promotion, "This offer excludes non-U.S. residents",
and the futures entity publishes a notice *to* foreign traders under CFTC
Regulation 15.05.

Two permissions are per product and the operator requests each once: futures
needs the upgrade its own page calls "Add futures to an existing account", and
crypto needs the linked zerohash account.

### Settlement, which is defined and never numbered

The Client Agreement defines the moment:

> "'Settlement Date' shall mean the date that a purchase or sale in your
> Self-Directed Account is scheduled to be paid for or delivered."

It gives no day count. `T+1` names **0** of the 32 pages and `good faith
violation` names **0**, while `settlement date` names **27**. The one "business
day after" is a cash transfer and not a trade. So
`src/trading/scrumming/sizing.py, in CITED_VENUE_SETTLEMENT` takes no etrade row,
and that absence claims nothing.

### The eight connections, E*TRADE

Driven with the home redirected, no venue contacted and no order placed: **184
assertions, 184 passed, 0 failed**, each count carrying its own control.

| # | the connection | before | after |
| --- | --- | --- | --- |
| 1 | a connector exists and is registered | absent | `BROKER_CONNECTORS` holds 7 ids and `broker_connector_class("etrade")` names `EtradeConnector`; an invented id names None |
| 2 | offered under every sector it serves | 3 of 6 | 6 of 6; an invented id is offered under none |
| 3 | the operator can enter its credentials | built | `known_venues` holds the id and the wizard's own list is a subset of it |
| 4 | a Start press builds its connector | absent | `broker_serves_sector("etrade", …)` answers True on all six; an invented id answers False on all six |
| 5 | its market rules record on connect | absent | 9 records written, 4 carrying a sector and 5 carrying none; an empty list writes nothing and leaves the 9 rows alone |
| 6 | its orders carry the shape the venue publishes | absent | the preview body carries the published fields; an option, an index, a fund, a money fund, a bond and a fractional sale each raise |
| 7 | a built variant selects | built | all six sectors name a variant `VARIANTS_BUILT` holds and hold the market; a sector with no row holds none |
| 8 | its gate decisions log under it | built | six real decisions written through `src/core/logging_engine.py, in log_gate_decision` and read back off disk, one file per sector, each row naming its own venue and sector |

`src/stocks/broker_base.py` and `src/stocks/broker_exchange.py` take no change.
E*TRADE previews in `prepare_order` and places in `place_order`, and
`BrokerBase.SECTORS_SERVED` is left empty on purpose: `broker_serves_sector`
routes a bot off it, and a narrowed set would send a forex or a futures bot down
the crypto path and then the ccxt one, which carries no etrade.

### Every other venue, read before and after

Measured over 26 venue ids, six sectors and four readings — 624 cells — with the
home redirected: **16 cells moved and all 16 are etrade**. No other venue moved a
single reading. Control: a tampered copy of the sizing module, with one Webull
row flipped to fractional, moves exactly **1** cell, so a difference would have
been seen.

### What the sizing tables gain from E*TRADE

| table | etrade rows | why |
| --- | --- | --- |
| `CITED_UNIT_RULES` | 6 | every sector whole, and the equity reason is a side and not a size |
| `CITED_VENUE_SESSIONS` | 4 | four equity sectors on the US equity session; forex and futures_perps hold none, because the venue's own 24/6 table sets hours per contract |
| `CITED_VENUE_ORDER_TYPES` | 4 | the four sectors `securityType EQ` reaches; forex and futures_perps hold no row |
| `CITED_CASH_MARKET_BUY` | 0 | the DOLLAR shape belongs to the mutual fund, and an equity order carries QUANTITY |
| `CITED_VENUE_SETTLEMENT` | 0 | the agreement defines the moment and names no day count |
| `CITED_VENUE_BASE_SECTORS` | 0 | `securityType` resolves every bare code, so no symbol is ambiguous |
| `CITED_VENUE_MARKET_SECTORS` | 0 | `FUND_SECTOR_SYMBOLS` carries the per-symbol grain on the connector, where the venue's own list sits |

### Where the E*TRADE answer is nothing

| the question | the count that shows it |
| --- | --- |
| a futures order route | `FUTURES` 0 of 186,658 characters, against `EQ` 36 |
| a forex order route | `FOREX` 0 of the same, and `currency pair` 0 of 998,389 |
| a crypto order route | `CRYPTO` 1, and it is a response field, not a request one |
| a price-series route | `bar`, `candle`, `ohlc`, `history` 0 each of 44,571, against `quote` 90 |
| a realised-profit figure | `realized` 0 of the API corpus, against `commission` 55 |
| a refused state | Ohio, Arizona, Louisiana, Hawaii, Nevada 0 each, against `jurisdiction` 41 |
| a settlement day count | `T+1` 0, against `settlement date` 27 |
| a round-lot session rule | `odd lot`, `round lot`, `100 shares` 0 each, against `limit order` 4 |

The detours searched, and the reading that shut each one:

| detour | the reading |
| --- | --- |
| a `futures/` or `crypto/` documentation directory | both answer 400 at 58 bytes, byte-identical to an invented path; a real directory with a wrong leaf answers 404 at 0 |
| an `api-order-v2.html` | 404 at 0 bytes, the real-directory answer |
| a Swagger or OpenAPI JSON | 400 at 58 bytes, the invented-path answer |
| the 275-page PDF on `content.etrade.com` | `crypto` 0, `forex` 0, `currency pair` 0, against `securityType` 18 and `OPTN` 54 |
| `developer.etrade.com` | 403 to every request; its reference content is served from `apisb.etrade.com`, which answered 200 on all nine pages |
| a currency or crypto ETP named by E*TRADE | its ETF page names three families and no currency among them, and names no fund by symbol outside the 22 of the overnight list |

### The paper route on E*TRADE, and what it is

`HAS_PAPER_ROUTE` is True. Every account, market and order route is published on
`apisb.etrade.com` alongside its live twin, and the order reference names the
sandbox path on each one. The sandbox is the venue's own environment, not a
simulation this platform runs.

### The E*TRADE verdict, per sector

| sector | verdict | the cost |
| --- | --- | --- |
| stocks | yes | a developer consumer key, and the operator's own daily authorization |
| commodities | yes | the same, and the sector's order is a commodity fund share |
| indices | yes | the same, and the sector's order is an index fund share |
| crypto | yes | the same, and the sector's order is a crypto ETP; the spot coins at zerohash take no API order |
| forex | yes-if | a futures order route E*TRADE publishes nowhere; its one forex product is the currency future |
| futures_perps | yes-if | the same absent route; the futures permission itself is one the operator can request |

Four yes and two yes-if. Neither yes-if is a "no", because the door exists: the
venue sells 26 FX and interest-rate contracts under E*TRADE Futures LLC at $1.50
a contract, and what is missing is the published order spec rather than the
product. **What the operator can do is request the futures permission once; what
only E*TRADE can do is publish the route.** No field name is guessed for it.

The fullest tier is what the code is built against: one developer consumer key on
a brokerage account with the futures upgrade and the linked zerohash crypto
account, which the operator requests once.

The arithmetic, offered against actionable, driven with the home redirected and
no venue contacted: the screen offered **3** sectors and the platform draws
**6**, a difference of **3** — crypto, forex and futures_perps — and crypto was
the one that reaches a real order today and was simply absent from the screen.
After this unit the offered set is 6, `broker_serves_sector("etrade", …)` answers
True on all six, and the difference in both directions is **0**. Before this unit
it answered False on all six, because `BROKER_CONNECTORS` held no `etrade` row at
all. Of the six offered, **4** reach the published order route and **2** are
refused at `order_body` with the venue's own enum as the reason.

The arithmetic above is overtaken, and it is kept as written. The screen offers
three E*TRADE sectors again, stocks, commodities and indices, each one a sector an
E*TRADE market records under. `broker_serves_sector("etrade", ...)` still answers
True on all six, so a saved bot on any sector reaches the venue's own refusal.

## Fidelity, read from its own hosts on 2026-10-11

Eighth and last broker in the exchange-by-exchange rhythm, and the only one with
no order route at all. Everything below was read from Fidelity's own hosts with
no credential sent, no developer account registered, and no order previewed,
placed, amended or cancelled.

One corpus was pinned before anything was counted: 53 pages across four live
`fidelity.com` hosts, 14,105,230 bytes flattened to 888,215 characters of text —
`www.fidelity.com` 50 pages, `institutional.fidelity.com` 1,
`clearingcustody.fidelity.com` 1 and `capitalmarkets.fidelity.com` 1 — plus two
pages on `www.fidelitydigitalassets.com` at 10,560 characters and two sitemaps
listing 3,203 and 9,670 unique URLs. Four pages on `developer.fil.com` were read
as a detour and belong to a different firm.

### What this page said about Fidelity, and what is true now

OVERTAKEN, quoted whole:

> Fidelity holds stocks alone because its host refused every request, the control
> included.

True today: the host refuses one thing, and it is the probe rather than the
request. `www.fidelity.com` answers **200 at 473,350 bytes** on its home page
with a full browser user agent and **200 at 473,350** with no user agent at all,
and 200 on all 50 pages read; its own sitemap lists 3,203 URLs. It answers **403
at 370 bytes** to the short string `Mozilla/5.0`, so a reader probing with a
truncated user agent sees a refusal on every path and would reach exactly the
overtaken sentence above. That is this venue's own calibration trap, measured
three ways in one minute. What is true is the narrower claim: Fidelity publishes
no trading API, and that is the venue's own absence rather than its host's.

OVERTAKEN, quoted whole:

> | fidelity | stocks |

True today: Fidelity serves **four** sectors and the screen offered one. Its own
Investment Accounts & Products page enumerates what it sells — "Mutual funds,
Stocks, ETFs, Fixed income bonds & CDs, Options, Crypto, Alternative investments,
Margin trading, Precious metals, International" — and four of those words reach a
sector this platform draws. `venue_classes("fidelity")` now answers crypto,
stocks, commodities and indices.

OVERTAKEN, quoted whole:

> | Fidelity | none reachable | no retail trading API is published | none |

True today: the API half is correct and the products half is not. Fidelity sells
US-listed equities and ETFs, five crypto assets, three spot crypto ETPs and
physical gold, silver, platinum and palladium. None of them reaches a program
route.

OVERTAKEN, quoted whole:

> | Fidelity | no | no | it publishes no trading API. Fidelity, read 2026-09-24 |

True today: the first column is wrong. **Fidelity sells fractional shares on both
sides at a three-decimal grain**, which its own Fractional Shares page has
published for years: "Fractional share quantities can be entered out to 3 decimal
places (.001) as long as the value of the order is at least $1.00." The second
column stands — no API means no automated order of any size.

OVERTAKEN, quoted whole:

> | Fidelity | **no** | **no** | no retail trading API is published |

True today: the same correction. The fractional column reads yes and the API
column reads no.

OVERTAKEN, quoted whole:

> | Interactive Brokers, Schwab, tastytrade, E\*TRADE, Webull, TD Ameritrade, Fidelity | stocks | no | no module names any of the seven |

True today: six of the seven now hold a connector the program constructs, and
Fidelity is the sixth. `src/stocks/alpaca_connector.py, at BROKER_CONNECTORS`
holds eight venue ids. TD Ameritrade is the one row still naming no module, and
its developer host still has no DNS record.

OVERTAKEN, quoted whole:

> Fidelity          the retail product pages, which publish no trading API

True today: the line is correct and now carries its measurement. Over the 53
pages, 888,215 characters, the word "API" names **0**.

**Whose words each row carried.** Every Fidelity row on this page before today
cited "Fidelity, read 2026-09-24" — the venue's own pages, not a third party, so
none of them repeats the webull problem where the old rows came from TradersPost.
What went wrong instead is narrower: the 2026-09-24 reading found the API absence
and then wrote the fractional column from it, and Fidelity's own fractional page
was never opened.

### Why there is no connection to make, and how that was proven

Fidelity has **no API host**. `api.fidelity.com`, `developer.fidelity.com`,
`developers.fidelity.com` and `apis.fidelity.com` each have **no DNS record**,
where `www.fidelity.com` and `institutional.fidelity.com` both resolve through
Akamai.

The census over the 53 pages, matching on word boundaries:

| word | count | | word | count |
|---|---|---|---|---|
| `API` | **0** | | `swagger` | **0** |
| `APIs` | **0** | | `OpenAPI` | **0** |
| `OAuth` | **0** | | `webhook` | **0** |
| `SDK` | **0** | | `FIX` | **0** |
| `endpoint` | **0** | | `programmatic` | **0** |
| `automated trading` | **0** | | `application programming` | **0** |
| `algorithmic trading` | **0** | | `REST` | 1, and it is "the rest" |

Positive controls on the same corpus: `Fidelity` **3,381**, `trading` **1,159**,
`ETFs` **321**, `stocks` **278**, `fractional` **118**, `limit order` **33**.
A reword control fires too: three `fractional` reworded inside their own
sentences take the count from 118 to 115 and the invented word from 0 to 3.

The two-sided control runs on the same firm's own name. The identical instrument
over Fidelity International's `developer.fil.com`, 4 pages and 6,348 characters,
answers `API` **28**, `APIs` **12** and `OAuth` **1** — so the counter finds the
word where it exists. That portal then shuts itself, quoted whole from its own
API Catalog page:

> "No API documentation is currently available."

The page carries a Swagger UI module, which is the control proving it would have
rendered a spec had one been published. Its footer reads "© FIL Limited 2026", a
different firm from the US broker this venue id names.

What Fidelity offers in place of a route, quoted whole from the one page in the
whole corpus with the word "developer" on it:

> "Custody & Trading with Fidelity Digital Assets® Institutional clients can log
> in below to access the Fidelity Digital Assets® Custody and Trading Platform."
> "Trade with Fidelity Crypto® U.S. individual investors can log in and trade
> through their Fidelity Crypto® accounts."

Two doors, and both are a log-in. The "developer resources" on that page are a
token contract and nothing else — "Name of Token: Fidelity Digital Dollar / Token
Symbol: FIDD / Available chain(s): Ethereum / Smart Contract Standard: ERC-20" —
plus a GitHub repository and an OpenZeppelin audit.

**An unofficial route exists and this platform refuses it.** A third-party project
publishes a reverse-engineered client for the Fidelity Trader+ desktop
application, built by reading that application's network traffic. It is not a
venue API, Fidelity does not publish it, and no line of this tree touches it.

### Host calibration, three-way

The absences on this venue have to be read against three different answers, and
the middle one is the trap.

| probe | answer | what it proves |
| --- | --- | --- |
| a real page on `www.fidelity.com` | 200 at 218,000–582,000 bytes with its own `<title>` | the page exists |
| an invented top-level path | 403 at 243–263 bytes | the path does not exist |
| an invented leaf under a real directory | **400 at 31,888 bytes** | the leaf does not exist, and nothing else |
| `/api` | 404 at 85 bytes | a fourth answer again |

`/trading/api`, `/trading/futures`, `/trading/extended-hours-trading`,
`/go/developer`, `/about-fidelity/technology` and `/trading/trader-plus` each
answer 400 at **31,888 bytes, byte-identical to `/trading/ZZZ-NO-SUCH-LEAF-CONTROL`**.
A 400 there names nothing on its own. `capitalmarkets.fidelity.com` answers
**404 at 25,655 bytes for every path**, real-sounding and invented alike.
`institutional.fidelity.com` answers 404 at 20,665 for both.

The negative control, on hosts that do publish an order route: the same
credential-free probe answers 200 for every other broker in this rhythm —
E\*TRADE's order reference at 686,928 bytes, Alpaca's at 824,486, Schwab's
product page at 55,033, Webull's place-order page at 24,771. Fidelity has no such
host to probe.

### The four firms behind the four sectors

| product | legal entity, in its own words | publishes a program route |
| --- | --- | --- |
| equities, ETFs, mutual funds, options | Fidelity Brokerage Services LLC, custody by National Financial Services LLC | no |
| spot crypto and FIDD | "Fidelity Digital Asset Services, LLC, which is chartered as a limited purpose trust company by the New York State Department of Financial Services to engage in virtual currency business (NMLS ID 1773897)" | no |
| physical metals | orders "are handled by National Financial Services LLC (NFS)… NFS processes precious metal orders through FideliTrade which is not affiliated with either FBS or NFS" | no |
| institutional equities, options, fixed income and FOREX | "Fidelity Capital Markets is a division of National Financial Services LLC" | no, and not for a retail account |

### stocks and indices — one object, one set of rules

The market is a US-listed NMS share or ETF, "more than 7,000 US Stocks and ETFs"
by the venue's own count. Its own words on which: "With fractional shares or
dollar-based orders, you can trade National Market System (NMS) exchange-listed
stocks. This includes stocks listed on the NYSE or Nasdaq."

`CITED_UNIT_RULES` takes `FRACTIONAL_UNITS` for both sectors, at a three-decimal
grain with a one-dollar floor, rounded down: "Executions will be rounded down to
the nearest .001 shares." The fraction reaches **both sides**, which separates
Fidelity from E\*TRADE — "any future sell orders will need to include the whole
and fractional share amounts that you want to trade".

**Fidelity is the seventh different fractional answer among eight brokers, and the
first to grant the fraction on both sides and then withdraw it by the hour.**

| broker | the rule |
| --- | --- |
| Alpaca | fractional venue-wide |
| Schwab | fractional venue-wide, four decimal places |
| Interactive Brokers | the API is whole venue-wide, though its apps are not |
| tastytrade | published per equity |
| Webull | capped at one share on both entry shapes |
| E\*TRADE | a fractional buy, and a fractional sale refused |
| Fidelity | both sides at .001, and **regular session only** |

### The session moves both the type and the size, and Fidelity is the first

Every broker before this one moved one or the other. Schwab and E\*TRADE move the
order **type**; Webull moves the **size**. Fidelity publishes both, in its own
words.

The type:

> "Fidelity will accept limit orders in the extended-hours trading sessions; all
> other order types are ineligible for trading during extended-hours. Good 'til
> canceled (GTC) orders are not available for extended-hours trading sessions."

The size:

> "Both dollar-based and fractional share orders are only eligible for execution
> during normal market hours."

`CITED_VENUE_SESSIONS` takes `SESSION_US_EQUITY` for stocks and indices, and that
one word drives both: `src/trading/scrumming/sizing.py, in session_unit_rule`
raises the rule to whole shares outside 9:30–16:00 ET, and
`src/trading/scrumming/sizing.py, in session_order_types` raises the type to
limit-only in the same window.

Fidelity's own extended windows are narrower than the shared ones — "Orders for
the premarket session can be placed from 7:00 a.m. to 9:28 a.m. ET. Orders in the
after-hours session can be placed from 4:00 p.m. to 8:00 p.m. ET" — so
`src/stocks/fidelity_connector.py, in equity_session` reads the venue's own
boundaries. Driven at six hours on one weekday:

| moment, Eastern | the window | a market order | a fraction |
| --- | --- | --- | --- |
| 05:30 | closed | no | no |
| 07:30 | premarket | no | no |
| 09:29 | closed | no | no |
| 10:40 | regular | **yes** | **yes** |
| 18:00 | after hours | no | no |
| 22:30 | closed | no | no |

09:29 reads closed because Fidelity's premarket ends at 9:28 and its regular
session starts at 9:30, a one-minute gap the venue publishes itself.

Two further order desks publish their own hours and neither is a session word, so
`src/stocks/fidelity_connector.py, in order_window` holds both and
`src/stocks/fidelity_connector.py, in order_refusal` reads them. An order outside
a desk's own window is refused by name.

| desk | the published window | driven |
| --- | --- | --- |
| the crypto ticket | 1:00–24:00 Eastern | 00:30 refused, 01:30 taken, 23:30 taken |
| the metals desk | 8:00–15:00 Eastern | 07:30 refused, 09:00 taken, 14:59 taken, 15:30 refused |

A crypto **fund share** takes the equity session and not the ticket's hours, so
`order_window` reads `src/stocks/fidelity_connector.py, in crypto_symbol` before
the product word. Driven at 00:30 Eastern: the crypto fund share passes and its coin against the dollar is refused.

Control: an equity record carries no window refusal at any of those hours, and a
record given no moment carries none either.

There is a second entry shape on the same ticket and it is a cash amount:
"Dollar-based trades can be entered out to 2 decimal places (e.g. $250.00)." That
shape is `VARIANT_CASH_AMOUNT`, which `VARIANTS_BUILT` does not hold, so this
connector names the share quantity and never the dollar amount.
`CITED_CASH_MARKET_BUY` takes no fidelity row for the same reason.

**No round-lot rule.** Over the 888,215 characters, `odd lot` names **0** where
`round lot` names 4, every one of the four about how a multi-lot limit order
fills.

**Settlement is published.** `CITED_VENUE_SETTLEMENT` takes both equity-route
sectors at 1.0 on the venue's own sentence: "most securities have a settlement
date that occurs on trade date plus 1 business days (T+1)."

### crypto — five assets, a 1% fee and a 23-hour day

Fidelity Crypto lists five assets, each named on its own pages: four crypto
coins and the Fidelity Digital Dollar (FIDD). Crypto also reaches the equity
route as a fund share: "Spot crypto ETPs (exchange-traded products) are offered
by Fidelity Brokerage Services" — three fund shares by name.

| figure | the venue's own words |
| --- | --- |
| order types | "The Fidelity Crypto® account supports market and limit orders" |
| time in force | "limit orders are good for the day and expire at midnight (12 a.m. ET)" |
| minimum | "Fidelity Crypto® supports trade sizes as low as $1" |
| maximum | $5,000,000 for two crypto coins and the Fidelity Digital Dollar (FIDD), $2,000,000 for a third coin and $1,000,000 for a fourth |
| fee | "the trading fee on buy and sell transactions as 1% of the market value of executed orders" |
| hours | "Trading in Fidelity Crypto® accounts is available 23 hours a day, from 1 a.m. ET until midnight" |
| cash cap | "you can buy crypto with up to 95% of your available cash when placing buy orders in coin amounts" |

The fee is a field now and was a spread before, which is what `FILL_FEE_FIELD`
exists to read: "Transaction records for trades executed before December 4, 2025,
won't show a separate fee because the 1% fee was previously included in the price
as a spread."

`CITED_VENUE_SESSIONS` takes **no** crypto row, and the absence is not a guess.
Twenty-three hours from 1 a.m. ET is neither `SESSION_CONTINUOUS` nor
`SESSION_US_EQUITY`, and citing either would claim hours the venue does not
publish. That is the reading the Schwab unit established.

**FIDD is a stablecoin and it records as crypto.** Quoted whole: "The Fidelity
Digital Dollar (FIDD) is a stablecoin pegged 1:1 to the US dollar and issued by
Fidelity Digital Assets as an ERC-20 token on the Ethereum network."
`CITED_VENUE_BASE_SECTORS` takes `("fidelity", "FIDD")` as crypto, the reading it
already takes for gemini's `USD1` and bitfinex's dollar stablecoin. No fidelity symbol needs
`STABLECOIN_DENYLIST` in `src/exchange/market_inspector_fetcher.py`, which denies
a quote leg and not a base.

### commodities — a physical market with its own published mechanics

This is the only physical market in the tree. Fidelity sells gold, silver,
platinum and palladium as coins and bullion bars, and its own table publishes
every mechanic:

| mechanic | the venue's own words |
| --- | --- |
| step | "Order quantity Whole ounces, or whole numbers of coins" |
| hours | "Order hours 8:00 a.m.–3:00 p.m. ET (limited due to volatility in the precious metals market)" |
| minimum | "Minimum initial investment $2,500" |
| route | "Call us at 800-544-6666 to buy precious metals or to learn more" |

The published fee table, both sides:

```
Buying   $0–$9,999  2.90%   $10,000–$49,999  2.50%   $50,000–$99,999 1.98%   $100,000+ 0.99%
Selling  $0–$49,999 2.00%   $50,000–$249,999 1.00%   $250,000+       0.75%
```

Sixteen products are named by fine content, from a 1⁄10 oz Gold American Eagle to
a 1,000 oz Silver Bullion Bar. `CITED_UNIT_RULES` takes `WHOLE_UNITS`, and
`src/trading/scrumming/sizing.py, in sector_variant` selects
`VARIANT_WHOLE_UNIT`, which `VARIANTS_BUILT` holds.
`CITED_VENUE_SESSIONS` takes no commodities row for the same reason crypto takes
none: an 8:00–15:00 window is neither declared word.

The $2,500 minimum sits far above `WHOLE_UNIT_POSITION_MINIMUM` of two units at a
gold price, so the venue's own dollar minimum is the binding floor rather than the
platform's unit minimum.

Commodities also reaches the equity route as a fund share, which is the reading
the E\*TRADE unit landed, so the sector holds two kinds of market on one venue.

### forex — no, and it is the first "no" in eight venues

Fidelity lists no currency market for a retail customer. Over the 53 pages,
888,215 characters: `forex` names **3** and all three sit on
`capitalmarkets.fidelity.com`; `FX` **0**; `currency pair` **0**; `spot forex`
**0**. Over the 3,203 URLs on its own retail sitemap, `forex` names **0**.
Positive controls on the same corpus: `ETFs` 321, `stocks` 278.

The three hits are an institutional division, quoted whole:

> "Fidelity Capital Markets® (FCM) provides innovative trading and technology
> solutions, and execution services across multiple asset classes for
> institutional investors. Our offerings include a suite of electronic brokerage
> products for equities, options, prime brokerage, securities lending, fixed
> income, FOREX, and underwriting for municipal bonds and bank issued brokered
> CDs."

> "Fidelity Capital Markets is a division of National Financial Services LLC,
> Member NYSE, SIPC"

FCM names its own customers — "asset managers, hedge funds, family offices,
endowments" — and publishes no spec, no onboarding and no route: every path on
that host answers 404 at the same 25,655 bytes.

The one currency surface a retail customer reaches is a wire, not a market:

> "The amount of currency you request is transferred in-kind (e.g., euros to
> euros) between financial institutions. Transfers are processed as a wire via
> the Society for Worldwide Interbank Financial Telecommunications (SWIFT)."

Fifteen currencies are listed and the page's own instruction is "You'll need to
contact a Fidelity International Trader at 800-544-2976 to complete the
transaction." No price, no pair, no quote, no order. The second surface is
settlement on an international stock: "Trade in 25 countries and exchange between
16 currencies", where the market is the foreign share.

`EXTRA_VENUE_CLASSES` offers fidelity under no forex row, and it should not.

### futures_perps — no

Fidelity sells no futures. `futures` names 26 of the 888,215 characters and not
one is a product: the hits are a learning article titled "Using futures as an
indicator", the SIPC notice that "commodity futures contracts and precious metals"
are not SIPC-eligible, and index-futures prose inside that article. `perpetual`
names **0**.

Four enumerations of Fidelity's own products were read and not one names a
futures market or a currency market: the Investment Accounts & Products page, the
site navigation on all 50 pages ("`Stocks, ETFs, Crypto | Mutual Funds | Fixed
Income, Bonds & CDs | Options | IPOs | Annuities`"), the Trading section's
Investment Choices sub-navigation (five links: stock trading, options trading,
gold-silver-platinum, international investments, investment research), and the
commissions table (five product rows: Stocks, Options, ETFs, Bonds and CDs,
Mutual Funds).

Over the 3,203 URLs on its own retail sitemap `futures` names 1 and it is that
article. Over Fidelity Institutional's own 9,670 URLs it names 1 and that is a
managed-futures strategy paper. Every other broker in this rhythm published a
futures product table with symbols and tick sizes — E\*TRADE 91 codes, Schwab
139, tastytrade 68, Webull 22. Fidelity publishes none.

### The fee per fill, per sector

| sector | the venue's own figure |
| --- | --- |
| stocks, indices | "$0 commissions for online US stock, ETF, and option trades", plus on every sale "an additional assessment fee that ranges from $0.01 to $0.03 per $1,000 of principal" |
| crypto | "1% of the market value of executed orders", buy and sell |
| commodities | the percentage table above, 2.90% down to 0.99% buying and 2.00% down to 0.75% selling |

A professional tier is published too: "$0.001 per share rounded up to the nearest
$0.01 on a per order basis" for a "Professional Equity Trader".

### The four figures, and all four are not established

Realised profit, the fee total, the cost basis and the unrealised figure each sit
behind the log-in. There is no published record schema to read any of them from,
so this unit reports all four as **not established**, never as absent. Robinhood
publishes none, Alpaca settles three, Interactive Brokers publishes all four,
Webull three, Schwab is unestablished — Fidelity is the second unestablished, and
for a different reason: Schwab has a route it will not document, Fidelity has no
route.

### The paged ledger, and the walk this unit did not write

Fidelity publishes no ledger route, no page size and no continuation token.
`PUBLISHES_FILL_HISTORY` reads False and **no walk is written at all**, which is
the reading the Schwab unit established: a walk with no published cap reads a
short page as the end of the history, and that defect cost Alpaca 150 fills and
tastytrade 261 rows.

### US-person eligibility, read from the venue's own per-state table

The footer of **50 of the 53 pages** reads "This is for persons in the US only."
No state is refused for any product.

The crypto page is a per-state table and the table was read rather than a window:
**50 of 50 states** carry their own paragraph, and every one of the 50 reads that
"Fidelity Digital Assets® provides custody and trading of cryptocurrencies in
Fidelity Crypto® accounts". New York is **not** refused, unlike Schwab and
Crypto.com. Hawaii, Ohio, Arizona, Louisiana and Nevada are not refused. The
control is an invented state name, which the same instrument answers False for,
so a missing paragraph would have been seen.

The only exceptions are the summary clause, quoted whole:

> "Fidelity Crypto® for IRAs currently isn't available in California or Oregon,
> and customers in Oregon can't buy, sell, or deposit" [one of its coins]. "Fidelity
> Crypto® and Fidelity Crypto® for IRAs currently aren't available in Guam,
> Puerto Rico, U.S. Virgin Islands, or outside the U.S."

California and Oregon close the **IRA** and not the account, and Oregon drops one
of the five coins. The positive control is a page that does refuse a state: the
same instrument finds "Forex accounts are not available to residents of Ohio or
Arizona" on Schwab's own forex page, 200 at 451,404 bytes, where the same phrase
names **0** of Fidelity's 53 pages.

One eligibility rule is a dollar and not a place: the metals desk needs $2,500.

### The ticker collision on Fidelity

Every Fidelity symbol outside the crypto ticket is a security, so `NOK` is
Nokia, `AMD` is Advanced Micro Devices and `COP` is ConocoPhillips. No currency
leg exists in any route because no route exists: `currency pair` names **0** of
888,215 characters. The five crypto symbols are four coins and FIDD, and FIDD is
the one that needs a reading, which it takes on its base.

### Products placed once, neither over- nor under-refused

Six words in Fidelity's own enumeration name no sector this platform draws:
Options, Mutual funds, Fixed income bonds & CDs, Annuities, IPOs and Alternative
investments. `src/stocks/fidelity_connector.py, in order_refusal` refuses a
record naming any of the six by name.

This unit does not over-refuse. A commodity ETP and an index ETF are equity
shares and belong in commodities and indices, which is the E\*TRADE reading. The
physical metals belong in commodities even though they are not securities,
because the sector is the product and not the wrapper. A mutual fund is excluded
from the equity shape by the venue's own words — "Fund shares are priced daily
after the close of the market" and "We do not accept limit orders for mutual
funds" — and its ticket takes a cash amount, which is `VARIANT_CASH_AMOUNT`.

### A sentence on this page about another venue, and whose words it is

Fidelity's own Compare Online Brokers table states "E\*TRADE does not offer
fractional share trading". That is Fidelity's claim about a competitor, and
E\*TRADE's own Fractional Shares FAQ contradicts it: "Yes, E\*TRADE now offers
fractional shares in listed Reg-NMS securities." The venue's own words govern its
own venue, so the E\*TRADE row on this page stands as the E\*TRADE unit read it
and this sentence is recorded and not acted on.

### The eight connections, after

```
1  a connector exists and is registered   src/stocks/fidelity_connector.py, in FidelityConnector; BROKER_CONNECTORS now holds 8 ids
2  offered under every sector it serves    not offered on any tab, 0 of 4
3  the operator can enter its credentials  not offered: known_venues holds no fidelity id, and no Add form offers it
4  a Start press builds its connector      broker_connector_class answers the class, and the session refuses by name
5  its market rules record on connect      12 records composed, all 12 carrying a sector; the Start press does not reach them, because no session can open
6  its orders carry the venue's shape      the published absence; place_order raises it and six product words are refused by name
7  a built variant selects                 all four sectors name a variant VARIANTS_BUILT holds
8  its gate decisions log under it         trade/gate/fidelity/<sector>/gate.log for all six
```

`src/stocks/broker_base.py` and `src/stocks/broker_exchange.py` take **no
change**, as with Webull and E\*TRADE. `BrokerBase.SECTORS_SERVED` is left empty
on purpose: a narrowed set would route a bot on a sector outside it down the
crypto path, and ccxt 4.5.85 carries no `fidelity`, so the bot would fail with no
sentence. `asset_class_surface.EXTRA_VENUE_CLASSES` is what narrows the screen.

Row 5 is the one row that reads built in the data and unreachable on the screen,
and the reason is named: `MainWindow._connect_broker_for_bot` returns before
`_read_broker_markets` when the session does not open, and Fidelity's session can
never open. The 12 records are driven directly instead, and they write a rule row
and a sector per market with no host contacted.

### The paper route on Fidelity, and what it is

`HAS_PAPER_ROUTE` is False. Fidelity publishes no API host at all, so it
publishes no sandbox one either, and `MainWindow._open_broker_session` opens a
live session that then refuses by name.

### The Fidelity verdict, per sector

| sector | verdict | the cost |
| --- | --- | --- |
| stocks | yes-if | an order route Fidelity publishes nowhere; the product and its rules are fully published |
| crypto | yes-if | the same absent route; a Fidelity Crypto account, which any US customer outside three territories can open |
| commodities | yes-if | the same absent route; the metals desk takes the order by telephone and needs $2,500 |
| indices | yes-if | the same absent route; the sector's order is an index fund share |
| forex | **no** | the venue lists no currency market for a retail customer |
| futures_perps | **no** | the venue lists no futures market at all |

Four yes-if and two no, and **not one yes** — the only venue in the eight with
none. Each yes-if is a yes-if and not a no because the door exists: the operator
can trade all four sectors at Fidelity today, by hand, inside its own
applications. What is missing is a route a program may call, and only Fidelity
can publish it. No field name is guessed for any of them.

The fullest tier is what the code is built against, and on this venue the fullest
tier is still a log-in: a brokerage account with fractional trading enrolled, a
Fidelity Crypto account, and the metals desk, each of which the operator opens
once. None of the three opens a program route.

The arithmetic, offered against actionable, driven with the home redirected and
no venue contacted: the screen offered **1** sector and the venue serves **4**, a
difference of **3** — crypto, commodities and indices. Fidelity was the narrowest
row in the tree and this unit widens it by three. The screen over-offers nothing:
forex and futures_perps stay absent because the venue lists no product. After
this unit the offered set is 4, `broker_serves_sector("fidelity", …)` answers True
on all six so every sector takes the broker route and reads the named refusal, and
of the four offered, **0** reach an order route and **4** are refused with the
venue's own absence as the reason. Before this unit
`broker_serves_sector("fidelity", …)` answered False on all six, because
`BROKER_CONNECTORS` held no `fidelity` row at all.

### Not offered on any tab

Fidelity is not offered on any sector tab, in any Add Exchange list or in any bot
wizard, in the Qt build or the React build. It publishes no order route that a
program can call, on any host and for any sector, so a program can trade nothing
there.

```
src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES        no "fidelity" member
src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES  no "fidelity" row
src/gui/main_tabs/asset_class_surface.py, in venue_classes        no sector for "fidelity"
```

Each list was read with the home redirected, nothing recorded, and one stored
entry for each venue id. Every list that offers a venue lost Fidelity and kept
every other venue in the same order.

| Sector | Venues listed | Was |
| ------ | ------------- | --- |
| Crypto | 21 | 22 |
| Stocks | 17 | 18 |
| Commodities | 20 | 21 |
| Forex | 15 | 15 |
| Indices | 15 | 16 |
| Futures / Perps | 17 | 17 |

The first-run wizard offers 23 venue ids, where it offered 24.

The connector and the sizing rows stay. A saved bot whose venue is Fidelity still
takes the broker route when it starts, and reads the venue's own refusal.

```
src/stocks/alpaca_connector.py, in BROKER_CONNECTORS            "fidelity": FidelityConnector
src/stocks/alpaca_connector.py, in broker_serves_sector         True for "fidelity" on all six sectors
src/stocks/fidelity_connector.py, in FidelityConnector.connect  False, with ORDER_ROUTE_UNPUBLISHED
```

OVERTAKEN, quoted whole:

> `venue_classes("fidelity")` now answers crypto, stocks, commodities and indices.

OVERTAKEN, quoted whole:

> `asset_class_surface.EXTRA_VENUE_CLASSES` is what narrows the screen.

OVERTAKEN, quoted whole:

> After this unit the offered set is 4, `broker_serves_sector("fidelity", …)`
> answers True on all six so every sector takes the broker route and reads the
> named refusal, and of the four offered, **0** reach an order route and **4** are
> refused with the venue's own absence as the reason.

True today: no list offers Fidelity, and the broker route still answers True on
all six sectors, so a saved bot reads the named refusal. An entry stored for
Fidelity sits on no trading layer, and the Settings Exchanges page still draws it
in every sector, so Remove Selected can delete it.

## 2026-10-11 — a tokenised stock trades in a fraction of a share, and the venue publishes the step

`Whole Unit Scrumming` is the variant for a market that cannot be bought or sold
in a fraction of a unit. A tokenised stock takes a fraction on 3912 of the 4562
markets the seven tokenised-stock venues list, and every one of those venues
publishes a size step per market.

The 650 that take a whole unit are mostly contracts: 409 MEXC stock contracts,
155 KuCoin equity perpetuals, 16 OKX equity contracts and 4 Crypto.com equity
perpetuals, which is 584, plus 66 bitget spot markets. 584 + 66 = 650. Every spot
market on the other six venues takes a fraction.

Read on 2026-10-11 from each venue's own credential-free instrument route and its
own published pages, with the home directory redirected. No credential was sent.
No order was placed, priced, amended, previewed or cancelled.

### The step each venue publishes

| venue | the field | markets listed | step a fraction | step a whole unit | step not published |
| --- | --- | ---: | ---: | ---: | ---: |
| okxus | `lotSz` | 143 | 143 | 0 | 0 |
| okx | `lotSz` | 408 | 392 | 16 | 0 |
| bitget | `quantityPrecision` | 3141 | 3075 | 66 | 0 |
| kucoin spot | `baseIncrement` | 5 | 5 | 0 | 0 |
| kucoin perpetual | `lotSize` | 155 | 0 | 155 | 0 |
| gemini | nothing | 0 | 0 | 0 | 0 |
| mexc spot | `baseAssetPrecision` | 167 | 167 | 0 | 0 |
| mexc contract | `volUnit` | 409 | 0 | 409 | 0 |
| cryptocom | `qty_tick_size` | 134 | 130 | 4 | 0 |
| **total** | | **4562** | **3912** | **650** | **0** |

4562 = 3912 + 650 + 0. MEXC's `Tokenized Stocks` plate and its `Pre-IPO` plate
share 0 markets, so no market is counted twice. The corpus moves while it is
being read: OKX's stocks category served 408 markets at this count and 409 at a
later read the same day.

Each count is pinned to the corpus its route served that day: okx 4527 markets,
okxus 1160, bitget 4603 instrument rows across five categories, kucoin 1660 spot
markets and 691 contracts, gemini 347 markets, mexc 1881 spot markets and 1197
contracts, cryptocom 988 markets.

### The route that reads it

```mermaid
flowchart TD
    A[the venue's instrument route] --> B[MarketRules.amount_increment]
    B --> C{recorded_unit_rule}
    C -->|step below one unit| D[FRACTIONAL_UNITS]
    C -->|step one unit or more| E[WHOLE_UNITS]
    C -->|no step published| F[None]
    F --> G[CITED_UNIT_RULES, through unit_rule]
    D --> H[market_unit_rule]
    E --> H
    G --> H
    H --> I[sized_order sizes the amount]
    H --> J[sector_variant names the variant]
```

`src/trading/scrumming/sizing.py, in recorded_unit_rule` reads the recorded step
and `src/trading/scrumming/sizing.py, in market_unit_rule` answers it ahead of
the `CITED_UNIT_RULES` row, so the venue's own step governs every market it is
published for.

### The variant each market selects

Driven at a reference price of 100, against one real market per venue:

| venue | market | `market_unit_rule` | `sector_variant` | `variant_holds_market` |
| --- | --- | --- | --- | --- |
| okx | `XAAOI/USDT` | fractional | Stock Scrumming | True |
| okxus | `XAAPL/USDT` | fractional | Stock Scrumming | True |
| bitget | `RLBTYB/USDT` | whole | Whole Unit Scrumming | True |
| kucoin | `AAPLX/USDT` | fractional | Stock Scrumming | True |
| kucoin | `AAOI/USDT:USDT` | whole | Whole Unit Scrumming | True |
| mexc | `AALON/USDT` | fractional | Stock Scrumming | True |
| mexc | `AALSTOCK/USDT:USDT` | whole | Whole Unit Scrumming | True |
| cryptocom | the AAOI perpetual in dollars | fractional | Stock Scrumming | True |

Driven over all 4562 markets at the same reference price, against the reference
scrum excess in `src/trading/scrumming/sizing.py` of 17.50:

| venue | markets | Stock Scrumming | Whole Unit Scrumming | held | refused |
| --- | ---: | ---: | ---: | ---: | ---: |
| okx | 408 | 391 | 17 | 405 | 3 |
| okxus | 143 | 140 | 3 | 140 | 3 |
| bitget | 3141 | 2554 | 587 | 2588 | 553 |
| kucoin spot | 5 | 5 | 0 | 5 | 0 |
| kucoin perpetual | 155 | 0 | 155 | 155 | 0 |
| mexc spot | 167 | 167 | 0 | 167 | 0 |
| mexc contract | 409 | 0 | 409 | 409 | 0 |
| cryptocom | 134 | 130 | 4 | 134 | 0 |
| **total** | **4562** | **3387** | **1175** | **4003** | **559** |

3387 + 1175 = 4562, and 4003 + 559 = 4562. Every market selects a variant
`src/trading/scrumming/sizing.py, at VARIANTS_BUILT` holds, and 559 of them are
still refused for a second reason:
`src/trading/scrumming/sizing.py, in untradeable_reason` names
`WHOLE_UNIT_STEP_IS_A_FRACTION` on all 559 and on no other market. The market's
smallest order costs more than the excess, so `Whole Unit Scrumming` selects, and
the market's step is a fraction, so that variant cannot size it.

The refusal is a minimum measured against the excess and not a tokenised-stock
rule. 553 of the 559 are bitget markets: 552 publish a `minOrderAmount` of 20
USDT and one publishes 28, against a reference excess of 17.50.
`src/trading/scrumming/sizing.py, in smallest_order_usd` takes the venue's
minimum cost where it is the larger figure, so those 553 refuse at every price.

The other 6 are an artefact of the uniform reference price. They are the three
OKX and three OKX US spot markets publishing `minSz` `1` with a fractional
`lotSz`, and at the prices OKX serves for them they are held: `XGPRO/USDT` quotes
1.19 and `XXIAOMI/USDT` quotes 3.16, so the smallest order is under the excess and
`tradeable_answer` reads `can size a scrum`. `XAMC/USDT` answers
`No market data available`, the venue's own `preopen` state. Driven again at each
market's own served price, the refusal count is 553 and every one is a bitget
market.

OVERTAKEN, quoted whole:

> `src/trading/scrumming/sizing.py, in smallest_order_usd` takes the venue's
> minimum cost where it is the larger figure, so those 553 refuse at every price.

True today: the excess varies per bot.
`src/trading/bot_container.py, in guarded_place_order` passes the asking bot's
own excess, which `src/trading/scrumming/sizing.py, in bot_scrum_excess_usd`
answers from that bot's Target Balance and interval.

And the 553 refuse below a 28 dollar excess, not at every price. Driven again
over the same bitget market list at each market's own served price, counting
what `src/trading/scrumming/sizing.py, in tradeable_answer` answers:

| Excess driven | bitget markets answering `cannot size a scrum` |
| ---: | ---: |
| 2.00 | 2807 |
| 10.00 | 588 |
| 17.50 | 587 |
| 20.00 | 1 |
| 28.00 | 0 |

An excess of 20.00 is a 400 dollar Target Balance at a 5% interval, and 28.00 is
560 dollars at the same interval. The one market still refused at 20.00 is the
one publishing a 28 USDT minimum.

A published minimum order value is also not a fractional-unit rule. Every venue
publishes one, including the crypto venues this platform already trades.
Counted over each venue's own public market list:

| Venue | Markets | Minimum order value published | Published above 17.50 |
| --- | ---: | ---: | ---: |
| coinbase | 1156 | 1156 | 0 |
| kraken | 1460 | 1460 | 10, all at 50.00 |
| bitget | 4265 | 4139 | 587 |

Driven through `src/trading/scrumming/sizing.py, in tradeable_answer` at each
market's own served price against the 17.50 figure, 37 coinbase markets and 15
kraken markets answer `cannot size a scrum`. The kraken set is 10 markets
quoted in yen at a 50.00 minimum and 5 whose own minimum amount costs more at
the served price. 52 crypto markets on the two venues this platform already
trades fail the same test, so the test is about the excess figure and not about
tokenised stocks.

A second reading at each market's own served price cannot replace the one above,
because `fetch_tickers` served no price for 1178 of the 4562 markets — 409 mexc
contracts, 332 bitget perpetuals, 274 okx contracts, 155 kucoin perpetuals and 8
okx US spot rows — and `tradeable_answer` answers `size rules not read` with no
price, which is neither verdict. The uniform reference price is the instrument
that reads every market the same way.

### What each venue's own words add

OKX's own documentation defines the field: "lotSz String Lot size ... If it is
SPOT / MARGIN, the value is the quantity in base currency." Its Unified Tokenized
Stock Trading Terms and Conditions name the other one: "Instruments are priced
per share (Scaled Quantity), aligned to a tick size of" $0.01; "Minimum order
size (minSz) is determined by OKX and may be updated from time to time." The word
"fractional" appears 0 times on that page, so the published `lotSz` is the whole
of the venue's answer.

Bitget's own page defines its field as "Quantity precision, the number of decimal
places allowed for the quantity". A `0` is no decimal place, which is the whole
unit on its 66 spot stock markets. The same page states that its spot minimum
quantity is published elsewhere: "minOrderQty String Minimum order quantity, in
terms of the base coin. Only for futures; for spot/margin see Trading Rules."

Gemini publishes no step because it publishes no stock market. Its own stocks
page reads: "Stocks are currently available in the Gemini UI. API trading and
developer documentation are coming soon." That is unestablished rather than
whole, and the count that shows it is 0 markets.

MEXC's `baseSizePrecision` reads `0` on all 165 markets of its `Tokenized Stocks`
plate. A published zero is not a step, and
`src/trading/scrumming/sizing.py, in recorded_unit_rule` answers None on a step
of zero or less, so the decimal count carries the answer.

### A whole contract over a fractional share

MEXC's 409 stock contracts and KuCoin's 155 equity perpetuals take a whole number
of contracts, and each contract stands for a fraction of a share. MEXC publishes
`contractSize` `0.01` on 226 of the 409, `0.001` on 102, `0.1` on 55, `0.0001` on
15, `1` on 7 and `0.00001` on 4; KuCoin publishes `multiplier` `0.01` on all 155.
`src/trading/scrumming/sizing.py, in contracts_for_units` turns a share count
into that contract count, so a whole-contract step still buys a fraction of a
share.

### What this reading changes in the code

Nothing. `src/trading/scrumming/sizing.py, at CITED_UNIT_RULES` answers only
where a market's own record published no step, and 0 of the 4562 markets
published no step, so a row for any of these seven venues would never fire while
a record is read. The table holds the same 45 pairs with the same 45 values
before and after.

### The controls

- A real OKX spot market's rules, copied with the step set to `1.0`, read `whole`
  and selected `Whole Unit Scrumming`. The same copy with the step, the minimum
  amount and the minimum cost removed read None, and
  `src/trading/scrumming/sizing.py, in sized_order` answered zero units with the
  refusal "no size rule for the pair".
- A real KuCoin equity perpetual's rules, copied with the step set to `0.001`,
  read `fractional` and selected `Stock Scrumming`. A real MEXC stock contract's
  rules, copied with the step set to `0.01`, read the same pair.
- Gemini's zero is not a blind instrument: the same reading over all 347 Gemini
  markets reported 345 fractional and 2 whole, the two being one crypto base's
  perpetuals in GUSD and in a dollar stablecoin.
- Bitget's 66 is not a rounding: its 3141 stock rows were joined to a ccxt market
  record by venue symbol id with 0 unmatched, and the recorded step read back
  `1.0` on exactly the 66 rows whose `quantityPrecision` is `0`.
- 0 of the 469 MEXC Stock-zone contracts publishes a `volUnit` other than `1`.

### The reach, recorded and not acted on

OKX INC's own terms require the holder to warrant that "you are not located in,
incorporated in, or current resident of the United States". The sector stays
offered, because a holder with access may use it. Nothing is blocked, hidden or
refused.

### Sentences on this page this entry overtakes

OVERTAKEN, quoted whole:

> So the 135 markets the stocks sector holds on this
> venue are products the venue's own terms forbid that account to hold.

True today: OKX US lists 143 tokenised stocks, not 135. The terms clause and the
sector reading are unchanged.

OVERTAKEN, quoted whole:

> | stocks | 135 | tokenised shares and funds under 109 codes, all stepping in fractions |

True today: 143 markets, and "all stepping in fractions" is confirmed — 143 of
143 publish a `lotSz` below one unit.

OVERTAKEN, quoted whole:

> | stocks | 0 | 400 |

True today: OKX lists 408 markets in its stocks category, 143 spot, 190 swap and
75 dated.

OVERTAKEN, quoted whole:

> The 135 are tokenised equity spot pairs, named with an `X` prefix — `XAAPL-USDT`
> is Apple and `XAMZN-USDT` is Amazon — and the 262 are equity contracts, so the
> stocks sector gains its markets from two product lines at once.

True today: 143 are tokenised equity spot pairs and 265 are equity contracts. The
`X` prefix and the two product lines are unchanged.

OVERTAKEN, quoted whole:

> | stocks | 164 spot, 398 contract | spot route; contract route under maintenance | same | same | same | Stock Scrumming |

True today: 167 spot and 409 contract. The 167 spot markets select Stock
Scrumming and the 409 contracts select Whole Unit Scrumming, because the venue
publishes `volUnit` `1` on every one.

## A stock order on the exchanges that list stock tokens, and on three brokers

Each venue's order call was read from its own reference on 2026-12-24. One scrum
and one fold of each stocks-sector variant passed the real order path to the
point where the request leaves, and a stand-in recorded each request and sent
nothing. Every rule a venue sets for a stock token order lives in that venue's
one order form.

Code: `src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS`; `src/exchange/ccxt_connector.py, in StockOrderForm`

### Two lists of stock markets that ccxt's own load leaves out

The library's market load does not ask for Binance's equities or for Kraken's
xStock pairs. The connector now reads both lists, marks each record a stock, and
adds it to the market list the order path reads:

```
binance   GET /sapi/v1/equity/market/exchangeInfo      price step 0.01
kraken    GET /0/public/AssetPairs?aclass_base=tokenized_asset
```

Binance's Place Equity Order page gives a price "Maximum 2 decimal places", so
each Binance equity record takes a price step of 0.01. Kraken's tradable pairs
page gives the class "tokenized_asset = tokenized asset pairs, i.e. xStocks".
Driven on the old code, neither list loaded a market. Driven now, both load.

Code: `src/exchange/ccxt_connector.py, in VENUE_STOCK_MARKET_READS`; `src/exchange/ccxt_connector.py, in fetch_stock_markets`

### Binance

The Place Equity Order page takes a client id of 32 to 36 characters, and the
program's own id holds 21. An equity order now carries that id with its own hash
added, 32 characters, so one decision keeps one id.

The page names the time in force and the session a limit order takes: "DAY
(default) / GTC. GTC is only supported for LIMIT orders; a fractional-share GTC
order must be paired with tradingSession = EXTENDED or 24H." The equity record's
own flags pick the session, and a market order names none:

```
overnightSupported true      tradingSession 24H
extendedSession true         tradingSession EXTENDED
neither                      tradingSession RTH
limit order                  timeInForce GTC, or DAY for a fraction in RTH
immediate-or-cancel buy      a DAY limit, since the page names no IOC
market sell                  quantity
market buy                   notional
```

A whole-share market buy needs a price taken from a book, and Binance publishes
no book for an equity. So that buy is refused before it is sent.

Code: `src/exchange/ccxt_connector.py, in equity_client_id`; `src/exchange/ccxt_connector.py, in binance_stock_fields`

### Bitget

The Reality Trading Guide states that "The regular UTA Place Order and Cancel
Order endpoints and the WebSocket place-order/cancel-order channels now support
Reality trading pairs". The Place Order page names a separate Reality route,
open to whitelisted accounts alone, and the library sent every stock token order
there. A stock token order now goes to the regular route:

```
before   POST /api/v3/trade/place-reality-order
after    POST /api/v3/trade/place-order     category SPOT
```

The page gives the size of a spot market buy in "quote coin", so a market buy
names its cost. A stock token's book is served to whitelisted keys alone, so a
whole-share market buy, which needs a book, is refused before it is sent.

Code: `src/exchange/ccxt_connector.py, in stock_route_order`

### Kraken

Add Order states that `asset_class` "is required on requests for non-crypto
pairs, i.e. use `tokenized_asset` for xStocks". Get Ticker Information, Get Order
Book and Get OHLC Data each state the same. Every xStock order, ticker, book and
candle read now carries it. The free-text client id of 18 characters is
unchanged.

Code: `src/exchange/ccxt_connector.py, in CCXTConnector._stock_params`

### KuCoin

The spot Add Order page names `POST https://api.kucoin.com/api/v1/hf/orders`.
The library sent each spot order to a route the current reference does not
document. Every KuCoin spot order now takes the documented route, a crypto spot
order as well.

Code: `src/exchange/ccxt_connector.py, in EXCHANGE_OPTIONS`

The futures Add Order page names `POST https://api-futures.kucoin.com/api/v1/orders`,
and its example body carries a margin mode and a leverage. Every KuCoin contract
order, in every sector, takes that route with the bot's margin mode and leverage.
A cross order first sets its cross leverage through Modify Cross Margin Leverage.

Code: `src/exchange/ccxt_connector.py, in kucoin_margin`; `src/exchange/ccxt_connector.py, in CCXTConnector.place_order`

### OKX and OKX US

OKX's Place order section was read from the page's own served bytes. It takes
`tdMode` cash on a spot order and a client id of "up to 32 characters", and its
batch route takes the same fields as an array. OKX's spot and contract orders
match it unchanged. An OKX US order into a tokenised stock is refused before it
is sent, as the OKX US section above states.

### MEXC

The venue's own Place Order page names the contract route the library sends to,
and it carries no notice of maintenance. A spot order matches its reference. A
contract order the library builds does not match the page in three fields:

```
a sale              side 3, "open short"      the page names 4, "close long"
a market order      type 6                    the page lists types 1 to 5
an opening order    no leverage               "must be provided when opening a position"
```

These three fields are shared by every MEXC contract. So every MEXC contract
order, in every sector, is refused before it is sent, and the refusal names the
three fields.

Code: `src/exchange/ccxt_connector.py, in MEXC_CONTRACT_REFUSAL`; `src/exchange/ccxt_connector.py, in order_refusal`

### Gate.io and Crypto.com

Neither reference could be read. Gate.io's served its overview and change log
and no spot order table, and its Markdown archive answered 403. Crypto.com's
served only its title. Each order goes as the library builds it, and its form is
not established.

### E*TRADE, Webull and Robinhood

None of the three names a price step on its own pages. 17 CFR 242.612, read at
law.cornell.edu on 2026-12-24, sets the step a broker may accept for an NMS
stock: $0.01 at and above $1.00, or $0.005 where the stock's quoted spread
qualifies, and $0.0001 below $1.00. A whole cent is a valid step for every stock
at and above $1.00. An equity limit price now moves to the cent, and to the
hundredth of a cent below $1.00:

```
20.123456    ->  20.12
0.51234567   ->  0.5123
500.123456   ->  500.12
```

Robinhood serves its order schema only after sign-in, so its order form is not
established. A Robinhood record that names no price step takes the same steps.

Code: `src/stocks/broker_base.py, in US_EQUITY_PRICE_TIERS`; `src/stocks/etrade_connector.py, in asset_rules`; `src/stocks/webull_connector.py, in asset_rules`; `src/stocks/robinhood_broker.py, in asset_rules`

## 2026-10-16 — a recorded market carries the venue that clears it

A market's clearing venue is the house that settles the trade. It decides
whether an order can fill at all, before any size, price or order type matters.
Two of the sixteen wired venues publish it, and a recorded market now carries
the word the venue published.

### What each venue publishes

Read on each venue's own credential-free public endpoint.

| venue | the key it publishes | rows carrying it |
| --- | --- | --- |
| coinbase | `product_venue` | 1156 of 1156 |
| kraken | `execution_venue` | 1461 of 1461 |
| bitfinex, bitget, bitstamp, cryptocom, gateio, gemini, huobi, kucoin, mexc, okx, okxus, poloniex | none | 0 |
| binance | none, read on its public data host | 0 of 3729 |
| bybit | not read; three hosts answered HTTP 403 | — |

`src/exchange/ccxt_connector.py, in MARKET_RECORD_KEYS` holds each venue's own
key, and each market is read under its own venue's key. A venue with no key
there reads no clearing venue.

Four fields on other venues name a nearby thing and are not a clearing venue.
`settleCcy`, `settleCoin`, `settleCurrency` and `settlement_date` name the
currency or the day a contract settles in. `tradable` and `tradableStartTime`
name whether and when a product trades. kucoin's `sourceExchanges` names the
exchanges its index price is drawn from.

### The words coinbase publishes

| `product_venue` | `future_product_details.venue` | rows | what it is | `trading_disabled` |
| --- | --- | --- | --- | --- |
| CBE | none | 925 | Coinbase Exchange, spot | false 917, true 8 |
| CCM | none | 1000 | Coinbase Capital Markets, equities | false 1000 |
| FCM | `cde` | 100 | Coinbase Financial Markets, US dated contracts | false 100 |
| INTX | `neptune` | 131 | Coinbase International Exchange, perpetuals | true 131 |

The venue's own tradability flag separates the four. CBE carries 917 tradable
rows and 8 the venue halted, CCM carries 1000 tradable rows and none halted, and
FCM carries 100 tradable rows and none halted. All 131 INTX rows read
`trading_disabled` true, and INTX is the one word with no tradable row. The 8
are individual spot pairs the venue halted, which is a per-product state and not
a venue; `src/exchange/ccxt_connector.py, in is_listed_market` already drops
them.

Every one of the 1000 CCM rows reads `view_only` false, 972 read `buy_enabled`
true and all 1000 read `sell_enabled` true, so the equity sector clears on a
venue this platform's order path reaches.

kraken publishes one word, `international`, on every one of its 1461 rows, so it
names its clearing house and separates no row.

### Where the field lives

`src/exchange/base.py, in MarketRules` carries `clearing_venue` beside the
venue's other published mechanics. `None` is a venue that published nothing.

`src/exchange/ccxt_connector.py, in market_clearing_venue` reads it off one
loaded market record, and `src/exchange/ccxt_connector.py, in market_rules`
places it in the rule set. `src/exchange/market_record.py, in VenueRead.run`
records it through `record_venue` at each read of the venue's markets, so the
Simulator and the Paper Trader read it with no venue call.

`src/exchange/market_rules_store.py, in TEXT_RULE_FIELDS` names it as a recorded
text rule, and `src/exchange/market_rules_store.py, in recorded_rules` reads it
back. A row recorded before the field holds no such key and answers `None`.

### What the order path does with it

`src/trading/scrumming/sizing.py, in CITED_VENUE_CLEARING_REACH` holds the
clearing venues each venue's own order path reaches: `CBE`, `CCM` and `FCM` on
coinbase, `international` on kraken. A venue with no row there publishes no
clearing venue, so nothing is compared and nothing is refused.

`src/trading/scrumming/sizing.py, in clearing_refusal` answers the sentence, and
`src/trading/bot_container.py, in guarded_place_order` raises it before the size
shape is read, before the step, and before a client order id is derived. The
refusal names the clearing venue.

```mermaid
flowchart TD
    A["coinbase product_venue<br/>kraken execution_venue"] --> B["market_clearing_venue"]
    B --> C["market_rules"]
    C --> D["MarketRules.clearing_venue"]
    D --> E["record_venue, into market_rules.json"]
    E --> F["recorded_rules"]
    F --> G["clearing_refusal"]
    G --> H["guarded_place_order refuses"]
    G --> I["market_reason, on the wizard page"]
```

### What the operator sees

`src/gui/main_tabs/bot_wizard_surface.py, in market_reason` answers the clearing
refusal first, so the market keeps its place in the list and carries the reason
beside it. `src/gui/bot_wizard.py, in accept` shows it when Finish is pressed
and keeps the wizard open.

`src/gui/main_tabs/bot_wizard_surface.py, in UNTRADEABLE_TITLE` reads "No bot
can be created on this market". One refusal now carries two grounds — a variant
the program does not hold, and a clearing venue its order path does not reach —
so neither line claims the other's cause.

### Driven

Driven against a copy of the live recording, read and not written, with the home
directory redirected.

| the drive | the reading |
| --- | --- |
| the copy, before | 2147 coinbase rows, 0 carrying a clearing venue |
| coinbase, after | 2147 rows, CBE 917, CCM 999, FCM 100, INTX 131, 0 absent |
| kraken, after | 1365 rows, `international` on 1365, 0 absent |
| gemini, after | 347 rows, absent on 347 |
| bitstamp, after | 274 rows, absent on 274 |

`clearing_refusal` run over every one of the 2147 recorded coinbase rows, and
the wizard page run on one market of each word:

| `clearing_venue` | rows | rows refused | `market_reason` |
| --- | --- | --- | --- |
| CBE | 917 | 0 | empty |
| CCM | 999 | 0 | empty |
| FCM | 100 | 0 | empty |
| INTX | 131 | 131 | the refusal, naming INTX |

The order path, driven on the real record of one market of each word, and again
on a tampered copy of each:

| the market | `clearing_venue` | the order path | venue calls |
| --- | --- | --- | --- |
| a CBE spot pair | `CBE` | passed | 1 |
| a CCM equity | `CCM` | passed the clearing gate; the two-unit minimum refused it | 0 |
| an FCM contract | `FCM` | passed the clearing gate; `min_amount` refused it | 0 |
| an INTX perpetual | `INTX` | refused, naming INTX | 0 |
| each of the four, word rewritten `DRB` | `DRB` | refused, naming DRB | 0 |
| the INTX perpetual, word blanked | none | passed | 1 |

The CCM and FCM rows pass the clearing gate and are then stopped by their own
published mechanics, so the clearing refusal swallows neither sector.

A bitstamp row forged with a word the venue never published keeps no refusal,
since `CITED_VENUE_CLEARING_REACH` holds no bitstamp row. The same forged row
read as coinbase is refused.

## 2026-10-17 — the Base Currency row opens on a money leg the sector quotes

The Create Auto Trader wizard's Base Currency row offers every money leg the
picked venue's own market rows quote, described in
[06-trading-tab.md](../manual/06-trading-tab.md). The row opened on the first of its seven
declared entries, `USDT`, whichever sector the operator pressed. Five of the six
sectors quote no market in `USDT`, so the Target Asset row drew one entry reading
"No pairs found" and the operator had to work out that the row above it was the
cause.

The row now opens on a leg the sector's own rows quote. The declared order stays
the preference, so a sector quoting a market in the first declared leg keeps
opening on it, and an entry the operator picked himself survives a venue change
while the rows still quote a market in it.

`src/gui/main_tabs/bot_wizard_surface.py, in opening_base_index` — the leg the
row opens on

### What the wizard draws when it opens

Driven over the recorded market list with the home directory redirected. Nothing
was written and no venue was contacted. One drive per sector, counting the
markets the Target Asset row holds before the operator touches anything.

| sector | recorded | drawn before | drawn now | opens on |
| --- | --- | --- | --- | --- |
| Crypto | 896 | 20 | 20 | USDT |
| Stocks | 1032 | 0 | 364 | a dollar stablecoin |
| Commodities | 25 | 0 | 6 | a dollar stablecoin |
| Forex | 20 | 0 | 8 | a dollar stablecoin |
| Indices | 6 | 0 | 6 | a dollar stablecoin |
| Futures / Perps | 168 | 0 | 94 | a dollar stablecoin |

Crypto is the control. It quotes 20 markets in `USDT`, so it opened on a list
already and its count does not move.

### No market was admitted that was refused

Every entry of the row was tried on the same recording, before and after. The
count of markets a sector reaches across the whole row is unchanged, so the
change picks a different opening entry and widens nothing.

| sector | reachable before | reachable now | entries the row offers |
| --- | --- | --- | --- |
| Crypto | 896 | 896 | 9 |
| Stocks | 1032 | 1032 | 7 |
| Commodities | 25 | 25 | 7 |
| Forex | 20 | 20 | 13 |
| Indices | 6 | 6 | 7 |
| Futures / Perps | 168 | 168 | 7 |

### An empty row states its ground

The Target Asset row drew the fixed words "No pairs found" for both grounds. It
names one of two.

| what is true | what the row draws |
| --- | --- |
| the venue recorded no market in the sector | No Indices market recorded for Coinbase |
| it recorded one the picked leg does not quote | No Indices market quoted in BNB |

`src/gui/main_tabs/bot_wizard_surface.py, in no_pairs_reason` — the ground the
row states

```mermaid
flowchart TD
    press[a sector button, then + New Bot] --> rows[the venue's recorded rows]
    rows --> legs[base_items_for, every money leg the rows quote]
    legs --> open[opening_base_index, the leg the row opens on]
    open --> list[filter_assets, the markets quoted in that leg]
    list -->|markets| draw[the Target Asset row]
    list -->|none| ground[no_pairs_reason, the sector or the leg]
```

Both the Qt page and the surface the React page reads call the two readings, so
the two builds cannot open on different legs or word the same absence two ways.

### The two wizards that still open on USDT

The Paper Trader's wizard and the Simulator's wizard each hold their own copy of
the seven declared entries and refill neither, so both still open on `USDT` and
neither offers a contract market. Their market sources are not this recording.

`src/gui/paper/paper_bot_wizard.py` and `src/gui/simulator/sim_bot_wizard.py` —
the two rows this entry did not change

## 2026-10-24 — three decisions that named a venue now read a venue record

Three places in the program decided something by naming one venue in the code
itself. Adding a venue meant remembering those three places, and a place that
has to be remembered is a place that gets missed. Each one now reads a record
that lists the venues, beside the five records the connector already keeps.

```
src/exchange/ccxt_connector.py, at PEM_SECRET_EXCHANGES
    the venues whose stored secret is converted again on connect

src/exchange/ccxt_connector.py, at VENUE_ORDER_FORMS
src/exchange/ccxt_connector.py, in client_order_id_field
    the field name each venue takes the program's own order id under, beside
    the form of that id and the venue's immediate-or-cancel fields

src/trading/stone_tablets/fetcher.py, in adapter_builder
    each venue id's candle adapter, none for an id no record serves
```

`src/trading/stone_tablets/fetcher.py, in adapter_builder` answers a candle
adapter for each venue id the platform offers, so no venue is named in the
function that picks one. `src/simulator/back_test.py, in adapter_for` reads it.

Nothing a venue does changed. Every venue the platform serves was driven on all
three decisions, before and after, with the sockets refused, no venue contacted,
no order placed and the home directory redirected.

```
venue ids driven   23
answers compared   69
differences         0
```

A venue the code singles out, and a venue it does not, read the same way on both
sides.

```
venue       secret converted   order id field     candle adapter
coinbase    yes                client_order_id    VenueAdapter
bitstamp    no                 clientOrderId      VenueAdapter
```

Two measured facts about the records, carried across unchanged.

The field record matches a token inside the venue's id, so `coinbasepro` takes
Coinbase's field name. The secret record matches the whole id, so the same
`coinbasepro` does not have its secret converted. Both answers are what the
program gave before.

The record lists `binance` before `binanceus`, and the first is a part of the
second, so the `binanceus` row is never the one that answers. It gives the same
field name either way. The row is kept exactly as the code carried it.

Where a bot records no venue, the two target readers answer an empty venue, and
no venue stands in for it.

```
src/trading/stone_tablets/fetcher.py, in _parse_bot_state_targets
src/trading/stone_tablets/fetcher.py, in _parse_bot_manager_targets
```

## 2026-10-24 — one rule now matches a venue id against every venue record

The two records above matched a venue id two different ways. The secret record
matched the whole id. The field record matched a listed token as a part of the
id, so one entry answered for a whole family of venue ids.

One venue id read differently on the two decisions.

```
coinbasepro, before
    order-id field   client_order_id, which is Coinbase Advanced Trade's own
    stored secret    not converted
```

Both records now read the whole venue id, through one function.

```python
src/exchange/ccxt_connector.py, in venue_record_key

def venue_record_key(exchange_id: str) -> str:
    return (exchange_id or "").strip().lower()
```

`src/exchange/ccxt_connector.py, in pem_secret_exchange` and
`src/exchange/ccxt_connector.py, in client_order_id_field` both read their
record through that key. The whole id is the rule because every other venue
record in the connector already used it, and because
`src/exchange/ccxt_connector.py, in CCXTConnector.__init__` refuses any id that
is not a key of `SUPPORTED_EXCHANGES`, so no family of ids ever arrives.

```
records in the connector matched on the whole id, before   7
records matched on a part of the id, before                1
records matched on a part of the id, now                   0
```

### What a venue reads today

Every venue id the platform's own records name was driven on both decisions,
before and after, with the sockets refused, no venue contacted, no order placed
and the home directory redirected.

```
venue ids driven                             35
answers compared                             70
answers that changed                          5
answers that changed on a venue a bot can use 0
```

The 16 ids `SUPPORTED_EXCHANGES` holds are the only ids either decision can
receive, and not one of their 32 answers moved.

### The entry no venue could reach

The field record lists `binance` and then `binanceus`. Under the old rule
`binance` is a part of `binanceus`, so the first entry answered for both and the
second answered for nothing. Each entry was changed on its own, and the venues
whose answer moved were counted.

```
entry        venues it answered for, before   venues it answers for, now
coinbase     5                                1
binance      3                                1
binanceus    0                                1
```

### The five answers that changed

Each one is a venue id that strictly extends a listed one. None is a venue a bot
can select, because none is a key of `SUPPORTED_EXCHANGES`.

```
venue id                before             now              what ccxt sends
coinbasepro             client_order_id    clientOrderId    client_oid
coinbaseexchange        client_order_id    clientOrderId    client_oid
coinbaseinternational   client_order_id    clientOrderId    label
binancecoinm            newClientOrderId   clientOrderId    newClientOrderId
coinbaseplus            client_order_id    clientOrderId    no venue, a probe
```

The last column is read from the installed ccxt 4.5.90 on disk, in each venue
class's own `create_order`. Three of the five reach the same venue field either
way, because ccxt accepts both spellings and writes its own.

Two reach a different field, and Coinbase's own documentation settles which one
is right. Coinbase Exchange, which `coinbasepro` names, documents `client_oid`
and documents no field called `client_order_id`.

```
Coinbase Developer Documentation, Exchange API, Create a new order
https://docs.cdp.coinbase.com/api-reference/exchange-api/rest-api/orders/create-new-order

"Optional Order ID selected by the user or the frontend client to identify
 their order"   -- the description of the field client_oid
```

`clientOrderId` reaches that field and `client_order_id` reaches neither, so the
new answer is the one the venue reads.

### The adapter record

`src/trading/stone_tablets/fetcher.py, in adapter_builder` matches the whole id.
Each of the 16 ccxt venue ids, each broker id and Robinhood answer a candle
adapter, and every other id answers none.

## 2026-10-26 - the price step reaches every order path, and an order the sizer cannot size refuses

A venue publishes three order rules: the smallest size it accepts, the step that
size moves by, and the step a price moves by. The size step and the smallest size
reached all three order paths already. The price step reached one.

### The venue figures each path reads

```
                      size step   smallest size   price step
Live                  yes         yes             yes
the Simulator         yes         yes             yes
the Paper Trader      yes         yes             yes
```

Before this entry the price step column read `yes`, `no`, `no`.
`src/exchange/base.py, in MarketRules.price_on_tick` had three call sites and all
three sat in `src/trading/bot_container.py`, so the Simulator and the Paper
Trader priced a fill at the bar price the tape carried rather than at the price
the venue would book.

The page already states the rule this closes. Under **The price a venue books**
it reads:

> A venue does not book the price a bot names. It moves that price to its own
> nearest step and books the result, so the money an order is worth is the size
> times the stepped price. The minimum order cost is now compared against that
> number.

That sentence stands. The current reading adds to its last clause: **the minimum
order cost is compared against that number, and the order itself now carries that
number, on Live, in the Simulator and in the Paper Trader.**

### The price a venue books, on all three paths

One function answers it for every path, so one market's order is priced the same
wherever it is composed.

```python
# src/trading/scrumming/sizing.py, in booked_price
    reader = getattr(rules, "price_on_tick", None)
    if reader is None:
        return held
    stepped = reader(held)
```

`src/trading/bot_container.py, in guarded_place_order` resolves the price through
it before the minimum cost is measured, and names the move on the Console when
the price changes:

```
PRICED ON THE VENUE'S TICK: SELL <A14 against the dollar> 92.6200000000 at $1.23456789 books at
$1.23000000 on a price tick of 0.01.
```

`src/simulator/back_test.py, in apply_scrum` and `, in apply_fold`, and
`src/paper/paper_run.py, in apply_scrum` and `, in apply_fold`, each resolve the
same figure at entry, so the units sold, the proceeds, the cash and each fold
tranche's reference price are all priced at the step the venue books.

A market whose venue published no price step keeps the price it was handed. The
Paper Trader's `ticker_last` is a reading rather than an order price and is not
moved.

### The swept comparison

The Simulator's own scrum and fold were driven over a price sweep from 1.200 to
1.300 at a step of 0.001, 101 points, against a venue publishing a price step of
0.01. Every bot record and every candle was built for the run; no venue was
contacted and the home directory was redirected before the first import.

```
scrum rows that filled          101 of 101, before and after
fold rows that filled           101 of 101, before and after
rows that moved                 90 of 101
rows identical before and after 11 of 101
```

The eleven identical rows are exactly the eleven swept prices that already sit on
the venue's own step. A price the venue would book unchanged produces the same
units, the same proceeds and the same cash as before.

The control on that sweep is the same run with the venue publishing no price
step. Before this entry it reported **0 of 101** rows differing between a
published step and none, because no path read one. It now reports **90 of 101**,
so the ninety moved rows are a measurement rather than a reading that cannot see
a difference.

The step this platform applies and the step the trading library applies at the
submitting site were compared over eight price steps, from 0.1 down to one
hundred-millionth, each swept 400 steps either side of 1.0 plus every exact half
step over 41 steps: **6,210 probes, 6,210 agree, 0 disagree.** Asked for a step
ten times coarser the same comparison reported 692 disagreements of 768 probes,
so it can report one. The venue therefore books the same price it booked before,
and the figure the order carries now says so.

### An order the sizer cannot size now refuses

`src/trading/scrumming/sizing.py, in sized_order` answers zero units and the
refusal `no size rule for the pair` for a market whose venue published neither a
size step nor a smallest size and whose sector and venue the cited table does not
name. `src/trading/bot_container.py, in guarded_place_order` compared that answer
against two refusal reasons by name and submitted the unsized amount for any
third, so the one refusal it did not name was dropped and the order went out at
the amount the chain had computed.

An earlier entry on this page records that refusal as a control reading alone:

> the refusal "no size rule for the pair".

That sentence stands. The current reading is that **the refusal now refuses the
order**, on the one site every live order passes, and the Console names the
market's own published figures and the sector and venue the table does not cite.

```
PRE-FLIGHT REJECTED: SELL <A14 against the dollar> amount 92.6218980951 cannot be sized to this
market: no size rule for the pair. The venue published a size increment of None
and a minimum size of None, and no rule is cited for crypto on kraken. The
market is still read and still charted. API not called.
```

The Simulator and the Paper Trader already refused on it, because both read the
sizer's refusal whatever its reason. The three paths now agree.

`src/trading/scrumming/sizing.py, at CITED_UNIT_RULES` holds 45 pairs. Driven
over the venue lists the asset page offers, **75 of 120** offered sector-and-venue
pairs have no cited row, and every offered crypto venue but two is among them. A
market on one of those venues that publishes neither figure is the reachable
case, and it now refuses rather than sending a size nothing checked.

### What the figures were, before and after

Eleven venue-rule shapes were driven through the real `guarded_place_order`
against a stand-in that counts each order call and refuses to send. The amount
handed in was 92.62189809510927 units at a price of 1.23456789.

| Venue shape | Amount sent before | Amount sent after | Price before | Price after |
| --- | --- | --- | --- | --- |
| step 0.01, smallest 0.1, price step 0.01 | 92.6200000000 | 92.6200000000 | 1.23456789 | 1.23000000 |
| step one hundred-millionth, price step 0.01 | 92.6218980900 | 92.6218980900 | 1.23456789 | 1.23000000 |
| step 1.0, smallest 1.0, price step 0.01 | 92.0000000000 | 92.0000000000 | 1.23456789 | 1.23000000 |
| no market record read | 92.6218980951 | 92.6218980951 | 1.23456789 | 1.23456789 |
| record read, no rule published, venue cited | 92.6218980951 | 92.6218980951 | 1.23456789 | 1.23456789 |
| record read, no rule published, venue not cited | 92.6218980951 | refused | 1.23456789 | none |
| record read, no rule published, sector not cited | refused | refused | none | none |
| the market is absent from the venue's list | 92.6218980951 | 92.6218980951 | 1.23456789 | 1.23456789 |
| 0.05 under a smallest size of 0.1 | refused | refused | none | none |
| 0.5 under a whole-unit step | refused | refused | none | none |
| 0.5, no rule published, venue cited | 0.5000000000 | 0.5000000000 | 1.23456789 | 1.23456789 |

Of eleven shapes, **0** send a larger amount than before, **0** send where they
refused before, **1** refuses where it sent before, and **3** carry the price the
venue books instead of the price the chain named. A refusal reads 0 venue calls
and a submission reads 1, in the same run. The neighbouring figure, the order's
own side and type, read the same in every submitting arm.

### What a missing figure does

A figure the venue did not publish is None and never zero, and None satisfies no
comparison. What follows from each absence is stated rather than guessed.

```
no market record obtained      the Console reads LIMITS NOT READ and the order
                               goes out; the venue enforces its own rules
a rule the venue left unset    the cited sector rule sizes the amount
no rule and no cited row       the order refuses and names both absences
no price step published        the price is sent as the chain named it
```

The first of those four is unchanged by this entry and is the one case where an
order still leaves without a figure behind it. It is a venue the program could
not reach for a market list, not a venue that published nothing.

## 2026-10-27 - a pair the recording holds no row for is filed under no sector

The class group's reader filed every pair the venue recording holds no row for
under crypto. That default reached 23 of the 26 venue ids the platform knows,
because only three of them serve one sector and the rest fell through to the
name. A stocks broker's pair therefore read crypto on a screen, and nothing
said the sector had been guessed.

OVERTAKEN, and every sentence this page already carries is kept as written.
Three of them are quoted here because this entry replaces what they say.

> fallback  CLASS_CRYPTO when the recording holds no class for it

> one sector served   answers it
> several served      narrows by symbol_class

> It now answers crypto only where the recording holds no row.

The reader now answers the recorded sector, then the one sector the venue
serves, and nothing at all where neither can answer.

```
src/gui/main_tabs/asset_class_surface.py, in symbol_class
    reads     the recording's own asset_class for the symbol
    then      the one sector venue_classes names, where it names one
    else      an empty string, and no sector is named for the pair

src/gui/main_tabs/class_filter_surface.py, in market_class
    reads     symbol_class on every venue, the recording first
```

### What the reader answers, driven per sector

Driven over the recording with the home directory redirected, no venue
contacted and the venue socket count at zero.

| the recording's sector | rows | before | after |
| --- | --- | --- | --- |
| stocks | 1000 | stocks | stocks |
| crypto | 898 | crypto | crypto |
| futures_perps | 91 | futures_perps | futures_perps |
| commodities | 21 | commodities | commodities |
| forex | 19 | forex | forex |
| no row at all | 0 | crypto | nothing |

Controls: a venue serving crypto alone answers crypto in both arms, and a venue
serving stocks alone answered crypto before and answers stocks now. A venue id
nothing names and an empty id answer nothing in both arms. The two
single-sector venues answer two different sectors, so an answer is a reading
and not a path that failed to run.

### A fetched market record answers its own sector

The Bot Wizard fetches a venue's market list without recording it, so the
recording holds no row for those pairs. Each row is now read through the same
rule the recording itself is written with.

| the fetched row | before | after |
| --- | --- | --- |
| an ordinary coin pair | crypto | crypto |
| a tokenised metal | crypto | commodities |
| a tokenised national currency | crypto | forex |

### No figure a bot trades on moved

Driven through the real sizing paths for each of the five recorded sectors, over
20,000 steps: the price from 0.05 to 1000.00 in steps of 0.05 and the dollar
move from 0.25 to 5000.00 in steps of 0.25.

```
the size rule, the session, the order types, the settlement
days and the variant      identical in every sector
the swept size, the booked price and the smallest order
                          one digest per sector, identical
the sector the engine answers for all 2029 recorded rows
                          one digest, identical
```

`src/trading/bot_container.py, in _asset_class` is untouched, so the engine
reads the recording and then the sector the bot declares, exactly as before.

### One sector is offered by name and holds no product

The venue is listed under six sectors and its recording carries rows for five.
`src/gui/main_tabs/asset_class_surface.py, at EXTRA_VENUE_CLASSES` names
indices for it, and the recording holds 0 index rows, so that sector offers the
venue and the venue offers it no market.

| reader | sectors answered |
| --- | --- |
| `venue_classes` | 6 |
| `venue_served_classes` | 5 |

### What the stored rules carry, per sector

Read from the recording, counts only, never written.

| sector | rows | the five numeric rules | order types | session | contract size | expiry | clearing venue |
| --- | --- | --- | --- | --- | --- | --- | --- |
| stocks | 1000 | 1000 | 1000 | 992 | 8 | 3 | 1000 |
| crypto | 898 | 898 | 898 | 898 | 0 | 0 | 898 |
| futures_perps | 91 | 91 | 91 | 0 | 91 | 68 | 91 |
| commodities | 21 | 21 | 21 | 2 | 19 | 18 | 21 |
| forex | 19 | 19 | 19 | 19 | 0 | 0 | 19 |

Rows carrying no sector: 0 of 2029. The five numeric rules are the minimum
amount, the minimum cost, the amount step, the price step and the money step,
and every row of every sector carries all five with its order types. Session is
absent on all 91 contract rows and on 19 of the 21 commodity rows.

## 2026-11-30 - open-order reads share one call, on every venue

Reads of one venue's open orders that wait at the same moment share one call to
it. Reads for one market share that market's call on every venue. Reads for
different markets share one call that names no market, where the venue's own
documentation says that call answers every market. Each read takes its own
market's orders from the answer. On Coinbase and OKX, whose ccxt call documents
pages, that call reads up to 10 pages of 100 orders. Where an answer fills its
pages, or holds a full page of one market, each read takes a call of its own.

`src/exchange/ccxt_connector.py, in EVERY_MARKET_OPEN_ORDERS`

```python
EVERY_MARKET_OPEN_ORDERS: dict[str, OpenOrdersPage] = {
    "coinbase": OpenOrdersPage(rows=100, paginate=True),
    "kraken": OpenOrdersPage(),
    "okx": OpenOrdersPage(rows=100, paginate=True),
    "okxus": OpenOrdersPage(rows=100, paginate=True),
    "gateio": OpenOrdersPage(rows=100, per_market=True),
    "bitfinex": OpenOrdersPage(),
    "gemini": OpenOrdersPage(),
    "poloniex": OpenOrdersPage(rows=500),
    "cryptocom": OpenOrdersPage(),
}
```

### Each venue's open-orders call

| Venue | One call answers every market | The page | Source |
| --- | --- | --- | --- |
| coinbase | "If omitted, orders for all products are returned." | 100, the page ccxt asks for | https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/orders/list-orders |
| kraken | the call takes no pair: "Retrieve information about currently open orders." | "all open orders are returned unless `limit` is set" | https://docs.kraken.com/api-reference/account-data/get-open-orders |
| okx, okxus | "Retrieve all incomplete orders under the current account." | "The maximum is `100`; The default is `100`" | https://app.okx.com/docs-v5/en/#order-book-trading-trade-get-order-list |
| gateio | "Query the current order list of all trading pairs." | 100 for each pair | https://www.gate.com/docs/developers/apiv4/en/spot/ |
| bitfinex | "Gets all the current user's active orders." | not stated | https://docs.bitfinex.com/reference/rest-auth-retrieve-orders |
| gemini | "Get all active orders for your account." | not stated | https://developer.gemini.com/trading/rest-api/orders/list-active-orders |
| poloniex | "Default is for all symbols if not specified." | "Default is 500. Max value is 2000." | https://api-docs.poloniex.com/spot/api/private/order |
| cryptocom | instrument_name: "Omit for 'all'" | no page | https://exchange-docs.crypto.com/exchange/v1/rest-ws/index-insto-8556ea5c-4dbb-44d4-beb0-20a4d31f63a7.html |

### The venues that keep one call a market

On each of these venues, reads for one market still share that market's call.

| Venue | Why its record holds no call for every market | Source |
| --- | --- | --- |
| binance | the call that names no market costs "80 when the symbol parameter is omitted", against 6 for one market | https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/account#get-open-orders |
| huobi | the page says "This endpoint returns all open orders which have not been filled completely.", and its change log says "Both account-id and symbol are required." | https://huobiapi.github.io/docs/spot/v1/en/#get-all-open-orders |
| bitstamp | "This API call is cached for 10 seconds.", so its answer can be older than one market's | https://www.bitstamp.net/api/ |
| kucoin | symbol is "required: true" | https://www.kucoin.com/docs-new/rest/spot-trading/orders/get-open-orders |
| bybit, bitget, mexc | the documentation does not say that one call answers every market | https://bybit-exchange.github.io/docs/v5/order/open-order |
| robinhood, crypto | the published page builds in the browser and was not read | https://docs.robinhood.com/crypto/trading/ |

### The broker wing shares its whole-book read

A broker connector reads the whole book of open orders at each read, and the
read narrows it to one market, so reads that wait at the same moment share one
read with no change to the request.

`src/stocks/broker_exchange.py, in BrokerExchange.get_open_orders`

```python
placed = await self._open_orders_call.ask(None, start)
held = [exchange_order(one) for one in placed or []]
```

## 2026-12-02 - fill reads share one call, where the venue answers every market

The hourly walk reads each YTD window once for every running bot on one venue,
and the History read asks once for all the markets of one venue. That call names
no market, on each venue whose own documentation says one fills call answers every
market. Each reader takes its own market's fills from the answer. Where an answer
holds as many fills as one call returns, Coinbase and Kraken, which take an end
time, read the span again in two halves, the newer reaching 60 seconds back past
the older. Where the halves would cost as many calls as the markets asked, or one
market's part holds 500, each market takes its own call as before. The fill
history and the scan after a connect read one market at a time, so they keep one
call a market.

`src/exchange/ccxt_connector.py, in EVERY_MARKET_FILLS`

```python
EVERY_MARKET_FILLS: dict[str, FillsPage] = {
    "coinbase": FillsPage(rows=100, paginate=True, splits=True),
    "kraken": FillsPage(rows=50, splits=True),
    "bitfinex": FillsPage(rows=1000, asks_rows=True),
}
```

### Each venue's fills call

| Venue | One call answers every market | The rows one call returns | Source |
| --- | --- | --- | --- |
| coinbase | "Get a list of fills filtered by optional query parameters" | "default is 100", 10 pages | https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/orders/list-fills |
| kraken | `pair`: "Filter results to a single trading pair." | 50, its default, since ccxt sends no limit | https://docs.kraken.com/api-reference/account-data/get-trades-history |
| bitfinex | the route `/auth/r/trades/hist` takes no symbol | 1,000 asked, "max. 10000" | https://docs.bitfinex.com/reference/rest-auth-trades |
| alpaca | the activities route lists no symbol parameter | the 500 a read asks for | https://docs.alpaca.markets/reference/getaccountactivitiesbyactivitytype-1 |

### The venues whose fills keep one call a market

| Venue | Why each market keeps its own call | Source |
| --- | --- | --- |
| gateio, poloniex, cryptocom | ccxt pages them backward from the oldest row of each page, so a shared answer's pages end on other rows than one market's own | https://www.gate.com/docs/developers/apiv4/en/spot/ |
| bitstamp | its page counts transactions of every kind, so a page short of trades can still be cut | https://www.bitstamp.net/api/ |
| okx, okxus, bybit | the documentation does not say what a call naming no market answers | https://www.okx.com/docs-v5/en/ |
| binance, kucoin, huobi, mexc, gemini, bitget | the market is required, or ccxt refuses a call naming none | https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints |
| etrade, webull | each fill's fee is read one order at a time, bounded for each call | https://apisb.etrade.com/docs/api/account/api-transaction-v1.html |
| tastytrade | the market is a filter on the request, so its pages differ by market | https://developer.tastytrade.com/reference/transactions/getAccountsAccountNumberTransactions/ |
| ibkr | every page of its documentation answered 403, so it was not read | https://www.interactivebrokers.com/campus/ibkr-api-page/cpapi-v1/ |
| schwab, fidelity, robinhood | the connector publishes no fill history, so no fills are read | https://developer.schwab.com/products/trader-api--individual |
| robinhood, crypto | the connector reads no fills, and the published page builds in the browser | https://docs.robinhood.com/crypto/trading/ |

`src/stocks/broker_exchange.py, in BrokerExchange.get_fills`

```python
fills = list(
    await self._broker.list_fills(
        symbol="",
        since_ms=finite_number(since) * 1000.0,
        until_ms=held.get("until"),
        limit=limit,
    )
    or []
)
```

## 2026-12-02 - fills reads walk each venue's documented spans

ccxt's fills read misses fills on eleven venues. On Crypto.com, Gate, HTX,
KuCoin and Poloniex it pages back from each page's oldest fill, and each request
names its end time alone, which the venue answers over a fixed span. On Bybit
each request answers 7 days. On Bitfinex, Kraken, MEXC, OKX and OKX US one request
answers a capped page with nothing behind it. Driven on each venue's documented
answers, with 20 days of no fill inside the read, the History read, the YTD walk
or a bot's fill history read short on Bybit, Crypto.com, Gate, HTX, Kraken,
KuCoin, OKX, OKX US and Poloniex. On the eleven venues below, a paged fills read
now walks spans that name their start and their end, no wider than the venue
allows, and asks for the venue's page. A span whose answer fills a whole page is
read again as two spans: the span before the oldest fill of that answer and the
span after its newest fill. A bot's fill history there makes one such read from
the end of its last whole read, else from the History tab's start date, and never
from earlier than the venue serves.

`src/exchange/ccxt_connector.py, in CCXTConnector._windowed_rows`

```python
while high > since_ms:
    low = since_ms if width_ms is None else max(since_ms, high - width_ms)
    rows.extend(await self._window_span_rows(window, symbol, low, high))
    high = low
```

### Each venue's fills request

| Venue | A request naming its end alone | The widest span naming both ends | The most fills one request returns | How far back | Source |
| --- | --- | --- | --- | --- | --- |
| bitfinex | "Your most recent trades will be retrieved by default" | not stated | "max. 10000"; the read asks 1,000 | not stated | https://docs.bitfinex.com/reference/rest-auth-trades |
| bybit | "Only endTime is passed, return range between endTime-7 days and endTime" | "If both are passed, the rule is endTime - startTime <= 7 days" | "[1, 100]" | "Get Trade History (2 years)" | https://bybit-exchange.github.io/docs/v5/order/execution |
| cryptocom | start_time "Default: `end_time - 1 day`." | 24 hours, as ccxt 4.5.95 records it; the page states no maximum | "Max: 100." | not stated | https://exchange-docs.crypto.com/exchange/v1/rest-ws/index-insto-8556ea5c-4dbb-44d4-beb0-20a4d31f63a7.html |
| gateio | "only 7-day data from the start (or end) of the specified time is returned" | "The range not allowed to exceed 30 days." | "maximum: 1000" | not stated | https://www.gate.com/docs/developers/apiv4/en/spot/ |
| huobi | start-time default "((end-time) – 48hour)" | "The maximum size of the query window is 48 hour." | size "[1-500]" | "The query window can be shifted within 120 days." | https://huobiapi.github.io/docs/spot/v1/en/ |
| kraken | "By default, the most recent trades are returned." | not stated | "default 50"; ccxt sends no limit | not stated | https://docs.kraken.com/api/docs/rest-api/get-trade-history |
| kucoin | "The system allows you to retrieve up to one week's worth of data (starting from the last day by default)." | one week | the page lists no page size, so each span is read alone | not stated | https://www.kucoin.com/docs-new/abandoned-endpoints/spot-trading/orders/get-trade-history-old |
| mexc | not stated | not stated | "Default 100; max 100;" | "Only the transaction records in the past 1 month can be queried." | https://mexcdevelop.github.io/apidocs/spot_v3_en/ |
| okx, okxus | the fills section, "Transaction details (last 3 months)", was not reached by the reader | not stated | 100, as ccxt 4.5.95 records it | 3 months | https://www.okx.com/docs-v5/en/ |
| poloniex | "If only endTime is populated then startTime will default to 7 days before endTime." | "Interval between startTime and endTime cannot exceed 180 days." | "Max value is 1000." | not used | https://api-docs.poloniex.com/spot/api/private/trade |

### The venues whose fills read is unchanged

| Venue | Why | Source |
| --- | --- | --- |
| binance | its page names no fixed span for a request naming endTime alone, so ccxt's pager reads every fill | https://developers.binance.com/docs/binance-spot-api-docs/rest-api/account-endpoints |
| coinbase | ccxt sends each paged request its start, so its pager reads every fill of a span | https://docs.cdp.coinbase.com/api-reference/advanced-trade-api/rest-api/orders/list-fills |
| gemini | "Repeat, using the highest timestamp from each response, until an empty list is returned." Its request names a start and no end, so the YTD walk and the History read go on from each answer's newest fill, and a bot's fill history past 500 fills says it is not whole | https://developer.gemini.com/trading/rest-api/orders/list-past-trades |
| bitget, bitstamp | their fills sections were not reached by the reader | https://www.bitget.com/api-doc/spot/trade/Get-Fills , https://www.bitstamp.net/api/ |
