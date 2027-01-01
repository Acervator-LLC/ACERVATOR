# Sector, Exchange, Product

Reference. The three nested levels an operator walks to reach a tradable market:
the sector he presses, the venues that sector reaches, and the products each
venue serves under it.

Sector is the operator's word for an investment product category. The six are
Crypto, Stocks, Commodities, Forex, Indices and Futures / Perps.

The index is [README.md](README.md). The sector segments and the layer each one
draws are described in [06-trading-tab.md](../manual/06-trading-tab.md). Every venue set
beside the classes it serves and the shape its orders take is in
[15-venue-compatibility.md](15-venue-compatibility.md).

Every figure on this page carries where it was read. A figure read from this
repository carries its file and line. A figure read from the venue carries the
call that produced it. A figure this page could not confirm says so in the row
that holds it. The venue readings were taken on 2026-10-04 against the public
products endpoint, with no credential and no order of any kind.

## The three levels

A sector is declared. A venue is registered against one or more sectors. A
product is recorded when a venue read answers.

```mermaid
graph TD
    A[Sector] -->|venues_for_class| B[Exchange]
    B -->|recorded_market_rows| C[Product]
    C -->|market_reason| D[Offered to a bot, or refused with a reason]
```

What declares each level:

```
src/trading/ata_spm.py, in ASSET_CLASSES                              the six sectors
src/gui/main_tabs/asset_class_surface.py, in LAYERED_CLASSES          the same six
src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES                15 ids
src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES            9 ids
src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES
src/exchange/market_rules_store.py, in record_venue                   the product writer
src/exchange/market_rules_store.py, in CLASS_FIELD                    a row's sector
src/gui/main_tabs/bot_wizard_surface.py, in recorded_market_rows      the reader
```

Each level is populated at a different moment. The sector list is a module
constant, so it exists at import. The venue list is read on every call, so a
venue added to either registry is answered at once. A product row is written
when the market record reads its venue: at start-up, after the fleet starts,
every 24 hours, and when a venue is added.

`src/exchange/market_record.py, in VenueRead._read_ccxt` — where a ccxt venue's product rows are read

```python
read = await venue_markets(self.venue, instance, self._step, known)
```

Robinhood's rows are written at
`src/exchange/robinhood_connector.py, in RobinhoodCryptoConnector.record_pairs`,
and a broker's at `src/stocks/broker_base.py, in BrokerBase.record_markets`,
each from its signed-in connector's own list. An empty list writes nothing and
keeps the rows already recorded.

## Sector

The six categories are the operator's, and his words name the two most recently
added.

> "We will need to add the two additional Sectors (really mean that as investment
> product categories...its my invention or renaming) which are Indices and
> Futures / Perps."

`src/trading/ata_spm.py, in ASSET_CLASSES` — the declaration

```python
ASSET_CLASSES = (
    "crypto",
    "stocks",
    "commodities",
    "forex",
    "indices",
    "futures_perps",
)
```

Every one of the six stands behind its own trading layer, so the stack holds six
layers. Three retired names resolve onto a live sector rather than standing as
sectors of their own.

`src/trading/ata_spm.py, in RETIRED_CLASSES` — the retired names

```python
RETIRED_CLASSES = {
    "metals": "commodities",
    "energy": "commodities",
    "derivatives": "crypto",
}
```

OVERTAKEN, and the block above is kept as written. `derivatives` now resolves
onto futures_perps, the sector the contract rule files a contract on a crypto
underlying under.

```python
# src/trading/ata_spm.py, in RETIRED_CLASSES
RETIRED_CLASSES = {
    "metals": CLASS_COMMODITIES,
    "energy": CLASS_COMMODITIES,
    RETIRED_CLASS_DERIVATIVES: contract_class(CLASS_CRYPTO),
}
```

### The Stocks sector's 11 groups

The Stocks sector files each US stock on its list under one of 11 groups. The
groups are the platform's own, named in plain words. They are Technology, Health,
Finance, Energy, Materials, Industry, Everyday Goods, Shopping and Leisure, Media
and Communication, Power and Water, and Property. Each stock also carries its
company size, its style and its dividend, and the list filters by each.

`src/trading/stock_groups.py, in STOCK_GROUPS` — the groups, in the order the log counts them

```python
STOCK_GROUPS: tuple[str, ...] = (
    GROUP_TECHNOLOGY,
    GROUP_HEALTH,
    GROUP_FINANCE,
    GROUP_ENERGY,
    GROUP_MATERIALS,
    GROUP_INDUSTRY,
    GROUP_EVERYDAY,
    GROUP_LEISURE,
    GROUP_MEDIA,
    GROUP_POWER,
    GROUP_PROPERTY,
)
```

A group comes from the industry code the SEC publishes for each listed company.
The SEC serves the code free through its EDGAR company data, with no account and
no key. One table files every code on the SEC's code list under a group, and the
first range holding a code wins. Three codes on that list name no industry: 8880
for depositary receipts, 8888 for foreign governments and 9721 for international
affairs. A stock under one of them takes its quote's sector, or no group.

`src/trading/stock_groups.py, in group_of_code` — one code to its group

```python
def group_of_code(code: Any) -> str:
    held = _whole_number(code)
    for first, last, group in INDUSTRY_CODE_GROUPS:
        if first <= held <= last:
            return group
    return ""
```

Where the quote names a sector, the code checks the group against it. Each of the
eleven sector words Yahoo names falls under one group. Where the code's group and
the quote's group differ, the code's group stands. The stock's row records both
and the reason, and the log writes one line for that stock.

`src/trading/stock_groups.py, in QUOTE_SECTOR_GROUPS` — Yahoo's words

```python
QUOTE_SECTOR_GROUPS: dict[str, str] = {
    "technology": GROUP_TECHNOLOGY,
    "healthcare": GROUP_HEALTH,
    "financial services": GROUP_FINANCE,
    "energy": GROUP_ENERGY,
    "basic materials": GROUP_MATERIALS,
    "industrials": GROUP_INDUSTRY,
    "consumer defensive": GROUP_EVERYDAY,
    "consumer cyclical": GROUP_LEISURE,
    "communication services": GROUP_MEDIA,
    "utilities": GROUP_POWER,
    "real estate": GROUP_PROPERTY,
}
```

The SEC asks each program that reads its data to send a name and an email
address. The contact is one row on the User tab of Settings, saved in the
settings file on that computer, and one function reads it. No request goes to the
SEC until the row holds text before and after an at sign. Until then, each stock
takes the sector its quote names.

`src/trading/stock_groups.py, in sec_contact` — the one reader of the row

```python
def sec_contact() -> str:
    from ..core.settings import SEC_CONTACT_SETTING, SettingsManager

    return str(SettingsManager().get(SEC_CONTACT_SETTING, "") or "").strip()
```

The SEC also asks for no more than ten requests a second. Reads go out one
eighth of a second apart, so a second holds nine at most. One file names each
ticker's company number, and one record for each company names its code. The
platform keeps each for a day, the period the market record keeps, and then reads
it again.
The first refusal stops the reads for that list, and every later stock takes its
quote's sector. Each read writes one line to the API log.

`src/trading/stock_groups.py, in SEC_READ_GAP_S` — the pace and the day

```python
SEC_MAX_REQUESTS_PER_S = 10
SEC_READS_PER_S = SEC_MAX_REQUESTS_PER_S - 1
SEC_READ_GAP_S = 1.0 / (SEC_READS_PER_S - 1)
SEC_REFRESH_S = REFRESH_S
```

Size is the company's market value, in the five bands FINRA publishes. Mega is
$200 billion or more, and large is from $10 billion. Mid is from $2 billion, small
is from $250 million, and micro is under that.

`src/trading/stock_groups.py, in SIZE_FLOOR_DOLLARS` — the band floors in dollars

```python
SIZE_FLOOR_DOLLARS: tuple[tuple[float, str], ...] = (
    (200e9, SIZE_MEGA),
    (10e9, SIZE_LARGE),
    (2e9, SIZE_MID),
    (250e6, SIZE_SMALL),
    (0.0, SIZE_MICRO),
)
```

Style reads book value against price. The code puts the stocks on the list in
order of book value to price. The lowest 30 in each 100 are growth, the highest
30 in each 100 are value, and the rest are blend. Kenneth French's data library
cuts value and growth at the same two points. A stock with no book value above
zero carries no style.

`src/trading/stock_groups.py, in style_of` — one stock's style from the two cuts

```python
    low, high = cuts
    if high <= low:
        return STYLE_BLEND
    if value <= low:
        return STYLE_GROWTH
    if value >= high:
        return STYLE_VALUE
    return STYLE_BLEND
```

Dividend reads the dollars a share paid over the last year, and the dollars the
company says a share will pay. A stock with either above zero pays a dividend. A
stock with each it reports at zero pays none.

`src/trading/stock_groups.py, in dividend_of` — the two rates

```python
QUOTE_DIVIDEND_KEYS: tuple[str, ...] = ("trailingAnnualDividendRate", "dividendRate")
```

The filter keeps the stocks that match each value given, in list order. A filter
left empty keeps every stock. A stock that lacks a size, style or dividend reading
matches only an empty filter. No screen calls the filter today.

`src/trading/stock_groups.py, in stocks_matching` — the filter

```python
    for one in rows or ():
        profile = getattr(one, "profile", None) or StockProfile()
        held = {name: str(getattr(profile, name)).casefold() for name in wanted}
        if held == wanted:
            kept.append(one)
```

## Exchange

`venues_for_class` answers one sector's venue ids. The counts below were read in
one running process on `origin/current` at `c2459238`.

| Sector | Venues the registry answers | Reached by this platform |
| ------ | --------------------------- | ------------------------ |
| Crypto | 15 | 1, Coinbase |
| Stocks | 10 | none, count 0 |
| Commodities | 1 | none, count 0 |
| Forex | none, count 0 | none, count 0 |
| Indices | none, count 0 | none, count 0 |
| Futures / Perps | none, count 0 | none, count 0 |

The three empty sectors answer an empty set, not a short one. Their layer pages
read `No <sector> Exchanges Configured` and their Add Exchange button cannot
act.

OVERTAKEN, and the table and the sentences above are kept as written. No sector
answers an empty set any more. Read in one running process on this branch, with
nothing recorded at all:

| Sector | Venues the registry answers | Was |
| ------ | --------------------------- | --- |
| Crypto | 15 | 15 |
| Stocks | 10 | 10 |
| Commodities | 1, Coinbase | 1 |
| Forex | 1, Coinbase | none, count 0 |
| Indices | 1, Coinbase | none, count 0 |
| Futures / Perps | 1, Coinbase | none, count 0 |

Crypto's fifteen names and Stocks' ten names are the same names, and the two
drawn panels differ by 0 pixels against the same panels on `origin/current`.

OVERTAKEN, and the table and the sentences above are kept as written. Every
sector now lists every venue confirmed to offer a product in it. Read in one
running process on this branch, with nothing recorded at all:

| Sector | Venues the registry answers | Was |
| ------ | --------------------------- | --- |
| Crypto | 21 | 15 |
| Stocks | 19 | 10 |
| Commodities | 16 | 1, Coinbase |
| Forex | 4 | 1, Coinbase |
| Indices | 11 | 1, Coinbase |
| Futures / Perps | 15 | 1, Coinbase |

Eighty-five of the one hundred forty-four venue-and-sector cells answer yes,
and twenty-nine did before. The source is the venue-and-sector readiness
matrix in
[../audits/2026-10-07_venue_sector_readiness_matrix/REPORT.md](../audits/2026-10-07_venue_sector_readiness_matrix/REPORT.md).
A venue is listed under a sector when that matrix states the venue lists a
product there. A cell the matrix marks unfetched is left out, so Gate.io under
Indices, Fidelity outside Stocks and Poloniex outside Stocks are absent.

OVERTAKEN, and the table and the sentences above are kept as written. Every one
of the matrix's unfetched cells now carries a verdict read from the venue's own
page, so Gate.io is no longer left out of a sector it serves. Gate.io lists a
product under Forex, Indices and Futures / Perps, and `venue_classes` answers
all three. Read in one running process with nothing recorded, over the
twenty-five venue ids the surface answers for and the one hundred fifty cells
they make:

| Sector | Venues the registry answers | Was |
| ------ | --------------------------- | --- |
| Forex | 6 | 5 |
| Indices | 13 | 12 |
| Futures / Perps | 16 | 15 |

Ninety-one of those one hundred fifty cells answer yes, and eighty-eight did
before. The three that moved are Gate.io's. The order format Gate.io requires in
each of its six sectors, and the bot variant each format demands, are in
[../audits/2026-10-09_gateio_sector_order_formats/REPORT.md](../audits/2026-10-09_gateio_sector_order_formats/REPORT.md).
Forex and Indices reach Gate.io only through its contracts-for-difference
product line, which the installed trading library carries no endpoint for, so
both sectors are listed and charted and neither takes an order.

Forex is the one sector read strictly. A venue is listed under Forex only when
it offers a market whose two legs are both national currencies. Gemini and
Bitstamp each offer a euro-dollar market, and Interactive Brokers documents a
currency security type. A currency token quoted against a dollar stablecoin is
not counted.

OVERTAKEN, and the tables and the sentences above are kept as written. A venue is
now listed under a sector only where it trades a market there. A market that the
one placement rule files under another sector does not count, and neither does a
market no interface the venue publishes takes an order on. Read in one running
process with nothing recorded, eleven venue-and-sector cells left:

| Sector | Venues the registry answers | Was | Left |
| ------ | --------------------------- | --- | ---- |
| Crypto | 22 | 24 | Schwab, E*TRADE |
| Stocks | 18 | 21 | Huobi, TD Ameritrade, the second Interactive Brokers id |
| Commodities | 21 | 21 | none |
| Forex | 15 | 16 | E*TRADE |
| Indices | 16 | 20 | Bitget, KuCoin, OKX, OKX US |
| Futures / Perps | 17 | 18 | E*TRADE |

| Venue | Sector | Why nothing is tradeable there |
| ----- | ------ | ------------------------------ |
| schwab | crypto | its crypto contracts file under futures_perps, and the bank holding its spot crypto publishes no interface |
| etrade | crypto | its spot crypto is reached on its website and app alone, its contracts take no API order, and a crypto fund records under stocks |
| etrade | forex | its currency contracts take no API order, and it lists no spot forex |
| etrade | futures_perps | its order interface takes no contract |
| bitget, kucoin, okx, okxus | indices | each venue publishes its index funds as stocks, and they record under stocks |
| huobi | stocks | its equity symbols read offline, and no rule files a Huobi market under stocks |
| tdameritrade | stocks | the venue no longer exists, and no broker connector answers the id |
| interactivebrokers | stocks | no broker connector answers the id, and `ibkr` carries the firm |

```python
# src/gui/main_tabs/asset_class_surface.py, in venue_classes
    found = {retired_onto(one) for one in EXTRA_VENUE_CLASSES.get(asked, ())}
    served = broker_served(asked)
    if asked in EQUITY_VENUES and served is not None:
        found.add("stocks")
    held = recorded if isinstance(recorded, dict) else recorded_venue_classes()
    found |= set(held.get(asked, frozenset()))
    if served:
        found &= set(served)
    if asked in crypto_venues():
        found.add("crypto")
```

Every other cell stayed. The 109 cells on this branch are the 120 before it less
the eleven, and a reading with one kept cell taken out of the registry names that
cell. The first-run wizard offers the same 24 venue ids the sector lists hold,
where it offered 26.

Fidelity stays under its four sectors. It publishes no order route on any host, so
a program can trade nothing there either, and whether a firm with no interface
belongs on any tab is the operator's decision.

OVERTAKEN, and the sentences above are kept as written. Fidelity is now listed
under no sector. It publishes no order route that a program can call, on any
host, so no sector tab, Add Exchange list or bot wizard offers it, in either
build. Read in one running process with nothing recorded:

| Sector | Venues the registry answers | Was | Left |
| ------ | --------------------------- | --- | ---- |
| Crypto | 21 | 22 | Fidelity |
| Stocks | 17 | 18 | Fidelity |
| Commodities | 20 | 21 | Fidelity |
| Forex | 15 | 15 | none |
| Indices | 15 | 16 | Fidelity |
| Futures / Perps | 17 | 17 | none |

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
        "etrade",
        "interactivebrokers",
        "robinhood",
    }
)
```

`EXTRA_VENUE_CLASSES` holds no Fidelity row either. Every other cell stayed, and
the first-run wizard offers 23 venue ids, where it offered 24. What Fidelity
publishes is recorded in [15-venue-compatibility.md](15-venue-compatibility.md),
under Fidelity.

**A venue in a registry is not a venue proved to work.** One venue has ever
traded. [15-venue-compatibility.md](15-venue-compatibility.md) states it at
line 99:

> Sixteen crypto venues are offered. One has ever traded. The equity venue list
> holds nine ids for eight firms, and two of those firms have no API to reach.

### Crypto, 20 venues

```
binance   bitfinex   bitget    bitstamp   bybit
coinbase  cryptocom  gateio    gemini     huobi
kraken    kucoin     mexc      okx        okxus
poloniex  robinhood  alpaca    ibkr       webull
```

Coinbase is the one that has traded. Eight of the twenty refuse a United States
address or account, and [15-venue-compatibility.md](15-venue-compatibility.md)
carries the refusal per venue with the date it was read. Robinhood is the one
crypto connector that is not a ccxt venue. Alpaca, IBKR and Webull reach Crypto
through their broker connectors. tastytrade does not: its own Orders page reads
"Cryptocurrency trading is currently disabled through the API."

Code: `src/gui/main_tabs/asset_class_surface.py, in venues_for_class`; `src/exchange/ccxt_connector.py, in US_RESTRICTED_EXCHANGES`; `src/stocks/tastytrade_connector.py, in TastytradeConnector.SECTORS_SERVED`

### Stocks, 17 venues

```
brokers     alpaca   etrade   ibkr     robinhood   schwab   tastytrade   webull
exchanges   binance  bitget   coinbase cryptocom   gateio   kraken       kucoin
            mexc     okx      okxus
```

Seven brokers trade a share. Ten exchanges trade an equity product or a stock
token. The ids `fidelity`, `interactivebrokers` and `tdameritrade` are named in
the code and answer no sector, so no venue list offers them.

Each venue's stock order was read against that venue's own reference.
[15-venue-compatibility.md](15-venue-compatibility.md) gives the reading per
venue: the orders that take the documented form, the orders refused with the
venue's own reason, and the references that could not be read. Coinbase is the
one venue that has traded.

Code: `src/gui/main_tabs/asset_class_surface.py, in venues_for_class`; `src/exchange/ccxt_connector.py, in VENUE_ORDER_FORMS`

### Commodities, 1 venue

Coinbase alone, through the same extra-sector entry. Its commodity rows are
classed off the venue's own label for what a contract is written on.

`src/exchange/ccxt_connector.py, in COMMODITY_FUTURES_ASSET_TYPES` — the labels that answer Commodities

```python
COMMODITY_FUTURES_ASSET_TYPES: frozenset = frozenset(
    {
        "FUTURES_ASSET_TYPE_COMMODITIES",
        "FUTURES_ASSET_TYPE_ENERGY",
        "FUTURES_ASSET_TYPE_METALS",
    }
)
```

OVERTAKEN, and the citation above is kept as written, here and in the source
table at the foot of this page. That set now stands under
`src/exchange/ccxt_connector.py, in COMMODITY_FUTURES_ASSET_TYPES`, moved by
the index and equity label sets declared beside it. Its three members are
unchanged.

### Forex, Indices and Futures / Perps, no venue each

`venues_for_class` answers an empty set for all three. The count is zero.

[15-venue-compatibility.md](15-venue-compatibility.md) names three forex brokers
at lines 127 to 129 — OANDA, FOREX.com and tastyfx. Those rows are venue
research. **None of the three is in either registry, and none is connected.** A
reader comparing the two pages should take the registry as what the platform
knows and that table as what was investigated.

Coinbase serves products in all three of these sectors. It is registered under
Crypto, Stocks and Commodities only, so none of its index or contract rows
reaches an Indices or a Futures / Perps venue list today.

OVERTAKEN, and the heading and the sentences above are kept as written.
Coinbase is now registered under all six sectors, so each of the three lists one
venue. The Exchange Status panel for Forex draws `Coinbase (coinbase)` and the
Add Forex Exchange box offers Coinbase with its key and secret fields, read off
the drawn panel.

OVERTAKEN, and the two notes above are kept as written. Forex lists five
venues, Indices twelve and Futures / Perps fifteen. The Exchange Status panel
for Forex draws Binance, Bitstamp, Coinbase, Gemini and Ibkr, read through
`settings_dialog_surface.exchange_status_lines` in one running process.

### A venue's sectors come from two places, and they answer two questions

The registry answers what a venue **could** serve. The recording answers what it
**does** serve. Both are read, and a venue is listed under a sector when either
says so.

| Question | What answers it | Who asks |
| -------- | --------------- | -------- |
| what could this venue serve | `venue_classes` | the Exchange Status panel, the Add Exchange picker, the Live tab filter, the Live tab bot rows, a bot's sector badge |
| what does this venue serve | `venue_served_classes` | nothing today, count 0 |

Every screen that lists venues asks the first question, because the page exists
so he can add credentials for a venue nothing has reached. **Nothing asks the
second question yet.** A reader that must know a product exists before it offers
a market is the reader that will.

`src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES` — the registry half

```python
EXTRA_VENUE_CLASSES = {
    "coinbase": (
        "derivatives",
        "stocks",
        "commodities",
        "forex",
        "indices",
        "futures_perps",
    )
}
```

OVERTAKEN, and the citation and the code block above are kept as written.
`EXTRA_VENUE_CLASSES` now holds twenty venue ids and not one. Each id lists the
sectors beyond the one its own registry implies, so a crypto venue that offers
a tokenised share names Stocks and a broker that offers a fund share names
Commodities and Indices. The entry for Coinbase is unchanged.

```python
# src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES
    "bitstamp": ("commodities", "forex"),
    "kraken": ("stocks", "commodities", "forex", "indices", "futures_perps"),
    "ibkr": ("crypto", "commodities", "forex", "indices", "futures_perps"),
```

Poloniex holds no entry, because the matrix confirms no offering for it beyond
crypto. Fidelity, Interactive Brokers' second id and TD Ameritrade hold none
either.

The recording half reads `recorded_classes` and names no venue at all, so a
venue whose products carry a sector is listed under it with no edit here.
Measured in one running process, over a recording holding two rows for a venue
in no hand-written list:

```
venue id in EQUITY_VENUES          False
venue id in EXTRA_VENUE_CLASSES    False
venue id in crypto_venues          False
venue_classes answers              forex, futures_perps
venues_for_class("forex") lists it yes
```

**The registry is the floor and it cannot be dropped.** Read on this branch with
nothing recorded, `venue_served_classes` answers nothing for Kraken and nothing
for Alpaca, while `venue_classes` answers Crypto and Stocks. A fresh install has
recorded nothing, and a venue the operator has never configured is recorded
nowhere, so a derived-only answer would empty every sector on both.

OVERTAKEN, and the table and the sentences above are kept as written. Both halves
are still read, and a broker that names its own sectors bounds them.
`src/gui/main_tabs/asset_class_surface.py, in broker_served` answers that set. With
one Schwab contract row written under crypto into a scratch home, Schwab answers
five sectors and not crypto, where it answered six.

### The Configured list reads the sector, not the wing

The Exchanges page holds two venue lists. The Exchange Status array lists every
venue the sector **could** serve, and the Configured list under it names the
venues the operator has already stored a credential for. The array has always
read the sector. The Configured list read the wing.

The array also draws each stored entry whose venue no sector lists, after the
sector's own venues, so Remove Selected can delete it. Fidelity, TD Ameritrade's
id and the second Interactive Brokers id are the three such ids, and
[08-tabs/settings.md](../manual/08-tabs/settings.md) carries the Exchange Status
row.

Settings opens on a wing, and there are two wings for six sectors.
`settings_dialog_surface.wing_or_default` collapses Commodities, Forex, Indices
and Futures / Perps onto the crypto wing, so a sector word reaches the filter as
the word `crypto`.

`src/gui/main_tabs/settings_dialog_surface.py`, in `SettingsDialogModel.__init__`
— the two names and what each one holds

| name | what it holds on the Commodities sector |
| ---- | --------------------------------------- |
| `wing` | `crypto`, the wing the sector collapses onto |
| `asset_class` | `commodities`, the sector itself |

`SettingsDialogModel._load_current` now filters the Configured list on
`asset_class`, which is the reading `SettingsDialog._load_current` already took
on the Qt build. Driven through `settings_dialog_surface.view_model` over all
six sectors, with two venues configured: one serving all six and one serving
Crypto and Futures / Perps alone.

| Sector | Before | After | What `venue_classes` says |
| ------ | ------ | ----- | ------------------------- |
| Crypto | both | both | both |
| Stocks | the six-sector venue | the six-sector venue | the six-sector venue |
| Commodities | both | the six-sector venue | the six-sector venue |
| Forex | both | the six-sector venue | the six-sector venue |
| Indices | both | the six-sector venue | the six-sector venue |
| Futures / Perps | both | both | both |

Three sectors listed a venue serving none of their products. The six-sector
venue was listed under all six sectors before the change and after it, so the
reading moves the wrong rows and leaves the right ones.

The Add form beside the list took the same wing. One venue grants a token only
through a browser approval, and on four of its sectors it issues no key at all.
`on_exchange_changed` now reads `credential_kind` on the sector, so the button
and the rows drawn match what the venue's own sign-in takes.

| Sector | Before | After |
| ------ | ------ | ----- |
| Crypto | key and secret | key and secret |
| Stocks | browser authorization | browser authorization |
| Commodities | key and secret | browser authorization |
| Forex | key and secret | browser authorization |
| Indices | key and secret | browser authorization |

`settings_dialog_surface.list_label_for` answers a heading naming a wing and
has no caller, count 0 over Python and JavaScript. The heading the page draws
comes from `exchange_status_label` and reads "Exchange Status", so the wing
word in that function reaches no screen.

## Product

### What the venue accepts as a product type

Asked on the public products endpoint, one call per value, no credential.

| `product_type` asked | Answered |
| -------------------- | -------- |
| `SPOT` | 921 |
| `FUTURE` | 100 |
| `FUTURE` with a perpetual expiry | 131 |
| `EQUITY` | 1,000, and the cap is 1,000 |
| `OPTION_GROUP` | 0 |
| `FUTURE_GROUP` | 0 |
| `UNKNOWN_PRODUCT_TYPE` | 921 |
| omitted | 921 |

Omitting the type answers the same 921 rows as asking for `SPOT`, so the default
is spot alone. Three values are refused, and one of the three is a nonsense
value sent as the control:

```
FOREX              parsing field "product_type": "FOREX" is not a valid value
COMMODITY          parsing field "product_type": "COMMODITY" is not a valid value
NONSENSE_TYPE_XYZ  parsing field "product_type": "NONSENSE_TYPE_XYZ" is not a valid value
```

The control is refused in the same words, so an accepted value is a real one
rather than the endpoint answering anything it is handed.

### Forex, Commodities and Indices are not product types

They are groupings the venue's own market list draws over products that already
exist.

```
Forex          SPOT, tokenised fiat quoted in a dollar stablecoin
Commodities    SPOT for tokenised metal, FUTURE for dated contracts
Indices        FUTURE, index contracts
```

OVERTAKEN, and the block above is kept as written. The classifier now answers
all six sectors instead of three, and Futures / Perps is the sixth: a contract,
dated or perpetual, written on a crypto underlying.

### The underlying decides the sector, and the contract form does not

A dated gold contract is both a commodity and a future. It answers Commodities,
because the sector follows what the product is written on. The same holds the
other way: a perpetual on a crypto asset answers Futures / Perps however it is
quoted.

The order the classifier reads, the first match winning:

```
1  the venue's futures label names a commodity family   Commodities
2  the venue's futures label names an index             Indices
3  the venue's futures label names equities             Stocks
4  the product type is an equity product                Stocks
5  the base asset is a precious metal                   Commodities
6  both legs are currencies                             Forex
7  the record is a dated contract or a perpetual        Futures / Perps
8  everything else                                      Crypto
```

Two rules sit in that order for a reason a product demonstrates.

An index label beats an equity label, and five perpetuals need it. SPY, QQQ,
EWY, SOXL and DRAM each carry both labels, and each is a basket rather than one
company's share, so each answers Indices.

The venue's label beats any asset code, and one perpetual needs it.
`AMD-PERP-INTX` is written on Advanced Micro Devices and its root unit is AMD,
which is also the currency code for the Armenian dram. Its label names equities,
so it answers Stocks and never Forex.

`src/exchange/ccxt_connector.py, in market_asset_class` — the order above

```python
    labels = futures_asset_types(market)
    if labels & COMMODITY_FUTURES_ASSET_TYPES:
        return CLASS_COMMODITIES
    if labels & INDEX_FUTURES_ASSET_TYPES:
        return CLASS_INDICES
    if labels & EQUITY_FUTURES_ASSET_TYPES:
        return CLASS_STOCKS
    if str((market or {}).get("type") or "").lower() == EQUITY_MARKET_TYPE:
        return CLASS_STOCKS
    base = underlying_code((market or {}).get("base"))
    if base in PRECIOUS_METAL_CODES:
        return CLASS_COMMODITIES
    if base and underlying_code((market or {}).get("quote")):
        return CLASS_FOREX
    if is_contract_market(market):
        return CLASS_FUTURES_PERPS
    return CLASS_CRYPTO
```

OVERTAKEN, and the block above is kept as written. Steps 5 and 6 are now one
named rule, `src/exchange/ccxt_connector.py, in redemption_sector`, and
`src/exchange/ccxt_connector.py, in market_asset_class` reads it off the
market's symbol rather than off two separate record fields. The order of the
eight steps is unchanged.

OVERTAKEN, the same block: the rule ran only where the venue published no
asset-sector list of its own. It now runs wherever that list names no sector
for the market, and the venue's own word still wins wherever it names one.

OVERTAKEN, the eight steps above: one rule now runs after all of them. A
contract market whose answer reads Crypto records under Futures / Perps.
`src/exchange/ccxt_connector.py, in market_asset_class` passes every contract
through `src/trading/ata_spm.py, in contract_class`, so a venue table can no
longer file a contract under Crypto. Each broker connector that files a future
by its family passes that family's sector through the same rule.

```python
# src/exchange/ccxt_connector.py, in market_asset_class
    named = record_class(market, published, venue)
    return contract_class(named) if is_contract_market(market) else named
```

### The two spot rules, checkable against a recorded row

A tokenised fiat pair and a tokenised metal arrive as ordinary spot products.
The venue's product type cannot separate them from crypto, so the classifier
decides, and these are the two rules:

```
Forex          both legs of the symbol redeem for a currency
Commodities    the asset leg of the symbol redeems for a precious metal
               by the troy ounce
```

A leg's redemption is what the issuer publishes the token is redeemable for.
`src/exchange/ccxt_connector.py, in underlying_code` answers it, and a leg that
is already a currency code or a metal code redeems for itself.

Both rules read the market's symbol and nothing else, so a reader holding one
recorded row can apply them to that row's own key.
`src/exchange/market_rules_store.py, in base_currency` takes the asset leg and
`src/exchange/market_rules_store.py, in quote_currency` takes the money leg,
each answering the same name for a spot pair, a perpetual and a dated contract.

| the recorded key | asset leg | money leg | the rule answers |
| --- | --- | --- | --- |
| `EURC` against a dollar stablecoin, spot | `EURC` | the stablecoin | Forex |
| `PAXG` against the dollar, spot | `PAXG` | the dollar | Commodities |
| a crypto perpetual against the dollar, settled in dollars | the crypto asset | the dollar | neither |
| a dated crypto contract against the dollar, settled in dollars | the crypto asset | the dollar | neither |
| `EURC` and the stablecoin written as one word, with no separator | none | none | neither |

Driven over every one of the 2,147 recorded Coinbase rows, read and not written:

| the reading | rows |
| --- | --- |
| recorded Forex, and the rule names Forex | 20 of 20 |
| recorded Commodities, and the rule names Commodities | 4 of 25 |
| recorded Commodities on a contract label instead | 21 |
| the rule names a sector the recorded row disputes | 1 |

The 21 are dated and perpetual commodity contracts, which step 1 names off the
venue's own futures label before either rule is reached. The one dispute is
the AMD perpetual, quoted and settled in a dollar stablecoin: the rule reads AMD
as the Armenian dram and answers Forex,
step 3 reads the venue's equity label and answers Stocks, and step 3 runs first.
That is the precedence this page already states, measured on a real row.

### Where each sector's answer is read from

The venue labels a contract and labels nothing else. Measured over all 2,152
rows the public endpoint answered: every one of the 231 contract rows carries a
label naming what it is written on, and all 921 spot rows and all 1,000 equity
rows carry none. Each spot row's three resource-name fields are empty strings.

So the three contract sectors read a venue label, and the two spot sectors read
the asset codes on the pair's two legs.

```
Commodities, Indices, Stocks, Futures / Perps   the venue's own contract label
Forex                                           both legs are currency codes
Commodities, spot                               the base is a metal code
```

The richer label is the plural one. Five perpetuals read an unknown value under
the single label and name two families under the list, so the list is read first.

`src/exchange/ccxt_connector.py, in FUTURES_ASSET_TYPES_KEY` — the two keys, the list read first

```python
FUTURES_ASSET_TYPES_KEY = "futures_asset_types"
```

The currency codes are Coinbase's own published currency list, 174 codes read
from its public currency endpoint and held in the repository so the classifier
reaches no venue. Four of the 174 name a precious metal by the troy ounce rather
than a currency, and those four answer Commodities.

`src/exchange/ccxt_connector.py, in PRECIOUS_METAL_CODES` — the four metal codes

```python
PRECIOUS_METAL_CODES: frozenset = frozenset({"XAG", "XAU", "XPD", "XPT"})
```

**A tokenised asset has no published label on this venue, and this is the one
list of names the classifier carries.** A product record says nothing about
whether a token redeems for a currency or a metal, so nine entries name the
redemption each token's issuer publishes. A token outside those nine answers
Crypto, which is what every token answered before.

`src/exchange/ccxt_connector.py, in TOKEN_UNDERLYING_CODES` — the nine, by the
token each entry names and the code its issuer redeems it for

```
AUDD                        AUD
EURC                        EUR
PAXG                        XAU, gold by the troy ounce
TGBP                        GBP
XSGD                        SGD
four dollar stablecoins     the dollar
```

OVERTAKEN, the sentence above reading "nine entries name the redemption each
token's issuer publishes": the map holds ten. `XAUT` was added for a Gate.io
spot listing and names a redemption no Coinbase market carries.

A tokenised asset is the one place the classifier reads a name, and the two
rules above are what a reader checks a recorded row against. Where a venue
publishes its own sector for the asset, that word is read instead and the map is
never reached.

### What the classifier answers per sector

Driven in one process over 2,142 market records, each parsed from the venue's
own product rows by the connector's own parsers, then recorded and read back.

| Sector | On `origin/current` | With this classifier |
| ------ | ------------------- | -------------------- |
| Crypto | 1,121 | 890 |
| Stocks | 1,000 | 1,033 |
| Commodities | 21 | 25 |
| Forex | none, count 0 | 20 |
| Indices | none, count 0 | 6 |
| Futures / Perps | none, count 0 | 168 |

231 products changed sector and every one of them left Crypto: 168 to Futures /
Perps, 33 to Stocks, 20 to Forex, 6 to Indices and 4 to Commodities. Nothing
already answering Stocks or Commodities moved, counts 0 and 0.

The 20 Forex rows are the four tokenised-fiat pairs quoted in a dollar
stablecoin, the seven markets with that stablecoin as the base quoted in a fiat
currency, the four USDT markets, four markets on two further tokenised dollars,
and one perpetual written on the euro.

The four new Commodities rows are tokenised gold against dollars and against a
dollar stablecoin, one dated gold contract and one perpetual on gold. The venue labels all
three contracts crypto; the underlying is gold, so the sector is Commodities.

### What the recording holds

`record_venue` writes one row per market under the venue's id, and the recorded
copy is what the Simulator and the Paper Trader size an order by. The store on
this machine holds 1,144 Coinbase rows and no row for any other venue.

| Reading | Rows |
| ------- | ---- |
| Coinbase rows in the recording | 1,144 |
| Rows with no settlement suffix | 913 |
| Dated contracts, every one settling in dollars | 100 |
| Perpetual contracts, every one settling in a dollar stablecoin | 131 |
| Rows carrying an `expiry_ms` figure | 100 |
| Rows carrying a sector label | 0 |

The tradable currency rows are present and were measured by name.

```
EURC, TGBP, XSGD and AUDD, each against a dollar stablecoin    present
that stablecoin as the base currency, 7 markets                present
base currency USDT, 4 markets                                  present
PAXG against the dollar and its family, 4 markets              present
a base currency that must not exist                            absent
```

The last row is the control. A base nobody trades is absent, so the four
present readings are readings of the recording rather than of a lookup that
answers anything.

**No recorded row carries a sector label, so the product level answers nothing
per sector today.** The field is declared and nothing has written it:

`src/exchange/market_rules_store.py, in CLASS_FIELD` — the field a row records its sector under

```python
CLASS_FIELD = "asset_class"
```

Measured at the reader, in one running process over the real recording:

```
recorded_market_rows("coinbase")                   1,144 rows
recorded_market_rows("coinbase", "crypto")             0 rows
recorded_market_rows("coinbase", "stocks")             0 rows
recorded_market_rows("coinbase", "commodities")        0 rows
recorded_market_rows("coinbase", "forex")              0 rows
recorded_market_rows("coinbase", "indices")            0 rows
recorded_market_rows("coinbase", "futures_perps")      0 rows
```

The label reaches a row only on the next venue read, because `record_venue`
writes it from the `classes` map `venue_markets` builds. The recording read for
this page was written on 2026-10-04 and holds no label on any of its 1,144 rows.

OVERTAKEN, and the sentences and the block above are kept as written. A
recording written by the classifier does carry a label on every row, and the
reader answers each of the six sectors off it. Measured by recording 2,142
market records into a scratch home and reading them straight back:

```
recorded_market_rows("coinbase")                   2,142 rows
recorded_market_rows("coinbase", "crypto")           890 rows
recorded_market_rows("coinbase", "stocks")         1,033 rows
recorded_market_rows("coinbase", "commodities")       25 rows
recorded_market_rows("coinbase", "forex")             20 rows
recorded_market_rows("coinbase", "indices")            6 rows
recorded_market_rows("coinbase", "futures_perps")    168 rows
```

Those seven readings match what the classifier answered before anything was
written, so the label survives the write and the read. His own recording still
holds no label, because it was written before the write path merged, and his
next venue read rewrites it.

OVERTAKEN, and the sentence above reading "His own recording still holds no
label" is kept as written. His recording now holds a label on every one of its
1,146 rows, read on 2026-10-08 with the home redirected and the file not
written. The venue read that rewrote it has happened.

| Sector the row carries | Rows |
| --- | --- |
| crypto | 894 |
| futures_perps | 168 |
| stocks | 33 |
| commodities | 25 |
| forex | 20 |
| indices | 6 |
| no label | 0 |

OVERTAKEN, and the two blocks and the sentences above are kept as written. No
function named `recorded_market_rows` is in the tree, count 0. The reader that
answers a venue's recorded sectors is
`src/exchange/market_rules_store.py, in recorded_classes`, which answers symbol
to sector for one venue, and
`src/gui/main_tabs/asset_class_surface.py, in recorded_venue_classes` folds
that into the set of
sectors one venue's rows carry. The seven row counts above stand; the name they
were read through does not.

The 1,000 equity products are not in it either. The AAPL, TSLA and SPY
perpetuals, each quoted and settled in a dollar stablecoin, are each one
perpetual contract row, and no row carries an equity product id.

### Where the market record reads a sector's markets

`src/exchange/ccxt_connector.py, in venue_markets` walks four sources, and the
market record writes every market they answer under the one venue id.

| Source | What it answers |
| ------ | --------------- |
| the library's own market map | every market the library's market load returned |
| `fetch_asset_sectors` | the venue's own sector for each asset code, where `VENUE_ASSET_SECTOR_RECORDS` names a record |
| `fetch_product_page` | every page of each product type named in `VENUE_CLASS_PRODUCT_TYPES`, each page at the cursor the page before it names, parsed by the exchange's own spot parser, walked again while a walk finds a new product |
| `fetch_products_by_id` | each product the record holds that no walk returned, asked by its own product id |

```
VENUE_PRODUCTS_METHOD       v3PublicGetBrokerageMarketProducts
VENUE_CLASS_PRODUCT_TYPES   stocks -> EQUITY
```

A symbol the market map already answered is kept, so a product a page answers
never replaces a market the market map answered. `CCXTConnector.get_markets`
reads the market map and the first page of each product type for the order
path, adds each product the map lacks to the library's own market map so an
order resolves it, and writes nothing to the record.

The connector's `defaultType` option is pinned to spot and **does not bound the
listing.** It decides which market a symbol resolves to when an order is
placed. The recording is the proof: 1,032 equity rows and 168 contract rows
were written by a path running under that pin.

### What the recording holds per sector, read back through the reader

Read on 2026-10-16 with the home redirected, the file copied out and not
written. One `market_rules_store.recorded_rules` call per recorded symbol, and
all 2,147 answered a row.

| Sector | Rows | The five numeric rules | Order types | Session | Contract size | Expiry |
| ------ | ---- | ---------------------- | ----------- | ------- | ------------- | ------ |
| Stocks | 1,032 | 1,032 | 1,032 | 999 | 33 | 8 |
| Crypto | 896 | 896 | 896 | 896 | none, count 0 | none, count 0 |
| Futures / Perps | 168 | 168 | 168 | none, count 0 | 168 | 74 |
| Commodities | 25 | 25 | 25 | 2 | 23 | 18 |
| Forex | 20 | 20 | 20 | 19 | 1 | none, count 0 |
| Indices | 6 | 6 | 6 | none, count 0 | 6 | none, count 0 |

The five numeric rules are the minimum amount, the minimum cost, the amount
increment, the price increment and the quote increment. Every row of every
sector carries all five and its order types, so the increment, the minimum and
the tick are recorded for all six sectors.

Two controls. A symbol nobody recorded answers a row marked unread, and a venue
nobody recorded answers no rows at all, so the six counts are readings of the
recording and not of a lookup that answers anything.

`contract_size` is on 231 rows and `expiry_ms` on 100. `clearing_venue` is on
none of the 2,147, so the clearing gate stays dormant.

OVERTAKEN, and the sentence above is kept as written. It reads a recording
written before the field existed. `src/exchange/ccxt_connector.py, in
market_rules` now reads the clearing label and the view-only mark off every
market record, so the next venue read writes both onto every row and the
clearing gate is no longer dormant. A row still holding neither is offered,
which is what the sentence above describes.

`session` is absent on every contract row and every index row.
`ccxt_connector.market_session` answers nothing where the venue publishes a
daily trading window, because neither session name the sizing path knows — the
United States equity session and the continuous session — describes a daily
window. The field is blank by that rule rather than by a miss, and no third
session name exists because nothing would read it.
`ccxt_connector.market_session_window` reads the window off the same record, and
`sizing.session_open` answers from it.

### The clearing venue decides tradability, not the sector

Every futures product id carries its clearing label as a suffix. Counted on the
public endpoint:

```
FUTURE with an expiring contract     100 rows, every id ending -CDE
FUTURE with a perpetual contract     131 rows, every id ending -INTX
any id ending -DRB                     0 rows
```

`CDE` is Coinbase's own derivatives exchange. `INTX` is its international
exchange. Both are served by the Advanced Trade API, which is the API this
platform speaks.

`DRB` is Deribit. The venue's market list marks those rows **View only**, and
the public products endpoint serves none of them. Global derivatives moved to a
separate service on 2026-10-01, reached by JSON-RPC at a host of its own, and
nothing on it is reachable from the Advanced Trade API. A bot cannot trade a
`DRB` row until that service is connected.

**Carried over, not confirmed by this page:** that a United States account may
trade the `INTX` perpetual rows, and the endpoint names of the separate Deribit
service. Confirming either needs a credential, and no credential was used.

**Carried over, and this page disagrees with it:** the issue groups the
perpetual rows under `CDE`. Measured, they carry `INTX`. The conclusion is
unaffected — the Advanced Trade API serves no `DRB` row — but the perps it does
serve are not on Coinbase's own derivatives exchange.

The recording cannot tell the two apart. A recorded row carries six rule fields
and no clearing label, so a row read back from the store does not say which
exchange would clear it.

OVERTAKEN, and the paragraph above is kept as written. A recorded row now
carries the clearing label and the venue's own view-only mark beside it, so a
row read back from the store does say which exchange would clear it.
`src/exchange/base.py, in MarketRules` holds both facts.
`src/exchange/market_rules_store.py, in rules_row` writes them and
`in recorded_rules` reads them back, over four field groups: the numeric rules,
the text rules, the mark rules and the permission rules.

The two facts are separate and the platform reads both.

```
clearing_venue   the exchange that would clear an order on the product
view_only        the venue publishes the product for reading alone
```

A product can clear on an exchange this platform reaches and still carry the
mark. Measured on the public endpoint, 46 of Coinbase's 100 dated contracts do,
all of them clearing on `FCM`.

`src/trading/scrumming/sizing.py, in clearing_refusal` answers one sentence for
both. The clearing venue answers first, through
`in clearing_venue_reached` against `in CITED_VENUE_CLEARING_REACH`, which cites
`CBE`, `CCM` and `FCM` on Coinbase. The mark answers second, through
`in view_only_marked`, and only the venue's own `true` refuses. A row recorded
before the field carries no mark and is offered.

Two readers take that sentence and nothing else decides it.

```
src/trading/bot_container.py, in guarded_place_order       refuses before the order
src/gui/main_tabs/bot_wizard_surface.py, in market_reason  refuses on the page
```

The wizard reads the same function the order path reads, so the page cannot
offer a market the order path would refuse.
`src/gui/main_tabs/bot_wizard_surface.py, in rules_from_row` rebuilds the rules
from a recorded row over the same four field groups the store records, so the
mark reaches the page.

What the operator sees on the asset list, where a market is refused:

```
src/gui/main_tabs/bot_wizard_surface.py, in creatable        the Create button shuts
src/gui/main_tabs/bot_wizard_surface.py, in target_reason    the sentence
```

### How an order is sized, per product

**The venue's recorded size step decides, and the sector answers only where the
venue published no step.** The sector alone cannot decide it, because Coinbase
puts a divisible product and an indivisible one in the same tab. A tokenised
metal is spot and divides; a dated metal contract is a future and does not; both
are Commodities.

Each sector does carry a rule, and that rule is the fallback. Driven in one
running process, venue `coinbase`:

```
src/trading/scrumming/sizing.py, in unit_rule          the sector's own answer
src/trading/scrumming/sizing.py, in market_unit_rule   the session, then the step

crypto          fractional        forex            fractional
stocks          whole             indices          whole
commodities     whole             futures_perps    whole
```

The seven rows behind those answers are declared at
`src/trading/scrumming/sizing.py, in CITED_UNIT_RULES`, and the dated entry in
[15-venue-compatibility.md](15-venue-compatibility.md) describes the order of
resolution and what the whole-unit variant does with it.

Driven over the real recording, the step overrides the sector in every row the
recording holds:

| Market | Recorded step | Its sector's rule | The rule read |
| ------ | ------------- | ----------------- | ------------- |
| `EURC` against a dollar stablecoin | 1.0 | Forex, fractional | whole |
| `TGBP` against a dollar stablecoin | 1.0 | Forex, fractional | whole |
| `PAXG` against the dollar | 0.00001 | Commodities, whole | fractional |
| a dated `AAVE` contract against the dollar | 1.0 | Futures, whole | whole |
| the `AAPL` perpetual in a dollar stablecoin | 0.01 | Stocks, whole | fractional |
| a crypto spot pair against the dollar | 0.00000001 | Crypto, fractional | fractional |

Two rows are the sharp ones. Tokenised euro sits in a fractional sector and takes
whole units. Tokenised gold sits in a whole-unit sector and takes fractions.
Reading either from its sector would give the wrong answer.

The control is a market the recording holds no row for. Asked for one, the
recording answers unread with no step, and the sector's rule is what comes back:
Commodities answers whole. So the sector row is reached, and it is reached only
when no step exists.

Read on the venue's own product records, and matching the recording:

| Product | `base_increment` | Smallest size |
| ------- | ---------------- | ------------- |
| a crypto spot pair against the dollar | 0.00000001 | a fraction |
| `PAXG` against the dollar | 0.00001 | a fraction |
| `EURC` against a dollar stablecoin | 1 | one whole unit |
| `TGBP` against a dollar stablecoin | 1 | one whole unit |
| `XSGD` against a dollar stablecoin | 1 | one whole unit |
| `AUDD` against a dollar stablecoin | 1 | one whole unit |

All six are `SPOT`. **Spot is not uniformly fractional.** Tokenised gold steps
in fractions and tokenised fiat does not, and both are spot products on the same
endpoint. A scrum's excess is an arbitrary fraction, so it does not survive the
size rule on a row stepping in whole units. That is what the step-before-sector
order above exists for.

The constraint is already live on a quarter of the recording: 325 of the 1,144
rows publish a step of exactly 1. Of those, 184 are spot rows, 100 are dated
contracts and 41 are perpetual contracts.

An equity product publishes a fractional step of its own. Three read off the
equity list:

```
base currency KOF    base_increment 0.00001    product id 64 hex characters
base currency NINE   base_increment 0.00001    product id 64 hex characters
base currency ATR    base_increment 0.00001    product id 64 hex characters
```

The product's own `fractionable` field decides which step the recording keeps.
Coinbase's List Public Products page, read 2026-12-24, gives it as "Whether the
product supports fractional-share trading". Where it reads False, the recorded
step is one whole share, so a share that costs more than the excess trades under
Whole Unit Scrumming. Where it reads True, the recording keeps the published
step, and the whole-share rule is a session rule that binds only outside the
normal trading session.

Code: `src/exchange/ccxt_connector.py, in equity_size_step`

Equities take a further set of rules. Read from the venue's create-order
reference and **not confirmed by any call this page made**, because confirming
an order shape means placing an order:

```
outside the normal session
    base_size must be a positive WHOLE number of shares
    quote_size is not supported
    fractional sizing is not supported
    a market order is available only as market_market_ioc
    an equity metadata field is required, naming session and time in force
    bracket orders are not supported
```

A futures contract is indivisible by nature, so its size is a whole number of
contracts. Its position and margin live behind the venue's futures endpoints
rather than in a spot balance, so a bot reading only a balance cannot see what
it holds in a contract.

### Two venue limits that shape any product list

Measured on the equity list, which is the one large enough to show them.

```
limit asked at 5000                     1,000 rows answered, so the cap is 1,000
offset=1000 against no offset           1,000 of 1,000 rows shared
two calls back to back                  1,000 of 1,000 rows shared
two calls about 30 seconds apart          830 of 1,000 rows shared
```

So `offset` is ignored and a second page repeats the first, while the list
itself moves: 170 of 1,000 rows changed inside half a minute. No single call
sees all of it, and no two calls minutes apart see the same thousand. A stable
list of tradable equities needs a different route or a store that accumulates.

An equity's product id is a 64-character hash, every character a hexadecimal
digit. Its ticker is the product's base currency, not its id.

**Carried over, and this page disagrees with it:** the issue records two calls an
instant apart sharing only 209 of 1,000 rows. Two calls back to back shared all
1,000, and the 830 reading above is the closest this page measured to it. The
claim that the list moves is confirmed; the figure 209 is not.

## Where each figure came from

| Figure | Source |
| ------ | ------ |
| the six sectors | `src/trading/ata_spm.py, in ASSET_CLASSES` |
| the three retired names | `src/trading/ata_spm.py, in RETIRED_CLASSES` |
| 15 crypto venues | `src/exchange/ccxt_connector.py, in SUPPORTED_EXCHANGES`, read through `crypto_venues` |
| 9 equity venues | `src/gui/main_tabs/asset_class_surface.py, in EQUITY_VENUES` |
| the per-sector venue counts | `venues_for_class`, one running process |
| the commodity labels | `src/exchange/ccxt_connector.py, in COMMODITY_FUTURES_ASSET_TYPES` |
| 1,144 rows and every census over them | the recording, read and never written |
| the per-sector row counts | `recorded_market_rows`, one running process |
| every `product_type` count | the public products endpoint, one call each |
| the three refusals | the same endpoint, one call each |
| the `CDE` and `INTX` suffix counts | the same endpoint, two calls |
| every `base_increment` | the venue's own product record, one call each |
| the equity id shape and its ticker | the equity list, one call |
| each sector's unit rule | `unit_rule`, one running process |
| the step-before-sector readings | `market_unit_rule` over the recording |
| the paging and drift readings | the same endpoint, five calls |
| the equity order rules | the venue's create-order reference, not called |
| the Deribit service details | the issue, carried over unconfirmed |
| the six venue counts on this branch | `venues_for_class`, one running process |
| Coinbase's six registered sectors | `src/gui/main_tabs/asset_class_surface.py, in EXTRA_VENUE_CLASSES` |
| the recorded half of a venue's sectors | `src/gui/main_tabs/asset_class_surface.py, in recorded_venue_classes` |
| what a venue does serve | `src/gui/main_tabs/asset_class_surface.py, in venue_served_classes` |
| the drawn Forex panel and its 0-pixel pairs | the Settings dialog, one running process |
| the 11 stock groups and the code table | `src/trading/stock_groups.py, in INDUSTRY_CODE_GROUPS`, over the codes of https://www.sec.gov/search-filings/standard-industrial-classification-sic-code-list |
| the SEC's ten requests a second and its contact | https://www.sec.gov/os/accessing-edgar-data |
| the SEC company record and its code | https://www.sec.gov/search-filings/edgar-application-programming-interfaces |
| Yahoo's eleven sector words | https://finance.yahoo.com/sectors/ |
| the five size bands | https://www.finra.org/investors/insights/market-cap |
| the two style cuts | https://mba.tuck.dartmouth.edu/pages/faculty/ken.french/Data_Library/six_portfolios.html |
