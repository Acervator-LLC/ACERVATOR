"""The Scrum/Fold cycle's sizing arithmetic, one definition of each figure.

``ScrummingBot.tick``, ``TickPhaseMixin``, ``ExecutionEngineMixin`` and
``FoldTrancheAccountingMixin`` call these at the sites that computed each figure
inline, and ``back_test.walk`` calls the same functions over a ``SimPosition``.
``priced_usd`` through ``cartridge_threshold_usd`` each answer the expression
their Live site held, in that site's operand order, holding no state.
``unit_rule`` answers the rule ``CITED_UNIT_RULES`` cites for an asset class on
a venue, ``scrum_units`` and ``fold_units`` size under that rule through
``sized_units``. ``plan_source_price`` reads the scrum price a fold plan
re-enters against, and ``opposing_trade_distances`` reads the distance between
each fold and that scrum over a run's pairs. ``tradeable_answer`` measures
``smallest_order_usd`` against an excess for the Market Inspector's ticker rows.

OVERTAKEN: "``unit_rule`` answers the rule ``CITED_UNIT_RULES`` cites for an
asset class on a venue, ``scrum_units`` and ``fold_units`` size under that rule
through ``sized_units``".
``sized_order`` is the one place an order's amount is sized: a market's own
recorded ``MarketRules`` floor it through ``amount_on_increment`` and refuse it
through ``steps_below_minimum``, and ``CITED_UNIT_RULES`` answers through
``sized_units`` only where no record was recorded. Every ``SizedOrder`` carries
the ``RULE_SOURCE`` that sized it and the refusal reason behind zero units.

OVERTAKEN: "``CITED_UNIT_RULES`` answers through ``sized_units`` only where no
record was recorded."
``market_unit_rule`` is the one place that says which rule governs one market:
``recorded_unit_rule`` reads the venue's own step and ``unit_rule`` answers the
sector where the venue published none, with ``WHOLE_UNITS`` winning wherever
either reads it. ``variant_holds_market`` holds ``VARIANT_WHOLE_UNIT`` for such
a market and ``position_minimum_refusal`` refuses its opening order under
``opening_position_minimum``, which reads the bot's own
``whole_unit_opening_units`` and floors it at ``WHOLE_UNIT_POSITION_MINIMUM``.

OVERTAKEN: "``recorded_unit_rule`` reads the venue's own step and ``unit_rule``
answers the sector where the venue published none".
``permitted_order_shape`` answers before all of them for a market whose own
record publishes a permission set, naming the one member of ``SIZE_SHAPES`` that
set and ``session_size_shapes`` leave, and ``size_shape_refusal`` names the
permission where they leave none; ``venue_variant`` answers
``VARIANT_PERMITTED_SHAPE`` for such a market. ``session_unit_rule`` answers
next, reading ``WHOLE_UNITS`` while the market's own session takes a whole unit
alone at the moment the order is sized, and ``session_for`` names that session
off the market's own record with ``CITED_VENUE_SESSIONS`` answering where the
record carries none.

OVERTAKEN: "``venue_variant`` answers ``VARIANT_PERMITTED_SHAPE`` for such a
market."
``sector_variant`` is the one place that names the variant one market trades
under: ``SECTOR_VARIANTS`` names it off the sector, and ``VARIANT_WHOLE_UNIT``
answers ahead of the sector while ``whole_unit_order_usd`` costs more than the
excess. ``venue_variant`` answers the venue's order-formatting mechanic beside
it, one ``MECHANIC_MARKETS`` name per market, which ``market_permits_close`` and
``market_replaces_market_order`` read on the order path.
"""

from __future__ import annotations

import math
import statistics
from dataclasses import dataclass
from decimal import ROUND_CEILING, ROUND_FLOOR, Decimal, InvalidOperation
from typing import Any, Optional, Sequence

from ...exchange.base import SETTLEMENT_DAY_SECONDS
from ..bot_container import as_finite_float
from ...stocks.market_hours import MarketSession, accepts_order, session_at
from ..container.config import CEILING_MULTIPLE_MAX, CEILING_MULTIPLE_MIN
from ..stack_math import is_shadow
from ..otd_math import (
    WIRE_ABSENT_PCT,
    DistanceSettings,
    clamped_wire_pct,
    fold_rebuy_price,
)

#: The ``state`` an ``ExtractorBot`` writes on a position below its entry value.
DRAWDOWN_STATE = "drawdown"

#: The two unit rules a venue's published documentation states for an asset
#: class: an order may name a fraction of a unit, or only whole units.
FRACTIONAL_UNITS = "fractional"
WHOLE_UNITS = "whole"
UNIT_RULES = (FRACTIONAL_UNITS, WHOLE_UNITS)

#: A unit count within this of a whole number reads as that whole number: the
#: ninth decimal, the most an Alpaca ``qty`` carries.
WHOLE_UNIT_GRAIN = 1e-9

#: The two asset classes the determination table cites, spelled as
#: ``ata_spm.ASSET_CLASSES`` spells them.
CLASS_CRYPTO = "crypto"
CLASS_STOCKS = "stocks"

# OVERTAKEN, the comment above reading "The two asset classes the determination
# table cites": all six of ``ata_spm.ASSET_CLASSES`` are spelled here, and
# ``ata_spm`` imports this module so the spellings cannot be imported from it.
CLASS_COMMODITIES = "commodities"
CLASS_FOREX = "forex"
CLASS_INDICES = "indices"
CLASS_FUTURES_PERPS = "futures_perps"

#: The book spread an order of each asset class tolerates, a fraction of the mid price.
SPREAD_TOLERANCE_BY_CLASS: dict[str, float] = {CLASS_CRYPTO: 0.04, CLASS_STOCKS: 0.02}

#: The book spread a class ``SPREAD_TOLERANCE_BY_CLASS`` holds no figure for tolerates.
SPREAD_TOLERANCE_DEFAULT: float = 0.02


def class_tolerance(asset_class: str) -> float:
    """The ``SPREAD_TOLERANCE_BY_CLASS`` figure of ``asset_class``, else ``SPREAD_TOLERANCE_DEFAULT``."""
    return SPREAD_TOLERANCE_BY_CLASS.get(asset_class, SPREAD_TOLERANCE_DEFAULT)


#: The unit rule each ``(asset class, venue)`` trades under, one row per rule
#: the manual's determination table cites from the venue's published page. A
#: pair absent here has no cited rule and is not simulated.
# OVERTAKEN, the comment above reading "A pair absent here has no cited rule and
# is not simulated": every one of ``ata_spm.ASSET_CLASSES`` has a Coinbase row,
# so no sector the venue serves falls to ``NO_SIZE_RULE``.
CITED_UNIT_RULES: dict[tuple[str, str], str] = {
    (CLASS_CRYPTO, "coinbase"): FRACTIONAL_UNITS,
    # Robinhood publishes asset_increment to 18 decimal places.
    (CLASS_CRYPTO, "robinhood"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "alpaca"): FRACTIONAL_UNITS,
    # Alpaca holds a row in each of the four sectors its own AssetClass words
    # reach. Crypto and commodities are fractional on the venue's own sentence,
    # "All cryptocurrency assets are fractionable but the supported decimal
    # points vary depending on the cryptocurrency", and its one commodity market
    # is the gold token PAXG/USD on that same route. Indices is whole, because
    # an index reaches an order as an option and its own Index Options page
    # lists under "Not supported: IOC/FOK, trailing stop, notional, fractional
    # contracts, extended hours, calendar/diagonal spreads".
    (CLASS_CRYPTO, "alpaca"): FRACTIONAL_UNITS,
    (CLASS_COMMODITIES, "alpaca"): FRACTIONAL_UNITS,
    (CLASS_INDICES, "alpaca"): WHOLE_UNITS,
    # Schwab holds a row in all six sectors, and five of the six are whole
    # because the market the sector reaches is a dated contract. Its own
    # futures-markets table lists 139 unique contracts under ten families it
    # names itself, and publishes a Multiplier, a Minimum Tick Size and a
    # Settlement word on every one: stocks 55, commodities 47, indices 14,
    # crypto 8, forex 8 and 7 under Interest Rates, a sector this platform does
    # not draw. stocks is the one fractional row, because the equity itself is
    # fractional on the venue's own sentence "Own fractional shares of most
    # U.S.-listed stocks and ETFs for as little as $1", and its own brokerage
    # agreement sets the grain: "Schwab calculates the quantity, unit price, and
    # market price out to four decimal places if necessary". Its 55 single-stock
    # futures still read whole, because ``recorded_unit_rule`` reads the
    # recorded step ahead of this row. crypto is whole for the same reason: the
    # eight CME contracts over bitcoin, ether, solana and XRP are what the
    # sector reaches, and the Schwab Crypto spot account, which rounds down to
    # its own "Supported Decimal Place", is not open — "you cannot currently buy
    # and sell individual cryptocurrencies through a Schwab brokerage account".
    # forex is whole on both of its markets: the 8 Currency contracts are whole
    # contracts, and the 70 spot pairs trade in lots the venue's own page sizes
    # at "100,000 units", "10,000 units" and "1,000-unit increments", each a
    # whole number of units. That answers issue row 11 without a third member of
    # ``UNIT_RULES``: a lot is a whole unit count, so ``WHOLE_UNITS`` holds it.
    (CLASS_CRYPTO, "schwab"): WHOLE_UNITS,
    (CLASS_STOCKS, "schwab"): FRACTIONAL_UNITS,
    (CLASS_COMMODITIES, "schwab"): WHOLE_UNITS,
    (CLASS_FOREX, "schwab"): WHOLE_UNITS,
    (CLASS_INDICES, "schwab"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "schwab"): WHOLE_UNITS,
    # Interactive Brokers holds a row in all six sectors, and two of the six are
    # fractional because the venue's own API page excepts exactly two. Quoted
    # whole from its order-type Notes & Limitations page: "Interacive Brokers
    # APIs do not support fractional or cash quantity trading with exception to
    # Cryptocurrencies and Forex trading." Its own minimum-order FAQ gives the
    # whole-unit figure for everything else: "Nearly every product offered by
    # IBKR has NO minimum order size. You can place trades with an order size as
    # low as 1 share, 1 contract, 1 unit of currency." crypto is fractional at
    # the grain its own FAQ publishes, "The minimum order size is .00000001",
    # and forex is fractional because its own FX Pairs page sizes an order in
    # units of the first currency with no step named.
    # stocks is the row that inverts alpaca and schwab, and the inversion is the
    # venue's own. Its Fractional Trading page offers a fraction of a share --
    # "Invest as little as USD 1" -- and names the six platforms reaching one:
    # Trader Workstation, IBKR Mobile on four devices, and Client Portal. The
    # API is not among them, and the page that names the API refuses the
    # fraction, so an order this program composes names whole shares.
    # commodities, indices and futures_perps are whole contracts: US Spot Gold
    # prices "in Quantities as Small as 1 Ounce", and every index and futures
    # market the venue lists is a dated contract carrying its own multiplier.
    (CLASS_CRYPTO, "ibkr"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "ibkr"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "ibkr"): WHOLE_UNITS,
    (CLASS_FOREX, "ibkr"): FRACTIONAL_UNITS,
    (CLASS_INDICES, "ibkr"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "ibkr"): WHOLE_UNITS,
    # tastytrade holds a row in all six sectors.
    # ``/instruments/quantity-decimal-precisions`` publishes a crypto step --
    # "The value defines how many decimal places a quantity may use; for example
    # BTC/USD has a precision of 8... A value of 0 means the instrument must
    # trade in whole numbers."
    # crypto is fractional at the eight decimals that route publishes, and its
    # own pricing table charges "1% per total purchase to open" with BTC and ETH
    # at 0.75%. stocks is whole: the Orders page gives a leg quantity as "Whole
    # number, or decimal for crypto". commodities, forex, indices and
    # futures_perps are whole contracts: the sector's market is one of the 68
    # dated contracts its own Available Futures Products page names, each
    # carrying its own ``contract-size`` and ``notional-multiplier``.
    (CLASS_CRYPTO, "tastytrade"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "tastytrade"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "tastytrade"): WHOLE_UNITS,
    (CLASS_FOREX, "tastytrade"): WHOLE_UNITS,
    (CLASS_INDICES, "tastytrade"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "tastytrade"): WHOLE_UNITS,
    # webull holds a row in all six sectors, and stocks is whole for a reason no
    # broker before it gave. Its own Stock Trading page caps the fraction at one
    # share on both of the two entry shapes it publishes: "Only ``MARKET``
    # orders are supported for fractional trading. The quantity must be between
    # 0 (exclusive) and 1 (inclusive), and the order value must be at least $5",
    # and its own ``total_cash_amount`` field reads "Amount must be less than
    # the price of 1 share". So a scrum of 1.57 shares cannot be sent as 1.57,
    # and the step an order takes is one share. Its own instrument profile does
    # carry ``fractionable`` per equity, which ``recorded_unit_rule`` reads, and
    # the flag names the sub-one-share entry this engine's arithmetic never
    # produces.
    # crypto is fractional: its own order schema reads "Crypto trading supports
    # quantities with up to 8 decimal places" and its own Crypto Trading page
    # names the floor, "Smallest tradable amount 0.00000001".
    # commodities, forex, indices and futures_perps are whole contracts: each
    # sector's market is one of the 22 contracts its own futures table serves,
    # every one carrying its own multiplier, and the order route states the
    # shape itself -- "For futures, only quantity orders are supported."
    (CLASS_CRYPTO, "webull"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "webull"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "webull"): WHOLE_UNITS,
    (CLASS_FOREX, "webull"): WHOLE_UNITS,
    (CLASS_INDICES, "webull"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "webull"): WHOLE_UNITS,
    # etrade holds a row in all six sectors and every one is whole, and the
    # reason on the four equity sectors is a side and not a size. Quoted whole
    # from its own Fractional Shares FAQ: "For eligible listed Reg-NMS
    # securities, you may place a buy or buy to cover order for any decimal
    # quantity up to 3 decimals, with a minimum notional amount of $5.00." The
    # grant is to the buy side alone and this engine's scrum is a sale, so a
    # scrum of 1.57 shares has no permitted entry shape and the step an order
    # takes is one share. Its own Order API error 8301 gives the same ceiling
    # from the other direction: "Orders with fractional quantities exceeding
    # three decimal places cannot be accepted."
    # That is a sixth distinct answer. Alpaca and Schwab are fractional
    # venue-wide, Interactive Brokers' API is whole venue-wide, tastytrade
    # publishes it per equity and Webull caps the fraction at one share; this
    # venue grants it per side.
    # No route and no field names which symbols are eligible, so no record can
    # carry a finer step: "Fractional share trading will be introduced for a
    # pilot group of securities beginning with the S&P 100... Additional
    # securities may also be restricted, and eligibility can change at any
    # time." ``etrade_connector.size_increment`` writes one whole share on every
    # recorded market and ``recorded_unit_rule`` reads it as ``WHOLE_UNITS``.
    # commodities, indices and crypto are whole for the same reason: each
    # reaches an order as a fund share, which is the same listed Reg-NMS
    # security. forex and futures_perps are whole contracts, each one of the 26
    # contracts on its own futures product table, every one carrying its own
    # tick size.
    (CLASS_CRYPTO, "etrade"): WHOLE_UNITS,
    (CLASS_STOCKS, "etrade"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "etrade"): WHOLE_UNITS,
    (CLASS_FOREX, "etrade"): WHOLE_UNITS,
    (CLASS_INDICES, "etrade"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "etrade"): WHOLE_UNITS,
    # Fidelity holds a row in the four sectors its own pages list a product in,
    # and it is the seventh different fractional answer among the brokers: the
    # fraction reaches both sides at a three-decimal grain, then the session
    # takes it away. Quoted whole: "Fractional share quantities can be entered
    # out to 3 decimal places (.001) as long as the value of the order is at
    # least $1.00. Executions will be rounded down to the nearest .001 shares",
    # and on the sale, "any future sell orders will need to include the whole and
    # fractional share amounts that you want to trade". stocks and indices are
    # the same object, a listed NMS share -- "With fractional shares or
    # dollar-based orders, you can trade National Market System (NMS)
    # exchange-listed stocks" -- so both read FRACTIONAL_UNITS, and
    # ``session_unit_rule`` raises both to WHOLE_UNITS outside 9:30-16:00 ET on
    # the venue's own sentence, "Both dollar-based and fractional share orders
    # are only eligible for execution during normal market hours". crypto is
    # fractional on its own ticket, which takes a coin amount with "trade sizes
    # as low as $1". commodities is the one whole row, because the physical metal
    # is sold by its own table in "Whole ounces, or whole numbers of coins"; its
    # fund-share route is the equity's and ``recorded_unit_rule`` reads the
    # recorded step ahead of this row for a market on either route. forex and
    # futures_perps take no row because the venue lists no product in either.
    (CLASS_CRYPTO, "fidelity"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "fidelity"): FRACTIONAL_UNITS,
    (CLASS_INDICES, "fidelity"): FRACTIONAL_UNITS,
    (CLASS_COMMODITIES, "fidelity"): WHOLE_UNITS,
    (CLASS_FOREX, "coinbase"): FRACTIONAL_UNITS,
    (CLASS_STOCKS, "coinbase"): WHOLE_UNITS,
    (CLASS_COMMODITIES, "coinbase"): WHOLE_UNITS,
    (CLASS_INDICES, "coinbase"): WHOLE_UNITS,
    (CLASS_FUTURES_PERPS, "coinbase"): WHOLE_UNITS,
    # The seven venues listing a tokenised stock hold no stocks row, because
    # every one of the 4562 markets their own stocks categories list publishes a
    # size step, which ``recorded_unit_rule`` reads ahead of this table. Read
    # 2026-10-11: okxus and okx publish ``lotSz`` 0.000001 to 0.001 on the 143
    # tokenised spot markets both hosts list, and 1 on 16 of okx's 265 equity
    # contracts; bitget publishes ``quantityPrecision`` 0, which is the whole
    # unit, on 66 of its 2809 spot stock markets, and 1 to 5 on the other 2743
    # and on all 332 of its equity perpetuals;
    # kucoin publishes ``baseIncrement`` 0.001 or 0.01 on its 5 spot xStock
    # pairs and ``lotSize`` 1 on all 155 equity perpetuals; mexc publishes
    # ``baseAssetPrecision`` 2 to 4 on the 167 markets of its Tokenized Stocks
    # and Pre-IPO plates and ``volUnit`` 1 on all 409 of its stock contracts;
    # cryptocom publishes ``qty_tick_size`` 1 on 4 of its 134 equity and
    # pre-IPO perpetuals and 0.001 to 0.1 on the other 130. 3912 of the 4562
    # step in fractions, 650 in whole units and 0 leave the step unpublished, so
    # a row for any of the seven would never fire while a record is read.
    # gemini lists no stock market at all, which is unestablished and not whole:
    # its own stocks page reads "Stocks are currently available in the Gemini
    # UI. API trading and developer documentation are coming soon."
}

#: The sector one base code belongs to on one venue, read from that venue's own
#: published product name. ``market_asset_class`` answers this ahead of the
#: recording and ahead of its own code-set reading, so it governs a venue that
#: publishes no asset-category field on any credential-free endpoint.
#:
#: Two venues hold rows. The first is bitfinex, whose configuration reference
#: documents fifteen keys
#: and no category among them. The venue names each product in its own
#: announcement feed at ``api.bitfinex.com/v2/posts/hist`` instead, and its
#: Derivatives page lists the families as "crypto, commodities, FX, equities and
#: volatility perpetual swaps". The announcement names, read 2026-10-10:
#: "UK Oil (UKOILF0:USTF0)"; "GERMANY 40", "SPAIN 35", "EUROPE 50", "FRANCE 40",
#: "UK 100", "AUSTRALIA 200", "HONG KONG 50", "JAPAN 225"; and "Bitcoin Implied
#: Volatility Index (BVIVF0:USTF0)" with "Ethereum Implied Volatility Index
#: (EVIVF0:USTF0)". An index perpetual records under its index because the
#: sector belongs to the underlying and the contract form rides on the listing,
#: the same reading ``INDEX_FUTURES_ASSET_TYPES`` takes off Coinbase's own
#: label.
#:
#: The three crypto rows undo a ticker collision the venue refutes itself.
#: ``MNT`` is the ISO code for the Mongolian tugrik and bitfinex's own
#: ``pub:map:currency:label`` reads "Mantle", with ``pub:map:currency:pool``
#: naming the ETH network; ``USDC`` and ``USDT`` are dollar tokens quoted
#: against the dollar, so neither pair holds two currencies. Silver, palladium,
#: platinum and Tether Gold need no row because ``PRECIOUS_METAL_CODES`` and
#: ``TOKEN_UNDERLYING_CODES`` already answer commodities for them, and the euro
#: and sterling markets need none because ``FIAT_CURRENCY_CODES`` already
#: answers forex, which the venue's own labels "Euro" and "Pound Sterling"
#: confirm.
#:
#: The second venue is gemini, whose own ``/v1/symbols/details/all`` serves
#: eleven keys per row and no asset category among them: ``product_type`` takes
#: ``spot`` and ``swap`` and ``contract_type`` takes ``vanilla`` and ``linear``,
#: both naming the product form ``is_contract_market`` already reads. Its three
#: rows undo the same collision, and gemini's own ``/v1/pricefeed`` settles each
#: one: ``USD1USD`` 0.99935, ``USDCUSD`` 0.99983 and ``USDTUSD`` 0.999 are
#: dollar tokens quoted against the dollar, while ``AUDUSD`` 0.70147668 and
#: ``EURUSD`` 1.15087 are the cross rates ``FIAT_CURRENCY_CODES`` already
#: answers forex for. Pax Gold and Tether Gold need no row because
#: ``TOKEN_UNDERLYING_CODES`` redeems both onto ``XAU``, which the same feed
#: prices at 4201.22 and 4175.2197 a unit.
#:
#: The third venue is bitstamp, and its seven rows are the one venue publishing
#: a sector it gains nothing from recording. Its ``/api/v2/markets/`` carries an
#: ``asset_class`` on the 20 ``PERPETUAL`` rows and on none of the 251 ``SPOT``
#: rows — ``CRYPTO`` 13, ``COMMODITIES`` 4, ``ETF`` 2, ``FX`` 1 — and its own
#: launch page names the same four in words: "FX: EUR/USD", "Equity indices:
#: QQQ, EWY", "Commodities: Gold, Silver, WTI, Brent". A
#: ``VENUE_ASSET_SECTOR_RECORDS`` row on that endpoint names a sector for 7 of
#: 123 base codes and costs four real markets to gain six, because
#: ``market_asset_class`` reads ``PRECIOUS_METAL_CODES`` and
#: ``FIAT_CURRENCY_CODES`` only while ``published`` is None: ``GBP/USD`` and
#: ``SGD/USD`` fall from forex to crypto and ``PAXG/USD`` and ``PAXG/EUR`` fall
#: from commodities to crypto. These rows take the six gains and cost nothing.
#: ``ETF`` records under indices because the venue's own word for both markets
#: is "Equity indices" and 0 of its 271 markets name a single company.
#:
#: ``MNT`` undoes the same collision bitfinex's row undoes: bitstamp's own
#: ``/api/v2/currencies/`` names it "Mantle" with ``type`` ``crypto``, so
#: neither of its two markets holds the Mongolian tugrik. That list serves 170
#: rows and names ``type`` ``fiat`` on four codes alone — ``EUR`` "Euro",
#: ``GBP`` "British Pound", ``SGD`` "Singapore dollar" and ``USD`` "U.S.
#: dollar" — which ``FIAT_CURRENCY_CODES`` already answers forex for, and
#: ``crypto`` on the rest, ``XSGD`` "StraitsX Singapore Dollar", ``EURCV`` "EUR
#: CoinVertible", ``RLUSD`` "Ripple USD" and ``USDG`` "Global Dollar" among
#: them. ``PAXG`` needs no base row because ``TOKEN_UNDERLYING_CODES`` redeems
#: it onto ``XAU``; its perpetual needs a market row, because the venue files
#: that one contract under ``CRYPTO``.
#:
#: The fourth venue is cryptocom, and its three rows are what a
#: ``VENUE_ASSET_SECTOR_RECORDS`` row costs. That record names a sector for 171
#: of the venue's 587 base codes off its own ``product_type`` field, which also
#: switches off ``TOKEN_UNDERLYING_CODES``, ``PRECIOUS_METAL_CODES`` and
#: ``FIAT_CURRENCY_CODES`` for the whole venue. ``PAXG`` and ``XAUT`` each base
#: four markets the venue files under ``DIGITAL_CURRENCIES``, and each redeems
#: for gold, so both rows restore the commodities every one of those eight read
#: before the record. ``EURC`` bases one market, ``EURC/USD``, a euro token
#: against the dollar, which holds two currencies. No cryptocom base code needs
#: the market grain: of its 587 codes, three carry two ``product_type`` words —
#: ``BTC``, ``ETH`` and ``SHIB``, each ``DIGITAL_CURRENCIES`` beside the empty
#: field its dated futures carry — and both words resolve to the same empty
#: family. ``MNT`` and ``SGD`` need no row either: neither bases a cryptocom
#: market.
#:
#: The fifth venue is mexc, and its three rows are three national currencies its
#: own ``conceptPlates`` groups under ``Stablecoins`` and ``Innovation`` rather
#: than under a currency word, so its ``VENUE_ASSET_SECTOR_RECORDS`` rows name
#: them nothing and each falls from forex to crypto. mexc's own
#: ``/api/v3/ticker/price`` settles all three: ``PLNUSDT`` 0.2546 is the zloty,
#: which its own ``fullName`` also spells "Polish Zloty"; ``ARSUSDT`` 0.0006163
#: is the Argentine peso and ``MXNUSDT`` 0.0564 the Mexican peso, and the venue
#: groups both beside its euro and real tokens under ``Stablecoins``. Each bases
#: one or two markets and every one is quoted in a dollar token, so the base
#: code carries them. Six codes the same reading drops need no row, because the
#: venue's own name or plate refutes the currency: ``MNT`` is "Mantle" at 0.5613
#: against a tugrik near 0.00028, ``SCR`` is "Scroll" at 0.02577 against a
#: Seychellois rupee near 0.068, ``TOP`` is "TOP Network" at 0.0000695 against a
#: Tongan pa'anga near 0.42, ``RON`` is "RONIN", ``BOB`` sits in the venue's own
#: ``BTC Ecosystem`` plate and ``COP`` in its ``DeFi`` plate. ``NOK``, ``AMD``
#: and ``SGD`` need no row either: none of the three bases a single mexc market,
#: spot or contract.
#:
#: The one alpaca row is the first broker row, and ``alpaca_connector.
#: asset_sector`` reads this table ahead of the venue's own class word. Alpaca's
#: ``AssetClass`` enum holds ten words and none of them names a commodity, so
#: ``PAXG`` would record as crypto under its own word; the token redeems for
#: gold, which ``PRECIOUS_METAL_CODES`` and the cryptocom row above already
#: answer commodities for. ``PAXG`` bases exactly one alpaca market,
#: ``PAXG/USD``, which priced at 4185.0 on the venue's own credential-free bar
#: route, so the base code is the right grain and the record costs no market.
#: ``NOK``, ``AMD``, ``COP`` and ``SGD`` need no alpaca row: each is a listed US
#: equity on this venue, none bases one of its 73 crypto pairs, and the equity
#: reading is the one its own ``us_equity`` class word gives.
#:
#: The one ibkr row is the alpaca reading on the same token. ``PAXG`` is on
#: Interactive Brokers' own crypto table, which lists 20 tokens and marks "PAXG
#: (Pax Gold)" on both Paxos and zerohash, so its record carries the venue's own
#: ``CRYPTO`` security type and would read crypto. The token redeems for gold,
#: which ``PRECIOUS_METAL_CODES`` and the alpaca and cryptocom rows above
#: already answer commodities for. ``NOK``, ``SGD``, ``AMD`` and ``COP`` need no
#: ibkr row: ``NOK`` and ``SGD`` are two of the 28 currency legs its own Spot
#: Currencies page names and the venue writes a currency market as two codes
#: joined by a dot, so ``ibkr_connector.currency_pair_symbol`` separates the
#: krone from Nokia and leaves a bare code as the equity; ``AMD`` and ``COP``
#: name 0 of those 28 legs, so each keeps the equity its own ``STK`` word gives.
#:
#: tastytrade holds no row. Its own Available Cryptocurrencies page names 26
#: coins and ``PAXG`` and ``XAUT`` name 0 of them, so no gold token records under
#: crypto there, and the four codes ``USDC``, ``USDT``, ``PYUSD`` and ``RLUSD``
#: are "stablecoin tokens" it accepts for funding and not markets -- each answers
#: no record on its own ``/symbols/search/`` route, where all 26 coins do.
#: ``NOK``, ``SGD``, ``AMD`` and ``COP`` need no row either: the venue writes a
#: currency market as two codes joined by a slash, so
#: ``tastytrade_connector.currency_pair_symbol`` separates the krone from Nokia
#: and a bare code stays the equity its own ``Equity`` word gives.
#:
#: webull holds no row, and one half of that is established and the other is
#: counted. The established half is the collision: every instrument record and
#: every order carries an ``instrument_type``, so a bare code is read by its own
#: product and not by its spelling, and a currency market is a dated contract
#: whose symbol is the product code plus a month letter and a year digit --
#: ``MCD`` is McDonald's as an equity symbol and Micro CAD/USD only as a futures
#: ``code``, and ``MET``, ``SIL`` and ``MES`` read the same way. All 22 product
#: codes its own futures table serves are three characters and 0 of them is the
#: symbol an order carries.
#: The counted half is the coin set: its own credential-free pages name 3 coins
#: of the "70+ crypto assets" they claim -- "including Bitcoin (BTC), Ethereum
#: (ETH), Solana (SOL), and more" -- and the full list sits behind
#: ``/trading/instruments/crypto/profiles/list``, which takes a credential. None
#: of the 3 needs a finer sector, and a row for a code no page names would be a
#: belief and not a reading.
#:
#: etrade holds no row, and the reason is that no E*TRADE base code is ambiguous
#: on the route this platform reaches. Every quote, portfolio and transaction
#: record carries ``Product.securityType`` off one enum — ``BOND, EQ, INDX, MF,
#: MMF, OPTN, INVALID`` — so a bare code is read by the type the venue gives it
#: and never by its spelling, and ``etrade_connector.asset_sector`` reads that
#: one field. ``NOK`` is Nokia, ``AMD`` is Advanced Micro Devices and ``COP`` is
#: ConocoPhillips here, because no currency leg exists in any route: the order
#: request's own ``currency`` field is the order's settlement currency and its
#: enum is ``USD, EUR, GBP, HKD, JPY, CAD`` with no pair, and over the 32
#: us.etrade.com pages read "currency pair" names 0. No etrade symbol needs
#: ``market_inspector_fetcher.STABLECOIN_DENYLIST`` either.
CITED_VENUE_BASE_SECTORS: dict[tuple[str, str], str] = {
    ("bitfinex", "UKOIL"): CLASS_COMMODITIES,
    ("bitfinex", "AUSTRALIA200IX"): CLASS_INDICES,
    ("bitfinex", "EUROPE50IX"): CLASS_INDICES,
    ("bitfinex", "FRANCE40IX"): CLASS_INDICES,
    ("bitfinex", "GERMANY40IX"): CLASS_INDICES,
    ("bitfinex", "HONGKONG50IX"): CLASS_INDICES,
    ("bitfinex", "JAPAN225IX"): CLASS_INDICES,
    ("bitfinex", "SPAIN35IX"): CLASS_INDICES,
    ("bitfinex", "UK100IX"): CLASS_INDICES,
    ("bitfinex", "BVIV"): CLASS_INDICES,
    ("bitfinex", "EVIV"): CLASS_INDICES,
    ("bitfinex", "MNT"): CLASS_CRYPTO,
    ("bitfinex", "USDC"): CLASS_CRYPTO,
    ("bitfinex", "USDT"): CLASS_CRYPTO,
    ("gemini", "USD1"): CLASS_CRYPTO,
    ("gemini", "USDC"): CLASS_CRYPTO,
    ("gemini", "USDT"): CLASS_CRYPTO,
    ("bitstamp", "BRENT"): CLASS_COMMODITIES,
    ("bitstamp", "GOLD"): CLASS_COMMODITIES,
    ("bitstamp", "SILVER"): CLASS_COMMODITIES,
    ("bitstamp", "WTI"): CLASS_COMMODITIES,
    ("bitstamp", "EWY"): CLASS_INDICES,
    ("bitstamp", "QQQ"): CLASS_INDICES,
    ("bitstamp", "MNT"): CLASS_CRYPTO,
    ("alpaca", "PAXG"): CLASS_COMMODITIES,
    ("cryptocom", "PAXG"): CLASS_COMMODITIES,
    ("cryptocom", "XAUT"): CLASS_COMMODITIES,
    ("cryptocom", "EURC"): CLASS_FOREX,
    ("mexc", "ARS"): CLASS_FOREX,
    ("mexc", "MXN"): CLASS_FOREX,
    ("mexc", "PLN"): CLASS_FOREX,
    ("ibkr", "PAXG"): CLASS_COMMODITIES,
    # FIDD is Fidelity's own dollar token and records under crypto, never under
    # forex. Quoted whole: "The Fidelity Digital Dollar (FIDD) is a stablecoin
    # pegged 1:1 to the US dollar and issued by Fidelity Digital Assets as an
    # ERC-20 token on the Ethereum network." That is the reading this table
    # already takes for gemini's USD1 and bitfinex's USDC and USDT.
    ("fidelity", "FIDD"): CLASS_CRYPTO,
}


def venue_base_sector(venue: Any, base: Any) -> Optional[str]:
    """The sector ``CITED_VENUE_BASE_SECTORS`` cites for one base code on one
    venue, or None when the table cites none for the pair.

    ``market_asset_class`` reads this second, so a venue publishing no
    asset-category field still records the sector its own product name gives.
    """
    key = (str(venue or "").strip().lower(), str(base or "").strip().upper())
    return CITED_VENUE_BASE_SECTORS.get(key)


#: The sector one unified symbol belongs to on one venue, where that venue's own
#: product names place two of its markets in different sectors under a single
#: base code. ``market_asset_class`` reads this ahead of everything, because a
#: base code is the wrong grain for these three markets and no base-keyed row
#: can separate them.
#:
#: Every kucoin row and every bitstamp row is the venue's own word.
#:
#: ``BNC`` is two assets. Its spot market is the token kucoin's own
#: ``/api/v3/currencies`` calls "Bifrost"; its perpetual, ``BNCUSDTM``, carries
#: ``assetClass`` ``STOCK``, ``marketType`` ``NASDAQ`` and ``subMarketType``
#: ``US.STOCK``, and prices off ``binance_index``, ``binance_futures`` and
#: ``finnhub``, an equity vendor. The venue's own asset record therefore names
#: stocks for the code, which is right for the contract and wrong for the token.
#:
#: ``USDC/EUR`` and ``USDT/EUR`` hold a dollar token against a national
#: currency, which ``TOKEN_UNDERLYING_CODES`` and ``FIAT_CURRENCY_CODES``
#: already read as forex. KuCoin names the legs "USD Coin", "Tether" and
#: "Euro", and groups both pairs under its own spot ``market`` word ``FIAT``.
#: They are the legs of the bitfinex ``EUR/USDT`` row this table already keeps
#: as forex, swapped. The base code cannot carry them, because ``USDC`` also
#: bases ``USDC/USDT`` and ``USDT`` also bases ``USDT/USDC``, and a dollar token
#: quoted against a dollar token holds no second currency.
#:
#: The bitstamp rows separate six markets no base code can. ``PAXG`` bases three
#: markets: its two spot pairs redeem for gold, which ``TOKEN_UNDERLYING_CODES``
#: and ``PRECIOUS_METAL_CODES`` already answer commodities for, while its
#: perpetual carries ``asset_class`` ``CRYPTO`` on the venue's own
#: ``/api/v2/markets/`` and sits in the crypto list of its own launch page
#: beside BTC and ETH, so the row cites crypto. ``market_asset_class`` passes
#: the contract through ``ata_spm.contract_class``, so it records under
#: futures_perps, and the spot pairs are left alone.
#:
#: The other five undo a currency reading on a market holding one currency or
#: none. ``USDC/USD``, ``USDT/USD`` and ``EURC/EUR`` each quote a token against
#: the currency it redeems for, and ``USDC/USDT`` quotes two dollar tokens, so
#: no row holds two currencies — the reading bitfinex's and gemini's base rows
#: already take for the same codes. Each needs the market grain here and not a
#: base row, because ``USDC`` also bases ``USDC/EUR``, ``USDT`` also bases
#: ``USDT/EUR`` and ``EURC`` also bases ``EURC/USDC``, and those three do hold
#: two currencies. ``EURCV/USDC`` and ``EURCV/USDT`` hold a euro token against a
#: dollar token and read crypto without a row, because ``EURCV`` is in no
#: redemption map; bitstamp's own currency list names it "EUR CoinVertible",
#: and its third market, ``EURCV/EUR``, holds one currency and keeps the crypto
#: it already reads.
#:
#: The two mexc rows are the kucoin reading on mexc's own pairs. ``USDC`` bases
#: four mexc spot markets — ``USDC/USDF``, ``USDC/USDT``, ``USDC/EUR`` and
#: ``USDC/BRL`` — and a fifth perpetual, and only the last two hold a national
#: currency, so the base code cannot carry them. mexc's own
#: ``/api/v3/ticker/price`` reads ``USDCEUR`` 0.893 and ``USDCBRL`` 5.025, the
#: inverses of its own ``EURUSDT`` 1.1207 and ``BRLUSDT`` 0.1992, so each pair
#: is a dollar token against one national currency. mexc's three contract
#: ``mc-trade-zone-Forex`` codes that also base a spot market, ``EUR`` and
#: ``BRL``, need no row: every market under either holds a currency against a
#: dollar token.
#:
#: ``EWT`` is the third mexc row and the one base code its two hosts give to two
#: different assets. Its spot ``fullName`` is "Energy Web", a crypto token, and
#: its contract ``EWT_USDT`` carries ``mc-trade-zone-stockindex`` for the iShares
#: MSCI Taiwan fund, so the base-keyed record names the token an index. Driven
#: over all 3087 markets, it is the only such code: every other base code either
#: host names a sector for either sits on one host alone or names the same asset
#: on both, and no contract market takes its sector from the spot record.
#:
#: tastytrade holds no row. Its own ``instrument-type`` answers every market --
#: ``Equity``, ``Future``, ``Cryptocurrency``, ``Index`` and ``Currency Pair``
#: over 791 records on its own credential-free ``/symbols/search/`` route -- and
#: its own symbology separates every colliding code: a bare code is an equity, a
#: slashed pair is a currency pair or a crypto market, and a leading slash is a
#: dated contract. So no tastytrade market needs the finer grain.
#:
#: webull holds no row. Its own ``product_class_name`` answers every contract's
#: sector and its own ``instrument_type`` answers every other market's, so
#: ``webull_connector.asset_sector`` reads one field per record and no symbol
#: needs a finer grain. Four of the 22 contracts its own futures table serves
#: name a class this platform draws no sector for -- 10Y, 30Y, 2YY and 5YY, the
#: Micro Yield contracts of its own Interest Rates Futures group -- and all four
#: take ``webull_connector.FUTURES_DEFAULT_SECTOR``, which is the contract form
#: and a sector this platform does draw. That is the reading
#: ``ibkr_connector.FUTURES_FAMILY_SECTORS`` already takes for the same family.
#:
#: etrade holds no row. ``etrade_connector.FUND_SECTOR_SYMBOLS`` already carries
#: the per-symbol grain this table would, and it carries it on the connector
#: because the venue names those 22 funds by symbol on one page of its own:
#: "Available for SPY, QQQ, DIA, GLD, USO, TLT, SLV, UNG, IWM, SH, AGG, DOG,
#: EFA, EWA, EWJ, IJH, PSQ, RWM, VTI, XLE, XLF, and XLK". Four of the 22 track a
#: commodity and sixteen track an index; TLT and AGG track bonds, a sector this
#: platform does not draw, so both record under stocks through
#: ``etrade_connector.SECURITY_TYPE_SECTORS`` rather than under a sector that
#: does not exist. Every other etrade market takes its sector from
#: ``securityType`` alone, so no symbol needs a row here.
#:
#: fidelity holds no row. ``fidelity_connector.PRODUCT_SECTORS`` answers every
#: record's sector off its own ``product`` word, and no two fidelity products
#: share a symbol across sectors: the twelve records
#: ``fidelity_connector.PUBLISHED_PRODUCTS`` holds are five coins, three crypto
#: fund shares and four metals, each one unambiguous. ``FIDD`` is the one symbol
#: that needs a reading and it takes it on the base, through
#: ``CITED_VENUE_BASE_SECTORS``.
CITED_VENUE_MARKET_SECTORS: dict[tuple[str, str], str] = {
    ("kucoin", "BNC/USDT"): CLASS_CRYPTO,
    ("kucoin", "USDC/EUR"): CLASS_FOREX,
    ("kucoin", "USDT/EUR"): CLASS_FOREX,
    ("bitstamp", "PAXG/USD:USD"): CLASS_CRYPTO,
    ("bitstamp", "USDC/USD"): CLASS_CRYPTO,
    ("bitstamp", "USDC/USDT"): CLASS_CRYPTO,
    ("bitstamp", "USDT/USD"): CLASS_CRYPTO,
    ("bitstamp", "EURC/EUR"): CLASS_CRYPTO,
    ("bitstamp", "EURCV/USDC"): CLASS_FOREX,
    ("bitstamp", "EURCV/USDT"): CLASS_FOREX,
    ("mexc", "EWT/USDT"): CLASS_CRYPTO,
    ("mexc", "USDC/BRL"): CLASS_FOREX,
    ("mexc", "USDC/EUR"): CLASS_FOREX,
}


def venue_market_sector(venue: Any, symbol: Any) -> Optional[str]:
    """The sector ``CITED_VENUE_MARKET_SECTORS`` cites for one unified symbol on
    one venue, or None when the table cites none for the pair.

    ``market_asset_class`` reads this first, so a venue whose own asset record
    names one sector for a base code still records the sector its own product
    name gives each market under that code.
    """
    key = (str(venue or "").strip().lower(), str(symbol or "").strip().upper())
    return CITED_VENUE_MARKET_SECTORS.get(key)


#: ``fold_size_taper`` reads full size under this ratio and nothing at 1.0.
TAPER_START_RATIO = 0.5

#: How much of the size ``fold_size_taper`` takes off between the start ratio
#: and 1.0, so the taper lands at a tenth of the size there.
TAPER_DROP = 0.9

#: The Bollinger positions ``growth_cycle_side`` reads as the two extremes: the
#: cycle's consumed cap resets when ``bb_pos`` reaches the extreme opposite the
#: side the last growth fired on.
GROWTH_CYCLE_UPPER_BB = 0.75
GROWTH_CYCLE_LOWER_BB = 0.25

#: The side a fold's target growth is booked on, and the side a scrum-side
#: growth would be booked on.
GROWTH_SIDE_LOWER = "lower"
GROWTH_SIDE_UPPER = "upper"


def priced_usd(units: float, price: float, quote_to_usd: float = 1.0) -> float:
    """``units`` at ``price`` in USD: the position value ``ScrummingBot.tick``
    reads and the notional ``_tick_execute_scrum`` sizes."""
    return units * price * quote_to_usd


#: The quotes the program counts as dollars, so a market quoted in one reads no rate.
_USD_STABLE_QUOTES = frozenset(
    {
        "USD",
        "USDC",
        "USDT",
        "USDS",
        "USDP",
        "USDD",
        "DAI",
        "BUSD",
        "GUSD",
        "TUSD",
        "PYUSD",
        "FDUSD",
    }
)


def is_usd_stable_quote(currency: str) -> bool:
    """Return True when ``currency`` is a USD-equivalent stable quote."""
    return (currency or "").upper() in _USD_STABLE_QUOTES


def rate_quote(symbol: str) -> str:
    """The quote ``symbol`` reads a dollar rate for, empty for a dollar quote or a symbol naming none."""
    from ...exchange.market_rules_store import quote_currency

    quote = quote_currency(symbol).upper()
    return "" if is_usd_stable_quote(quote) else quote


def rate_symbol(quote: str) -> str:
    """The market whose last price is one unit of ``quote`` in dollars."""
    return f"{quote}/USD"


@dataclass(frozen=True)
class QuoteRate:
    """``rate_quote`` of one market and the dollars one unit of it buys, None while unread."""

    quote: str
    usd: Optional[float]


def quote_rate(symbol: Any, rate: Any) -> QuoteRate:
    """``symbol``'s ``QuoteRate``: 1.0 where ``rate_quote`` names no quote, else ``rate`` while finite and positive."""
    quote = rate_quote(str(symbol or ""))
    if not quote:
        return QuoteRate("", 1.0)
    if type(rate) not in (int, float) or not math.isfinite(rate) or rate <= 0.0:
        return QuoteRate(quote, None)
    return QuoteRate(quote, float(rate))


def quote_usd(amount: Optional[float], rate: QuoteRate) -> Optional[float]:
    """``amount`` of the quote currency in dollars at ``rate``, None while either is unread."""
    if amount is None or rate.usd is None:
        return None
    return amount * rate.usd


def rate_unread(cost: Optional[float], rate: QuoteRate) -> bool:
    """True while a quote-currency ``cost`` is priced and ``rate`` holds no dollar rate for it."""
    return cost is not None and rate.usd is None


def target_delta_usd(position_usd: float, target_balance: float) -> float:
    """The Target Delta: ``position_usd`` less ``target_balance``, positive above
    target."""
    return position_usd - target_balance


def target_delta_pct(delta_usd: float, target_balance: float) -> float:
    """``delta_usd`` as a percentage of ``target_balance``, the ``delta_pct``
    the tick logs."""
    return abs(delta_usd) / (target_balance + 1e-9) * 100


def scrumming_interval_usd(
    target_balance: float, scrumming_interval_pct: float
) -> float:
    """The scrumming interval in USD: ``scrumming_interval_pct`` of
    ``target_balance``."""
    return target_balance * scrumming_interval_pct / 100.0


def delta_below_interval(delta_usd: float, interval_usd: float) -> bool:
    """True when ``delta_usd`` sits inside ``interval_usd``, so the tick holds."""
    return abs(delta_usd) < interval_usd


def single_unit_tolerance_usd(rule: Any, price: Any, quote_to_usd: Any = 1.0) -> float:
    """Whole Unit Scrumming's Single Unit Tolerance: one unit at ``price`` and ``quote_to_usd`` under ``WHOLE_UNITS``, else 0.0."""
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


def trade_trigger_usd(interval_usd: float, tolerance_usd: float) -> float:
    """The Target Delta a Scrum or a Fold waits for: ``interval_usd``, raised to ``tolerance_usd`` where that is larger."""
    return max(float(interval_usd), float(tolerance_usd))


def tolerance_units(delta_usd: float, tolerance_usd: float) -> Optional[float]:
    """``scrum_units`` of ``delta_usd`` at ``tolerance_usd`` a unit, None while ``tolerance_usd`` is not a positive finite figure."""
    if not (math.isfinite(tolerance_usd) and tolerance_usd > 0.0):
        return None
    if not math.isfinite(delta_usd):
        return 0.0
    return scrum_units(delta_usd, tolerance_usd, WHOLE_UNITS)


#: How a tick line names the trigger a Target Delta waits under.
INTERVAL_TRIGGER_FORMAT = "the {interval}% interval"
TOLERANCE_TRIGGER_FORMAT = "the ${tolerance:,.2f} Single Unit Tolerance"

#: The quiet-tick exit of a Target Delta under its trigger.
BELOW_INTERVAL_EXIT_FORMAT = "below-interval({delta_pct:.1f}% of target < {interval}%)"
BELOW_TOLERANCE_EXIT_FORMAT = (
    "below-interval(${delta:,.2f} < Single Unit Tolerance ${tolerance:,.2f})"
)


def trigger_words(interval_pct: Any, interval_usd: float, tolerance_usd: float) -> str:
    """``TOLERANCE_TRIGGER_FORMAT`` while ``tolerance_usd`` exceeds ``interval_usd``, else ``INTERVAL_TRIGGER_FORMAT`` at ``interval_pct``."""
    if tolerance_usd > interval_usd:
        return TOLERANCE_TRIGGER_FORMAT.format(tolerance=tolerance_usd)
    return INTERVAL_TRIGGER_FORMAT.format(interval=interval_pct)


def below_trigger_exit(
    delta_usd: float,
    delta_pct: float,
    interval_pct: Any,
    interval_usd: float,
    tolerance_usd: float,
) -> str:
    """``BELOW_TOLERANCE_EXIT_FORMAT`` while ``tolerance_usd`` exceeds ``interval_usd``, else ``BELOW_INTERVAL_EXIT_FORMAT``."""
    if tolerance_usd > interval_usd:
        return BELOW_TOLERANCE_EXIT_FORMAT.format(
            delta=abs(delta_usd), tolerance=tolerance_usd
        )
    return BELOW_INTERVAL_EXIT_FORMAT.format(delta_pct=delta_pct, interval=interval_pct)


def unit_rule(asset_class: str, venue: str) -> Optional[str]:
    """The unit rule ``CITED_UNIT_RULES`` cites for ``asset_class`` on
    ``venue``, or None when the table cites none for the pair."""
    return CITED_UNIT_RULES.get((str(asset_class), str(venue)))


def recorded_unit_rule(recorded: Any) -> Optional[str]:
    """The unit rule one market's own recorded ``amount_increment`` states.

    ``WHOLE_UNITS`` where the step is a whole unit or larger,
    ``FRACTIONAL_UNITS`` where it is smaller, and None where the venue
    published no step or the record was never read.
    """
    if recorded is None or not getattr(recorded, "read", False):
        return None
    step = getattr(recorded, "amount_increment", None)
    if not rule_published(step):
        return None
    held = float(step or 0.0)
    if held <= 0.0:
        return None
    return WHOLE_UNITS if held >= 1.0 else FRACTIONAL_UNITS


# ``CLASS_COMMODITIES`` holds a tokenised metal and a dated contract, which
# size differently, so ``recorded_unit_rule`` answers before the sector row.
# OVERTAKEN, the docstring below reading "A recorded step is never raised to
# ``WHOLE_UNITS`` by the sector row": ``session_unit_rule`` raises it, because
# the market's own session takes a whole unit alone outside its normal hours.
# A caller naming no ``moment_s`` reads no session, and one naming no ``side``
# reads no permission set; neither raises a recorded step.
def market_unit_rule(
    recorded: Any,
    asset_class: str = "",
    venue: str = "",
    moment_s: Any = None,
    side: Any = "",
) -> Optional[str]:
    """The unit rule governing one market: ``permitted_order_shape`` for a
    market publishing a permission set, then ``session_unit_rule`` at
    ``moment_s``, then ``recorded_unit_rule``, else the ``CITED_UNIT_RULES`` row.

    A recorded step is never raised to ``WHOLE_UNITS`` by the sector row, so
    this answers the rule ``sized_order`` sizes the same amount under.
    """
    if str(side) in ORDER_SIDES and permits_size_shapes(recorded):
        return shape_unit_rule(permitted_order_shape(recorded, side, moment_s))
    demanded = session_unit_rule(getattr(recorded, "session", None), moment_s)
    if demanded is not None:
        return demanded
    declared = recorded_unit_rule(recorded)
    if declared is not None:
        return declared
    return unit_rule(asset_class, venue)


#: The two sessions a venue publishes: one that takes an order at any hour, and
#: the NYSE and NASDAQ session ``market_hours`` declares.
SESSION_CONTINUOUS = "continuous"
SESSION_US_EQUITY = "us_equity"

#: The two names above, closed. A session outside this pair is no session, so a
#: corrupt recorded value reads as a venue that published nothing.
SESSIONS_DECLARED = (SESSION_CONTINUOUS, SESSION_US_EQUITY)

#: The session each ``(asset class, venue)`` publishes, keyed as
#: ``CITED_UNIT_RULES`` is keyed. A pair absent here publishes no session.
#
# Alpaca holds a row in each of the four sectors it reaches. Its own Crypto
# Spot Trading page states "Crypto trading is offered for 24 hours everyday and
# your orders will be executed throughout the day", so crypto is continuous and
# commodities takes the same reading because its one market, PAXG/USD, is on
# that route. Indices is a US equity session: an index reaches an order as an
# option, and its own Index Options page lists "extended hours" under "Not
# supported".
#
# Schwab publishes four sets of hours and only one of them matches a word
# ``SESSIONS_DECLARED`` holds, so it holds one row and five sectors hold none.
# The equity is ``SESSION_US_EQUITY``: its own Extended Hours Trading page names
# a regular session, an "After-hours session: 4:05 p.m. to 8:00 p.m.", a 13-hour
# window and a 24-hour one. The five absent rows are named and not guessed. Its
# futures-markets table gives most contracts "6 p.m. ET Sunday to 5 p.m.
# Friday", its eight crypto contracts "5:02 p.m. ET on Friday to 5 p.m. Friday"
# with "a two-hour halt between 3 a.m. and 5 a.m. ET every Saturday", and its
# forex desk "23 hours per day, 5 days per week". None of those three is
# continuous and none is a US equity session, so citing either word would claim
# hours the venue does not publish. An absent row claims nothing and leaves the
# recorded step governing, which is the right answer for a whole-unit contract.
#
# Interactive Brokers holds one row for the same reason schwab does, and the
# venue answers both halves itself on its own Trading Outside Regular Trading
# Hours page: "Futures are available outside RTH. US stocks are not." So stocks
# is ``SESSION_US_EQUITY`` and the five other sectors hold no row. Its own staff
# answer on that page is what ``session_order_types`` then narrows: "It is not
# possible to submit market orders outside of RTH, including a stop loss", and
# "Only Day Limit orders are allowed in the US overnight trading session."
# ``ibkr_connector.asset_session`` writes the same word per market off the
# record's own ``isUS`` field, so a market listed outside the US publishes no
# session and this row cannot claim US hours for it.
CITED_VENUE_SESSIONS: dict[tuple[str, str], str] = {
    (CLASS_CRYPTO, "coinbase"): SESSION_CONTINUOUS,
    (CLASS_STOCKS, "alpaca"): SESSION_US_EQUITY,
    (CLASS_CRYPTO, "alpaca"): SESSION_CONTINUOUS,
    (CLASS_COMMODITIES, "alpaca"): SESSION_CONTINUOUS,
    (CLASS_INDICES, "alpaca"): SESSION_US_EQUITY,
    (CLASS_STOCKS, "schwab"): SESSION_US_EQUITY,
    (CLASS_STOCKS, "ibkr"): SESSION_US_EQUITY,
    # tastytrade holds two rows, and both are the venue's own published hours.
    # Its own /market-time/equities/sessions/current route answers without a
    # credential and gives the equity collection a start-at at 12:15 UTC, an
    # open-at at 13:30, a close-at at 20:00 and a close-at-ext at 00:00, which is
    # 08:15, 09:30, 16:00 and 20:00 Eastern -- a US equity session with a
    # pre-market and an after-hours window. Its crypto page states the other:
    # "Since cryptocurrencies trade 24/7/365 and do not take a break like stock,
    # options, and futures".
    # The extended window is reached by a time in force and not by an order
    # type. The order route's own tif enum holds "Ext", "Ext Overnight",
    # "GTC Ext" and "GTC Ext Overnight" beside "Day" and "GTC", and
    # ``broker_exchange.BROKER_ORDER_TYPES`` sends "Day" on a market order and
    # "GTC" on a limit order, neither of which is an Ext word. So an order this
    # platform composes works inside the regular session alone, which is what
    # this row holds it to. Nothing on the venue's own pages restricts an order
    # type outside hours; its /learn/ extended-hours page says "Most brokerage
    # firms accept only limit orders during extended hours", a statement about
    # firms and not about tastytrade, so that restriction is not established and
    # is not claimed here.
    # The four futures sectors hold no row. Its own futures sessions open at
    # 22:00 UTC and close at 21:00, which is neither word
    # ``SESSIONS_DECLARED`` holds, and citing either would claim hours the venue
    # does not publish.
    (CLASS_STOCKS, "tastytrade"): SESSION_US_EQUITY,
    (CLASS_CRYPTO, "tastytrade"): SESSION_CONTINUOUS,
    # webull holds two rows and both are the venue's own published hours.
    # An equity order carries a required ``support_trading_session`` whose own
    # enum holds three words -- "NIGHT: Only supports night trading. ALL:
    # Include extended trading hours. CORE: Only support regular trading hours"
    # -- and ``CORE`` is "Regular market hours only (9:30 AM - 4:00 PM ET)",
    # which is what ``SESSION_US_EQUITY`` names.
    # The night session is the one that changes the size rather than the type.
    # Quoted whole from the venue's own Overnight Trading page: "You can now
    # trade Select Stocks (whole shares only) and ETFs anytime with Overnight
    # Trading." Its own instrument profile carries
    # ``overnight_trading_supported`` per symbol, so the session reaches only
    # the stocks it marks, and ``session_unit_rule`` already answers whole
    # shares outside regular hours for every US equity session.
    # crypto is continuous: "Crypto trading is available 24 hours a day, 7 days
    # a week." One stop interrupts crypto and it is a maintenance window and not
    # a session: "A daily maintenance window occurs from 4:55 PM to 5:10 PM ET".
    # The four futures sectors hold no row. The venue's own futures page reads
    # "Futures markets are open virtually 24 hours a day, 6 days a week" and
    # "each product has its own specific trading hours", which is neither word.
    (CLASS_STOCKS, "webull"): SESSION_US_EQUITY,
    (CLASS_CRYPTO, "webull"): SESSION_CONTINUOUS,
    # etrade holds four rows and every one is the venue's own published hours.
    # Four sectors reach an order as a listed security and carry the US equity
    # session, whose extended windows its own Disclosure Library names: "the
    # Pre-Market Session (Monday through Friday 4:00 a.m. to 9:30 a.m. ET), the
    # After-Market Session (Monday through Friday 4:00 p.m. to 8:00 p.m. ET),
    # and the Extended Hours Overnight Session (Sunday through Thursday 8:00
    # p.m. to 4:00 a.m.)".
    # This venue is Schwab's shape and not Webull's: the restriction outside
    # regular hours is on the order TYPE and not on the size. Quoted whole from
    # its own Extended Trading Hours Agreement: "Limit Orders Only. For Extended
    # Hours Trading, we accept only limit orders (i.e., each order you enter
    # must identify the price, or better, at which you seek to trade a
    # particular security). Market orders will not be accepted." Its own Order
    # API error 1052 states the same, and ``session_order_types`` already
    # answers a limit order outside regular hours for every US equity session.
    # No size rule is established: "odd lot", "round lot" and "100 shares" each
    # name 0 of the 15,818 characters of that agreement, where "limit order"
    # names 4, so ``session_unit_rule`` takes no etrade row and the venue's own
    # legacy error 1054 is reported as not established rather than as a refusal.
    # Twenty-two fund shares do trade a continuous session and
    # ``etrade_connector.OVERNIGHT_SYMBOLS`` holds them, which the recording
    # carries per market ahead of this row.
    # forex and futures_perps hold no row: both sectors' products are contracts
    # on its own futures table, and that page states hours that fit neither word
    # -- "all other futures markets are available through the E*TRADE platform
    # nearly 24 hours a day, six days a week (Sunday 5 p.m. CT to Friday 4 p.m.
    # CT)" -- with hours set per contract.
    (CLASS_STOCKS, "etrade"): SESSION_US_EQUITY,
    (CLASS_CRYPTO, "etrade"): SESSION_US_EQUITY,
    (CLASS_COMMODITIES, "etrade"): SESSION_US_EQUITY,
    (CLASS_INDICES, "etrade"): SESSION_US_EQUITY,
    # Fidelity publishes three different sets of hours and only one of them
    # matches a word ``SESSIONS_DECLARED`` holds, so it holds two rows and two
    # sectors hold none. stocks and indices are ``SESSION_US_EQUITY`` and both
    # halves of this row's effect are the venue's own words: the size, "Both
    # dollar-based and fractional share orders are only eligible for execution
    # during normal market hours", and the type, "Fidelity will accept limit
    # orders in the extended-hours trading sessions; all other order types are
    # ineligible for trading during extended-hours. Good 'til canceled (GTC)
    # orders are not available for extended-hours trading sessions." Fidelity is
    # the first venue here whose session moves both. Its regular window is the
    # one ``market_hours`` draws, 9:30 to 16:00 Eastern, and its own extended
    # windows are narrower than the shared ones -- "Orders for the premarket
    # session can be placed from 7:00 a.m. to 9:28 a.m. ET. Orders in the
    # after-hours session can be placed from 4:00 p.m. to 8:00 p.m. ET" --
    # which ``fidelity_connector.equity_session`` reads off its own boundaries.
    # crypto and commodities take no row, and neither absence is a guess. Crypto
    # publishes "Trading in Fidelity Crypto accounts is available 23 hours a
    # day, from 1 a.m. ET until midnight", which is not continuous and not a US
    # equity session. The metal desk publishes "Order hours 8:00 a.m.-3:00 p.m.
    # ET (limited due to volatility in the precious metals market)", which is
    # neither either. Citing one of the two words for either would claim hours
    # the venue does not publish, and an absent row claims nothing and leaves
    # the recorded step governing.
    (CLASS_STOCKS, "fidelity"): SESSION_US_EQUITY,
    (CLASS_INDICES, "fidelity"): SESSION_US_EQUITY,
}

#: The reason a held order carries, never one of ``sized_order``'s refusals.
HELD_OUTSIDE_SESSION = "outside the venue's session"

#: The two order-type declarations a venue publishes: one taking a market order
#: beside a limit order, and one taking a limit order alone.
ORDER_TYPES_WITH_MARKET = "market and limit"
ORDER_TYPES_LIMIT_ONLY = "limit only"

#: The two names above, closed. A declaration outside this pair is no
#: declaration, so a corrupt recorded value reads as a venue that said nothing.
ORDER_TYPES_DECLARED = (ORDER_TYPES_WITH_MARKET, ORDER_TYPES_LIMIT_ONLY)

#: The order types each ``(asset class, venue)`` declares, keyed as
#: ``CITED_UNIT_RULES`` is keyed. A pair absent here declares nothing, which
#: ``venue_variant`` never reads as declining a type.
#
# Gemini holds a row in every sector it serves. Its own Create New Order page
# states "The API doesn't directly support market orders because they provide
# you with no price protection" and names the substitute, "use the
# 'immediate-or-cancel' order execution option, coupled with an aggressive limit
# price", which is what ``OrderType.IOC_LIMIT`` sends. One endpoint,
# ``POST /v1/order/new``, serves every sector and composes ``exchange limit`` on
# a spot pair and on a perpetual alike, so the declaration is the venue's and
# not the sector's.
#
# KuCoin holds a row in each of the five sectors it records a market in.
# ``declared_order_types`` reads "market and limit" off its own capability map,
# where ``createMarketOrder`` is True, and its two order endpoints compose the
# same ``"type":"market"`` field: ``POST /api/v1/orders`` on ``api.kucoin.com``
# for a spot pair and the same path on ``api-futures.kucoin.com`` for a
# contract. Indices holds no row, because the venue records no market under it.
#
# Bitstamp holds a row in each of the five sectors it records a market in.
# ``declared_order_types`` reads "market and limit" off its own capability map,
# where ``createMarketOrder`` is True, and its own order page names the market
# route's subtypes as "MARKET" "STOP_LOSS" "TAKE_PROFIT" "TRAILING_STOP_LOSS"
# "TRAILING_TAKE_PROFIT" beside a limit route. One pair of endpoints,
# ``POST /buy/market/{pair}`` and ``POST /buy/{pair}``, serves a spot pair and a
# perpetual alike, so the declaration is the venue's and not the sector's.
# stocks holds no row, because the venue records no market under it.
#
# cryptocom holds a row in all six sectors, because it records a market in every
# one. ``declared_order_types`` reads "market and limit" off its own capability
# map, where ``createMarketOrder`` is True, and its own Create Order page names
# the pair in one line: "Order type: LIMIT or MARKET". One endpoint,
# ``POST /private/create-order``, serves a spot pair, a perpetual and a dated
# future alike, so the declaration is the venue's and not the sector's.
#
# mexc holds a row in all six sectors, because it records a market in every one.
# ``declared_order_types`` reads "market and limit" off its own capability map,
# where ``createMarketOrder`` is True, and both of its order routes compose the
# pair: its spot ``POST /api/v3/order`` publishes ``orderTypes`` per market,
# reading ["LIMIT","MARKET","LIMIT_MAKER"] on 1855 of its 1890 spot rows and
# ["LIMIT","LIMIT_MAKER"] on the other 35, and its contract
# ``POST /api/v1/private/order/create`` takes a numbered ``type`` whose composed
# body reads 6 for a market order and 1 for a limit order.
#
# Alpaca holds a row in each of the four sectors it reaches, and it is the first
# broker to hold one at all. ``declared_order_types`` reads a ccxt capability
# map and a broker publishes none, so the table is this venue's only source. Its
# own order spec names market first for every security type it serves:
# "Equity trading: market, limit, stop, stop_limit, trailing_stop" and "Crypto
# trading: market, limit, stop_limit". One endpoint, ``POST /v2/orders``, serves
# an equity, a crypto pair and an index option alike, and its own Index Options
# page confirms it: "Index options use the same contracts, orders, positions,
# and activities surfaces you already use for equity options". The indices row
# governs no recorded market yet, because the index-option contract list is
# ``/v2/options/contracts`` and ``AlpacaConnector.list_assets`` reads
# ``/v2/assets``; the row is the venue's own published answer for the sector and
# fires the moment that second list reaches the connector. forex and
# futures_perps hold no row for a different reason, which is that the venue
# publishes no order route for either: no currency word sits in its own ten-word
# ``AssetClass`` enum, and ``crypto_perp`` sits there with no endpoint and no
# page behind it.
#
# Schwab holds a row in two of the six sectors it serves, and the other four are
# the first rows this issue has had to leave absent for a venue that does list
# the market. Its order spec is published on no credential-free route:
# ``developer.schwab.com`` serves one JavaScript shell of 55,033 bytes for every
# path, a real product page and an invented slug byte-identical, and the content
# behind it answers 401 at the same 83 bytes for a real route and an invented one
# alike. What the venue does publish in words is per session and per sector. Its
# own Extended Hours Trading page names the regular session's types — "Many order
# types and conditions are accepted, including: market, limit, stop-limit,
# all-or-none, etc." — which is the stocks row, and ``session_order_types``
# narrows the same session's extended windows to the sentence beside it, "Only
# limit orders are accepted". Its own Cryptocurrency Account Agreement publishes
# both types for the crypto sector in section 5.7: "If you place a market
# order, you agree to pay or receive the prevailing market price at execution"
# and "If you submit a limit order, you agree to pre-fund the amount of such
# limit order". commodities, forex, indices and futures_perps hold no row
# because no schwab page read names an order type for a futures or a forex
# market: of the 1637 pages its own sitemap lists, 88 name futures and 59 name
# forex, and the phrase "market order" appears on 0 of the futures and forex
# pages read, which is an absence reported as not established rather than as a
# refusal. One order route serves the whole venue,
# ``POST /trader/v1/accounts/{accountNumber}/orders``, censused as the only one
# of 18 trader paths that takes an order; ``/trader/v1/futures/orders`` and
# ``/trader/v1/forex/orders`` each answer 404 where a real trader route answers
# 401.
#
# Interactive Brokers holds a row in all six sectors, and it is the first venue
# whose own pages name the order types per security type rather than per sector.
# Its own Market Order page lists the products a market order reaches -- "BOND,
# CFD, EFP, CASH, FUND, FUT, FOP, OPT, STK, WAR" -- and its own Limit Order page
# lists "BOND, CASH, CFD, CMDTY, FUT, FOP, OPT, STK, WAR", so ``CASH``, ``FUT``,
# ``FOP``, ``STK`` and ``FUND`` take both and ``CMDTY`` takes a limit order and
# no market order. crypto has a page of its own, and that page bans the unit
# count this platform sends on a market buy: "MKT Orders using 'cashQty' value."
# for a BUY against "LMT Order Using 'quantity' or 'totalQuantity' values", with
# "Please be aware that no other order types are available for Crypto orders."
# A unit-count buy into a crypto market can therefore only be a limit order, so
# crypto reads ``ORDER_TYPES_LIMIT_ONLY`` and ``market_replaces_market_order``
# raises every crypto market order onto the record's own tick.
# commodities reads ``ORDER_TYPES_WITH_MARKET`` because its futures half takes a
# market order, and ``ibkr_connector.asset_order_types`` writes
# ``ORDER_TYPES_LIMIT_ONLY`` on the ``CMDTY`` spot-gold record itself, which
# ``order_types_for`` reads ahead of this row. One order route serves the whole
# venue, ``POST /iserver/account/{accountId}/orders``, whose own
# ``singleOrderSubmissionRequest`` schema marks five fields required: ``conid``,
# ``orderType``, ``quantity``, ``side`` and ``tif``.
CITED_VENUE_ORDER_TYPES: dict[tuple[str, str], str] = {
    (CLASS_CRYPTO, "coinbase"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "gemini"): ORDER_TYPES_LIMIT_ONLY,
    (CLASS_COMMODITIES, "gemini"): ORDER_TYPES_LIMIT_ONLY,
    (CLASS_FOREX, "gemini"): ORDER_TYPES_LIMIT_ONLY,
    (CLASS_FUTURES_PERPS, "gemini"): ORDER_TYPES_LIMIT_ONLY,
    (CLASS_CRYPTO, "kucoin"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "kucoin"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "kucoin"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "kucoin"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "kucoin"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "bitstamp"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "bitstamp"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "bitstamp"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "bitstamp"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "bitstamp"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "cryptocom"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "mexc"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "mexc"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "mexc"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "mexc"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "mexc"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "mexc"): ORDER_TYPES_WITH_MARKET,
    # Robinhood publishes market, limit, stop_loss and stop_limit.
    (CLASS_CRYPTO, "robinhood"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "alpaca"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "alpaca"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "alpaca"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "alpaca"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "schwab"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "schwab"): ORDER_TYPES_WITH_MARKET,
    (CLASS_CRYPTO, "ibkr"): ORDER_TYPES_LIMIT_ONLY,
    (CLASS_STOCKS, "ibkr"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "ibkr"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "ibkr"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "ibkr"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "ibkr"): ORDER_TYPES_WITH_MARKET,
    # tastytrade holds a row in all six sectors and every one takes a market
    # order. Its order route's own ``order-type`` enum holds six words --
    # "Limit", "Market", "Marketable Limit", "Notional Market", "Stop" and
    # "Stop Limit" -- at nine sites in its own document, and it is one enum for
    # every instrument type, with no per-type or per-sector list narrowing it.
    # That is the difference from ibkr, whose Market Order and Limit Order pages
    # publish two different product lists, and from gemini, whose own page
    # declines a market order outright.
    # The restriction this venue does publish is per instrument type and not per
    # order type: its ``legs[].instrument-type`` enum holds eight words where its
    # condition enum holds fourteen, so an "Index" or a "Currency Pair" market
    # takes no order of any type. ``tastytrade_connector.asset_order_types``
    # answers None for such a market and ``order_body`` raises on it, so this
    # row cannot claim a market order for a market that takes none.
    (CLASS_CRYPTO, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "tastytrade"): ORDER_TYPES_WITH_MARKET,
    # webull holds a row in all six sectors and every one takes a market order.
    # Its own Trading API FAQ answers it per asset class in one table: "Stocks |
    # MARKET, LIMIT, STOP_LOSS, STOP_LOSS_LIMIT, TRAILING_STOP_LOSS", "Futures |
    # MARKET, LIMIT, STOP_LOSS, STOP_LOSS_LIMIT, TRAILING_STOP_LOSS", "Crypto |
    # MARKET, LIMIT, STOP_LOSS_LIMIT". Crypto takes the shortest list of the
    # three and a market order is still on it, which is why no sector reads
    # ``ORDER_TYPES_LIMIT_ONLY``.
    # The crypto market order carries one condition and it is a time in force
    # and not a type: "When the order type is MARKET: time_in_force only
    # supports IOC", which ``webull_connector.published_time_in_force`` writes.
    # Three further types -- MARKET_ON_OPEN, MARKET_ON_CLOSE and LIMIT_ON_OPEN
    # -- are named and not cited: "The following order types are supported only
    # for institutional stock orders."
    # ``session_order_types`` still narrows a US equity order outside regular
    # hours, which is the one restriction the venue's own extended-hours example
    # shows, and it reads the recorded session rather than this row.
    (CLASS_CRYPTO, "webull"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "webull"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "webull"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FOREX, "webull"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "webull"): ORDER_TYPES_WITH_MARKET,
    (CLASS_FUTURES_PERPS, "webull"): ORDER_TYPES_WITH_MARKET,
    # etrade holds a row in four of the six sectors it serves, and its order
    # spec is published credential-free. One order is two calls: "The Place
    # Order API is used to submit an order after it has been successfully
    # previewed", and the place body's own ``previewIds`` reads "This parameter
    # is required and must specify the numeric preview ID from the preview and
    # the other parameters of this request must match the parameters of the
    # preview." ``POST /v1/accounts/{accountIdKey}/orders/preview.json`` then
    # ``POST /v1/accounts/{accountIdKey}/orders/place.json``, and
    # ``etrade_connector.place_order`` sends one body to both.
    # The request's own ``priceType`` enum holds 19 words and opens with MARKET
    # and LIMIT, so every sector reaching that route takes a market order in the
    # regular session; ``session_order_types`` raises it to a limit outside
    # regular hours, which the venue states itself: "Market orders will not be
    # accepted."
    # The four rows are the four sectors the route reaches. Its request
    # ``Product.securityType`` enum is closed at EQ, OPTN, INDX, MF and MMF, and
    # EQ is the one word naming a sector this platform draws: stocks is the
    # listed equity and commodities, indices and crypto each reach an order as a
    # fund share, which the venue's own ETF page sells as such -- "Basket of
    # equities, fixed income, or commodities", "We offer every ETF sold" -- and
    # its own crypto page as "exposure to popular cryptocurrencies via
    # securities and futures".
    # forex and futures_perps hold no row, and the absence is proven rather than
    # assumed. Over the 186,658 characters of the published Order API reference
    # "FUTURES" and "FOREX" each name 0 where "EQ" names 36 and "securityType"
    # names 60; the 275-page API PDF on content.etrade.com answers "forex" 0 and
    # "currency pair" 0 against "securityType" 18 and "OPTN" 54; and the doc
    # host has no futures and no crypto directory at all, both answering 400 at
    # 58 bytes, the identical answer an invented path gives, where a real
    # directory with a wrong leaf answers 404 at 0 bytes. Both sectors' products
    # are the 26 FX and interest-rate contracts on its own futures table, served
    # by a different legal entity -- "Commodity futures and options on futures
    # products and services offered by E*TRADE Futures LLC, Member NFA" -- and
    # the API is published under the securities entity.
    (CLASS_CRYPTO, "etrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "etrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "etrade"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "etrade"): ORDER_TYPES_WITH_MARKET,
    # Fidelity holds a row in all four sectors it lists a product in, and every
    # one takes a market order on the venue's own words. Its Order Types FAQ
    # publishes it for the securities -- "A market order instructs Fidelity to
    # buy or sell securities for your account at the next available price" --
    # beside limit, stop loss, stop limit, trailing stop loss, trailing stop
    # limit and the conditional, contingent, OCO and OTOCO shapes. Its crypto
    # ticket publishes the same pair, "The Fidelity Crypto account supports
    # market and limit orders", with "limit orders are good for the day and
    # expire at midnight (12 a.m. ET)". The metal desk takes the order by
    # telephone and names no type at all, so it reads the same as the fund share
    # it sits beside. The extended-hours limit rule narrows this per moment and
    # is not a venue-wide declaration, which ``session_order_types`` applies.
    (CLASS_CRYPTO, "fidelity"): ORDER_TYPES_WITH_MARKET,
    (CLASS_STOCKS, "fidelity"): ORDER_TYPES_WITH_MARKET,
    (CLASS_COMMODITIES, "fidelity"): ORDER_TYPES_WITH_MARKET,
    (CLASS_INDICES, "fidelity"): ORDER_TYPES_WITH_MARKET,
}


def venue_order_types(asset_class: str, venue: str) -> Optional[str]:
    """The order types ``CITED_VENUE_ORDER_TYPES`` cites for ``asset_class`` on
    ``venue``, or None when the table cites none for the pair."""
    return CITED_VENUE_ORDER_TYPES.get((str(asset_class), str(venue)))


#: The separator a unified symbol puts before its settle currency. A symbol
#: carrying it names a contract, whose market buy names a unit count.
SETTLE_LEG = ":"

#: The venues whose own order path turns a spot market buy into a cash amount,
#: read from each one's order builder. ``coinbase`` sends ``quote_size`` and
#: ``binance`` sends ``quoteOrderQty`` for a spot buy, and both send a unit
#: count on every other order.
# ``gateio`` is a third: its ``POST /spot/orders`` reads ``amount`` as the quote
# currency on a market buy and as the base currency on a market sell.
# ``bitget`` is a fourth: its own Place Order page states "Spot/Margin market
# buy orders: the unit is quote coin" and "Limit and market sell orders: the
# unit is base coin", and its ``size`` field carries both.
# ``okx`` is not a member. Its own Place Order page makes the unit a setting —
# "Order quantity unit setting for sz ... Default is quote_ccy for buy,
# base_ccy for sell" — and ccxt sends that setting on every spot order with its
# own default of ``base_ccy``, so the venue's cash default never reaches an
# order this platform places and ``sz`` stays a unit count. ``okxus`` is not a
# member for the same reason: it subclasses ``okx`` in ccxt and inherits that
# order builder, and a market buy on ``us.okx.com`` was read as ``sz`` 0.001
# with ``tgtCcy`` ``base_ccy`` where the same call on ``bitget`` read ``size``
# 50, the cash.
# ``bitfinex`` is not a member. Its own Submit Order page gives ``amount`` one
# description, "Amount of order (positive for buy, negative for sell)", and
# publishes no quote-currency size field; its capability map leaves
# ``createMarketBuyOrderWithCost`` unset while ``createMarketOrder`` reads True,
# and a market buy was read on the wire as ``amount`` 0.001 against a sell's
# ``amount`` -0.001, so the sign carries the side and the size stays a unit
# count.
# ``kucoin`` is not a member, and it is the first venue to publish a cash field
# beside a unit field on one spot endpoint. Its own Add Order page describes
# ``size`` as "Specify quantity for currency" and offers both on a market order
# as "(Select one out of two: size or funds)", with the funds field named as
# cash in its Hold section: "For market price buy/sell orders that require
# specific funds, we will hold the required funds in from your account." ccxt
# sends ``funds`` only when the caller passes a ``cost`` parameter, and
# ``CCXTConnector.place_order`` builds its ``extra_params`` from
# ``client_order_id`` and ``timeInForce`` alone, so no order this platform
# places can carry it. A market buy was read on the wire as ``size`` 0.001
# against a sell's ``size`` 0.001. The venue's own unified endpoint states the
# unit in a field of its own and ccxt sets it: "UTA | SPOT | `size` required.
# Unit controlled by `sizeUnit`. Market Order: `BASECCY` (default) or
# `QUOTECCY`", and the composed body carries ``BASECCY``.
# ``createMarketBuyOrderWithCost`` reads True on its capability map, which names
# the separate ``create_market_buy_order_with_cost`` method, and no caller in
# this tree reaches it.
# ``bitstamp`` is not a member, and it is the first venue to publish the cash
# amount on a route of its own rather than a field of its own. Its order pages
# give each route one unit: the Market Buy Order takes "Amount in base currency
# (Example: For BTC/USD pair, amount is quoted in BTC)" and the Instant Buy
# Order takes "Amount in counter currency (Example: For BTC/USD pair, amount is
# quoted in USD)". ``ccxt.bitstamp.create_order`` reaches the instant route only
# where ``type`` reads ``instant``, which sends ``privatePostBuyInstantPair``;
# ``market`` sends ``privatePostBuyMarketPair`` with ``amount`` from
# ``amount_to_precision``, and ``CCXTConnector.place_order`` composes no order
# of the instant type, so the size this platform sends stays a unit count.
# ``cryptocom`` is not a member, and it publishes the cash field beside the unit
# field on one endpoint as kucoin does. Its own Create Order page describes
# ``quantity`` as "Order quantity. For MARKET BUY can use notional instead." and
# ``notional`` as "Amount to spend; for MARKET BUY only (alternative to
# quantity)". ``ccxt.cryptocom.create_order_request`` writes ``quantity`` from
# ``amount_to_precision`` on every order and holds no branch that sets
# ``notional``; its capability map leaves ``createMarketBuyOrderWithCost`` and
# ``createMarketOrderWithCost`` both False. Composed with no credential and
# nothing sent, a market buy reads ``quantity`` 0.001 against a sell's
# ``quantity`` 0.001, so the size stays a unit count on both sides.
# ``mexc`` is a fifth, and it is the first venue whose unit is decided by the
# price this platform itself supplies rather than by the venue's own default.
# Its own New Order page gives one field per unit and names both as alternatives
# on a market order: "base on different type, some params are mandatory ...
# MARKET | quantity or quoteOrderQty".
# ``ccxt.mexc.create_spot_order_request`` writes ``quantity`` on a market order
# priced None and ``quoteOrderQty`` from ``amount`` times ``price`` on a market
# order carrying a price, and ``CCXTConnector.place_order`` fetches a ticker and
# supplies that price on a MARKET BUY alone. Composed with no credential
# reaching the venue, a market buy on ``BTC/EUR`` priced 50000 read
# ``quoteOrderQty`` 50 where the same buy priced None read ``quantity`` 0.001,
# and a market sell read ``quantity`` 0.001, so the buy carries the cash and the
# sell carries the count. Its contract route takes no cash field at all: the
# same composition on ``BTC/USDT:USDT`` read ``{"symbol":"BTC_USDT","vol":1.0,
# "type":6,"openType":2,"side":1}`` on both sides, and ``SETTLE_LEG`` already
# leaves every contract out of this set.
# ``schwab`` is not a member, and it is the first venue to publish a cash amount
# on a route this program cannot reach. Its Cryptocurrency Account Agreement
# gives a spot buy the cash unit and a spot sell the count, in section 5.3:
# "When a Trade Order is entered, the notional U.S. dollar value of the purchase
# or the quantity of Cryptocurrencies for the sale, plus applicable fees, will be
# deducted from your Account's available balance." That account has no order
# route at all — the phrase "application programming" appears 0 times in the
# agreement's 118,303 characters, and ``/crypto/v1/orders`` answers 404 — so no
# order this platform places can carry it. Its equity order offers both units,
# "Place trades in dollar or share amounts", and this program composes the share
# count, so ``market_buy_names_cash`` answering False is right for every schwab
# market.
# ``ibkr`` is not a member, and it is the first venue whose cash-amount rule is
# true of one sector and false of the rest, which is a grain this venue-keyed
# set cannot hold. Its own Cryptocurrency Trading page gives a crypto market buy
# the cash unit and a crypto market sell the count: "MKT Orders using 'cashQty'
# value." for a BUY against "MKT orders using 'quantity' or 'totalQuantity'
# values." for a SELL. Its own order-type Notes & Limitations page refuses the
# same unit everywhere else: "Interacive Brokers APIs do not support fractional
# or cash quantity trading with exception to Cryptocurrencies and Forex
# trading." A row here would therefore claim a cash market buy of its 10,000
# equities, which that sentence refutes. The crypto rule is carried at the
# market grain instead, by the ``ORDER_TYPES_LIMIT_ONLY`` row above and by
# ``ibkr_connector.asset_order_types``, so a crypto buy is raised to a limit
# order naming a unit count and never sent as a market order the venue refuses.
# ``tastytrade`` is not a member, and this one publishes a cash amount as an
# order type of its own rather than as a rule. Its order route's own
# ``order-type`` enum holds "Notional Market" beside "Market", with ``value``
# and ``value-effect`` carrying the amount, and its ``legs[].quantity`` is
# "Required for all orders but notional market". So the cash amount is the
# alternative and the unit count is the default on every one of the six types,
# and a row here would make this program send a cash amount where it sizes a
# count.
# ``webull`` is not a member, and this one caps the cash amount below one share.
# Its own order schema names the two entry shapes -- "QTY: Order specified by
# quantity of shares or units" and "AMOUNT: Order specified by total cash amount.
# Supported for U.S. stock trading and Event Contract trading" -- and its own
# ``total_cash_amount`` field closes the second one: "Amount must be less than
# the price of 1 share." Its own Stock Trading page says the same of the
# entrust type, "AMOUNT (by cash amount, for buying less than 1 share)". So the
# cash amount buys a fraction and never a position, a row here would claim a
# cash market buy this engine's sizes cannot use, and
# ``webull_connector.order_body`` writes ``ENTRUST_QTY`` on every order.
# ``etrade`` is not a member, and the cash amount here belongs to a product this
# platform draws no sector for. Its order request's own ``quantityType`` enum
# holds QUANTITY, DOLLAR and ALL_I_OWN, and the DOLLAR shape is the mutual-fund
# order: the reply's own ``MFQuantity`` object is ``cash``, "The value of the
# cash quantity in the mutual fund", beside ``margin`` and ``cusip``. An equity
# order carries QUANTITY, which is what ``etrade_connector.order_body`` writes
# on every order, and the venue states it has no dollar-based equity ticket --
# "you may place a buy or buy to cover order for any decimal quantity up to 3
# decimals" names a quantity and not an amount. So a row here would claim a cash
# market buy on a sector whose orders are unit counts, and the mutual fund that
# does take a cash amount selects ``VARIANT_CASH_AMOUNT``, which
# ``VARIANTS_BUILT`` does not hold.
# ``fidelity`` is not a member, and the cash amount here is a second entry shape
# the operator chooses rather than what a market buy becomes. Its own fractional
# page names both: "Fractional share quantities can be entered out to 3 decimal
# places (.001)" and "Dollar-based trades can be entered out to 2 decimal places
# (e.g. $250.00)", and its crypto ticket names both as well, a coin amount or a
# dollar amount with a 95% cap on each. A market buy on either route still takes
# the quantity the operator names, so a row here would claim a cash market buy
# this engine's sizes cannot use, and ``fidelity_connector.asset_rules`` publishes
# ``amount_increment`` on the share and leaves the dollar shape unnamed.
# ``bybit`` is a sixth. Its own Place Order page gives a spot ``qty`` "Market Buy
# order by value by default, you can set ``marketUnit`` field to choose order by
# value or qty for market orders", and ``ccxt.bybit.create_order_request`` writes
# ``qty`` from ``amount`` times ``price`` on a spot market buy carrying a price,
# which ``CCXTConnector.prepare_order`` supplies on every MARKET BUY.
# ``huobi`` is a seventh, the registry name of the venue ccxt calls ``htx``. Its
# own Place a New Order page describes ``amount`` as "order size (for buy market
# order, it's order value)", and ``ccxt.htx.create_spot_order_request`` writes
# ``amount`` from ``amount`` times ``price`` on a market buy carrying a price.
# ``poloniex`` is an eighth. Its own Create Order page gives ``amount`` "Quote
# units for the order. Amount is required for MARKET BUY order" beside
# ``quantity``, "Base units for the order. Quantity is required for MARKET SELL or
# any LIMIT orders", and ``ccxt.poloniex.create_order_request`` writes the quote
# amount from ``amount`` times ``price`` on a market buy.
CITED_CASH_MARKET_BUY: frozenset[str] = frozenset(
    {"binance", "bitget", "bybit", "coinbase", "gateio", "huobi", "mexc", "poloniex"}
)

#: Why a ``WHOLE_UNITS`` market buy goes as an immediate-or-cancel limit order.
MARKET_BUY_NAMES_CASH = "a market buy names a cash amount, not a unit count"

#: Why a market order goes as an immediate-or-cancel limit order where
#: ``market_replaces_market_order`` reads True.
NO_MARKET_ORDER = "the venue takes no market order on this market"


def market_buy_names_cash(symbol: Any, venue: Any) -> bool:
    """True while a market buy into ``symbol`` reaches ``venue`` as a cash
    amount.

    False for a ``venue`` outside ``CITED_CASH_MARKET_BUY`` and for a
    ``symbol`` carrying ``SETTLE_LEG``.
    """
    if str(venue) not in CITED_CASH_MARKET_BUY:
        return False
    if type(symbol) is not str or not symbol:
        return False
    return SETTLE_LEG not in symbol


def whole_unit_buy_needs_limit(symbol: Any, venue: Any, rule: Any) -> bool:
    """True while ``rule`` reads ``WHOLE_UNITS`` and ``market_buy_names_cash``
    reads True for ``symbol`` on ``venue``.

    False for every other ``rule``, so a market held in fractions keeps the
    market order it came in as.
    """
    if str(rule) != WHOLE_UNITS:
        return False
    return market_buy_names_cash(symbol, venue)


def price_toward_side(price: float, tick: Any, side: str) -> float:
    """``price`` moved onto ``tick``, up to the next step for ``SIDE_BUY`` and down
    for ``SIDE_SELL``; ``price`` itself where ``tick`` is not a finite positive number.
    """
    try:
        step = Decimal(repr(float(tick)))
        held = Decimal(repr(float(price)))
    except (TypeError, ValueError, InvalidOperation):
        return price
    if not step.is_finite() or step <= 0 or not held.is_finite():
        return price
    rounding = ROUND_CEILING if side == SIDE_BUY else ROUND_FLOOR
    return float((held / step).to_integral_value(rounding=rounding) * step)


def taker_limit_price(levels: Any, units: Any, tick: Any, side: str) -> Optional[float]:
    """The limit price that takes ``units`` from ``levels`` at once, through
    ``price_toward_side``: the offers for ``SIDE_BUY`` from the lowest up, the bids
    for ``SIDE_SELL`` from the highest down, to the first level by which they hold
    ``units``, else the last level.

    A level is a ``(price, size)`` pair; one whose price is not a finite positive
    number is skipped, and a size that is not one adds nothing. None where no level
    is left or ``units`` is not a finite positive number.
    """
    try:
        wanted = float(units)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(wanted) or wanted <= 0.0:
        return None
    priced: list[tuple[float, float]] = []
    for level in levels or ():
        try:
            price, size = float(level[0]), float(level[1])
        except (TypeError, ValueError, IndexError):
            continue
        if math.isfinite(price) and price > 0.0:
            priced.append((price, size if math.isfinite(size) and size > 0.0 else 0.0))
    if not priced:
        return None
    priced.sort(key=lambda level: level[0], reverse=side != SIDE_BUY)
    held = 0.0
    reached = priced[-1][0]
    for price, size in priced:
        held += size
        if held >= wanted:
            reached = price
            break
    return price_toward_side(reached, tick, side)


# OVERTAKEN, the CITED_VENUE_ORDER_TYPES comment above reading "The order types
# each ``(asset class, venue)`` declares": the venue's own record declares them
# through ``declared_order_types``, and the table answers where it declared none.
def order_types_for(recorded: Any, asset_class: str, venue: str) -> Optional[str]:
    """The order types governing one market: ``recorded.order_types`` where the
    venue declared one ``ORDER_TYPES_DECLARED`` holds, else the
    ``CITED_VENUE_ORDER_TYPES`` row for the pair.

    ``ORDER_TYPES_LIMIT_ONLY`` wins wherever either reads it, so neither source
    can widen what the other refuses.
    """
    declared = getattr(recorded, "order_types", None)
    if type(declared) is not str or declared not in ORDER_TYPES_DECLARED:
        declared = None
    cited = venue_order_types(asset_class, venue)
    if declared == ORDER_TYPES_LIMIT_ONLY or cited == ORDER_TYPES_LIMIT_ONLY:
        return ORDER_TYPES_LIMIT_ONLY
    return declared or cited


def venue_session(asset_class: str, venue: str) -> Optional[str]:
    """The session ``CITED_VENUE_SESSIONS`` cites for ``asset_class`` on
    ``venue``, or None when the table cites none for the pair."""
    return CITED_VENUE_SESSIONS.get((str(asset_class), str(venue)))


# OVERTAKEN, the CITED_VENUE_SESSIONS comment above reading "The session each
# ``(asset class, venue)`` publishes": the venue's own product record publishes
# it through ``market_session``, and the table answers where it published none.
def session_for(recorded: Any, asset_class: str, venue: str) -> Optional[str]:
    """The session governing one market: ``recorded.session`` where the venue
    published one ``SESSIONS_DECLARED`` holds, else the ``CITED_VENUE_SESSIONS``
    row for the pair.

    ``SESSION_US_EQUITY`` wins wherever either source reads it, so neither
    source can widen the hours the other restricts.
    """
    declared = getattr(recorded, "session", None)
    if type(declared) is not str or declared not in SESSIONS_DECLARED:
        declared = None
    cited = venue_session(asset_class, venue)
    if declared == SESSION_US_EQUITY or cited == SESSION_US_EQUITY:
        return SESSION_US_EQUITY
    return declared or cited


#: The settlement delay each ``(asset class, venue)`` publishes, in days, keyed
#: as ``CITED_UNIT_RULES`` is keyed. A pair absent here publishes none, and a
#: cited zero is a venue returning the cash of a sale at once.
#
# Interactive Brokers is the first venue to publish a delay of more than zero,
# and it publishes two. Its own Trading Outside Regular Trading Hours page
# states the equity figure: "all US equities settle on a T+1 basis since May
# 2024." Its own Spot Currencies page states the currency figure twice:
# "Settlement typically occurs within two business days" and "Fast settlement,
# typically in T+2 (trade date plus two days)." Its four other sectors hold no
# row: no ibkr page read names a settlement day count for a futures contract, a
# spot-gold trade or a crypto trade, and an absent row claims nothing.
#
# tastytrade publishes three figures for one sector and this row carries the
# longest. Quoted whole from its own crypto page: "Trades closed before anytime
# on Sunday and those closed before 12am CT Monday thru Wednesday will settle
# T+2. Trades placed before 12am CT Thursday and Friday will settle T+4. Trades
# closed on Saturday (at any time) will settle T+3." This table holds one float
# per pair, and a shorter figure would let a Thursday sale fund a buy the venue
# has not funded; the longest is never early on any day. Its five other sectors
# hold no row: nothing on the 20 tastytrade.com pages read names a settlement day
# count for an equity or a futures contract, and an absent row claims nothing.
#
# webull holds no row in any of its six sectors, and the absence is a count. Of
# the 34 pages of its own documentation read, the words naming settlement number
# four and all four are field names on one route -- ``settled_cash``,
# ``unsettled_cash``, "Settled Cash" and "Unsettled Cash" on
# ``/trading/assets/balances/get`` -- while an invented settlement phrase names
# zero. A field is the figure and not the delay, so no day count is established
# and an absent row claims nothing.
# The venue publishing ``unsettled_cash`` itself is the better reading of row 9
# than any cited delay, and nothing reads that field yet.
#
# etrade holds no row in any of its six sectors, and the absence is a count. Its
# own Client Agreement defines the moment and never the delay: "'Settlement
# Date' shall mean the date that a purchase or sale in your Self-Directed
# Account is scheduled to be paid for or delivered." Over the 32 us.etrade.com
# pages read, 998,389 characters, "T+1" names 0 and "good faith violation"
# names 0, while "settlement date" names 27 and "business day after" names 1.
# A definition is the moment and not the day count, and the one "business day
# after" is about a cash transfer -- "available for investment or withdrawal on
# the third business day after the date of deposit" -- so no trade settlement
# delay is established and an absent row claims nothing. The other nearby figure
# is funding and not settlement: "we must receive such funds at least one
# Business Day before the Settlement Date".
# Fidelity publishes the day count in words and holds two rows for it. Quoted
# whole from its own cash-account page: "According to industry standards, most
# securities have a settlement date that occurs on trade date plus 1 business
# days (T+1). That means that if you buy a stock on a Monday, settlement date
# would be Tuesday." Its own page also names the three violations the delay
# causes -- a good faith violation, a freeriding violation and a cash
# liquidation violation -- with the worked example "when the ABC purchase
# settles on Tuesday, Marty's cash account will not have sufficient settled cash
# to pay for the purchase because the sale of the XYZ stock will not settle until
# Wednesday". stocks and indices take the row because both are that security.
# crypto and commodities take none: neither Fidelity Digital Assets nor the
# metal desk publishes a day count, and an absent row claims nothing.
CITED_VENUE_SETTLEMENT: dict[tuple[str, str], float] = {
    (CLASS_CRYPTO, "coinbase"): 0.0,
    (CLASS_STOCKS, "ibkr"): 1.0,
    (CLASS_FOREX, "ibkr"): 2.0,
    (CLASS_CRYPTO, "tastytrade"): 4.0,
    (CLASS_STOCKS, "fidelity"): 1.0,
    (CLASS_INDICES, "fidelity"): 1.0,
}

#: What a fold carries when ``unsettled_usd`` leaves it nothing to spend.
HELD_UNSETTLED_CASH = "the venue has not settled the sale"


def venue_settlement_days(asset_class: str, venue: str) -> Optional[float]:
    """The settlement delay ``CITED_VENUE_SETTLEMENT`` cites for ``asset_class``
    on ``venue`` in days, or None when the table cites none for the pair."""
    return CITED_VENUE_SETTLEMENT.get((str(asset_class), str(venue)))


def unsettled_usd(sales: Any, moment_s: Any, settlement_days: Any) -> float:
    """The dollars in ``sales`` the venue has not settled at ``moment_s``: the
    ``usd`` of each whose ``created_ts`` falls inside ``settlement_days``.

    Zero where the venue published no delay, where ``settlement_days`` is no
    positive finite figure, and where ``moment_s`` is not a finite number.
    """
    if not rule_published(settlement_days):
        return 0.0
    days = float(settlement_days)
    if days <= 0.0:
        return 0.0
    if type(moment_s) not in (int, float) or not math.isfinite(float(moment_s)):
        return 0.0
    cutoff = float(moment_s) - days * SETTLEMENT_DAY_SECONDS
    held = 0.0
    for one in sales or ():
        if not isinstance(one, dict):
            continue
        created = one.get("created_ts")
        if type(created) not in (int, float) or not math.isfinite(float(created)):
            continue
        if float(created) <= cutoff:
            continue
        usd = one.get("usd")
        if type(usd) not in (int, float) or not math.isfinite(float(usd)):
            continue
        if float(usd) <= 0.0:
            continue
        held += float(usd)
    return held


def sale_settlement(usd: Any, moment_s: Any) -> Optional[dict]:
    """One sale's ``usd`` and ``created_ts`` as ``unsettled_usd`` reads them, None where either is no finite figure."""
    amount = as_finite_float(usd)
    stamp = as_finite_float(moment_s)
    if amount is None or stamp is None or amount <= 0.0:
        return None
    return {"created_ts": stamp, "usd": amount}


def kept_sale_settlements(sales: Any, moment_s: float) -> list:
    """The ``sales`` still inside the longest ``CITED_VENUE_SETTLEMENT`` delay at ``moment_s``."""
    days = max(CITED_VENUE_SETTLEMENT.values(), default=0.0)
    cutoff = float(moment_s) - days * SETTLEMENT_DAY_SECONDS
    kept: list = []
    for one in sales or ():
        if not isinstance(one, dict):
            continue
        settled = sale_settlement(one.get("usd"), one.get("created_ts"))
        if settled is not None and settled["created_ts"] > cutoff:
            kept.append(settled)
    return kept


def spend_less_unsettled_usd(spend: float, cash_usd: Any, held_usd: Any) -> float:
    """``spend`` held to ``cash_usd`` less ``held_usd``, never below zero.

    ``spend`` is answered unchanged while ``held_usd`` is no positive finite
    amount, so a venue publishing no settlement delay caps nothing.
    """
    if type(held_usd) not in (int, float) or not math.isfinite(float(held_usd)):
        return spend
    if float(held_usd) <= 0.0:
        return spend
    if type(cash_usd) not in (int, float) or not math.isfinite(float(cash_usd)):
        return spend
    return min(spend, max(0.0, float(cash_usd) - float(held_usd)))


def free_cash_spend_usd(
    spend_usd: float, spendable_usd: float, fee_pct: float
) -> float:
    """``spend_usd`` capped so it and its ``fee_pct`` fee, charged on top, fit ``spendable_usd`` floored at zero."""
    return min(spend_usd, max(0.0, spendable_usd) / (1.0 + fee_pct / 100.0))


#: What a buy carries when the venue's free balance cannot be read.
FREE_CASH_UNREAD = "the venue's free balance could not be read"


@dataclass(frozen=True)
class FreeCash:
    """A wallet's ``free_usd`` the venue reports, ``in_flight_usd`` of orders not yet answered, and ``unsettled_usd`` of sales."""

    free_usd: float
    in_flight_usd: float
    unsettled_usd: float

    @property
    def spendable_usd(self) -> float:
        """``free_usd`` less ``in_flight_usd`` and ``unsettled_usd``, never below zero."""
        return max(0.0, self.free_usd - self.in_flight_usd - self.unsettled_usd)


def free_cash_shortfall(cost_usd: float, fee_pct: float, cash: FreeCash) -> str:
    """Why ``cost_usd`` and its ``fee_pct`` fee do not fit ``cash.spendable_usd``, empty where they fit."""
    if free_cash_spend_usd(cost_usd, cash.spendable_usd, fee_pct) >= cost_usd:
        return ""
    unsettled = (
        f", less ${cash.unsettled_usd:.4f} of sales the venue has not settled"
        if cash.unsettled_usd > 0.0
        else ""
    )
    return (
        f"${cost_usd:.4f} and its {fee_pct:g}% fee do not fit the "
        f"${cash.free_usd:.4f} the venue reports free, less "
        f"${cash.in_flight_usd:.4f} in orders sent and not yet answered{unsettled}"
    )


@dataclass(frozen=True)
class SessionWindow:
    """One dated contract's trading window off its own product record, epoch
    seconds: open from ``opens_s`` to ``closes_s``, closed from
    ``paused_from_s`` to ``paused_until_s``."""

    opens_s: float
    closes_s: float
    paused_from_s: Optional[float] = None
    paused_until_s: Optional[float] = None


def session_moment(moment_s: Any) -> Optional[float]:
    """``moment_s`` as epoch seconds, and None for anything but a finite int or
    float."""
    if type(moment_s) not in (int, float):
        return None
    held = float(moment_s)
    if not math.isfinite(held):
        return None
    return held


def session_window(
    opens_s: Any,
    closes_s: Any,
    paused_from_s: Any = None,
    paused_until_s: Any = None,
) -> Optional[SessionWindow]:
    """The ``SessionWindow`` from ``opens_s`` to ``closes_s``, and None unless
    ``session_moment`` reads both and ``opens_s`` comes first.

    A pause outside the window is dropped, a pause covering one end moves that
    end, and a pause covering both leaves no window.
    """
    opens, closes = session_moment(opens_s), session_moment(closes_s)
    if opens is None or closes is None or opens >= closes:
        return None
    start, end = session_moment(paused_from_s), session_moment(paused_until_s)
    if start is None or end is None or start >= end:
        return SessionWindow(opens, closes)
    if end <= opens or start >= closes:
        return SessionWindow(opens, closes)
    if start <= opens and end >= closes:
        return None
    if start <= opens:
        return SessionWindow(end, closes)
    if end >= closes:
        return SessionWindow(opens, start)
    return SessionWindow(opens, closes, start, end)


def _window_paused(window: SessionWindow, moment: float) -> bool:
    """True while ``moment`` sits inside ``window``'s pause."""
    start, end = window.paused_from_s, window.paused_until_s
    return start is not None and end is not None and start <= moment < end


def _window_open(window: SessionWindow, moment: float) -> bool:
    """True while ``moment`` sits inside ``window`` and outside its pause."""
    if not window.opens_s <= moment < window.closes_s:
        return False
    return not _window_paused(window, moment)


def _window_next_open(window: SessionWindow, moment: float) -> Optional[float]:
    """The moment ``window`` next opens after ``moment``, and None where the
    record names no later open."""
    if moment < window.opens_s:
        return window.opens_s
    if _window_paused(window, moment):
        return window.paused_until_s
    return None


def _window_next_close(window: SessionWindow, moment: float) -> Optional[float]:
    """The moment ``window`` next closes after ``moment``, and None once it has
    closed."""
    if moment >= window.closes_s:
        return None
    start = window.paused_from_s
    if start is not None and moment < start:
        return start
    return window.closes_s


def session_open(
    session: Optional[str], moment_s: Any, window: Optional[SessionWindow] = None
) -> Optional[bool]:
    """Whether a market on ``session`` is open at ``moment_s``, epoch seconds,
    with ``window`` answering first where given.

    ``SESSION_CONTINUOUS`` is open at every moment, ``SESSION_US_EQUITY`` reads
    ``accepts_order``, and None answers any other session and a moment
    ``session_moment`` refuses.
    """
    moment = session_moment(moment_s)
    if moment is None:
        return None
    if window is not None:
        return _window_open(window, moment)
    if session == SESSION_CONTINUOUS:
        return True
    if session != SESSION_US_EQUITY:
        return None
    try:
        return accepts_order(moment)
    except (OSError, OverflowError, ValueError):
        return None


def session_next_open(
    session: Optional[str], moment_s: Any, window: Optional[SessionWindow] = None
) -> Optional[float]:
    """The epoch second a market on ``session`` next opens after ``moment_s``,
    with ``window`` answering first where given.

    ``SESSION_US_EQUITY`` reads ``market_hours.next_regular_open``, and None
    answers ``SESSION_CONTINUOUS``, every other session and a refused moment.
    """
    from ...stocks.market_hours import next_regular_open

    moment = session_moment(moment_s)
    if moment is None:
        return None
    if window is not None:
        return _window_next_open(window, moment)
    if session != SESSION_US_EQUITY:
        return None
    try:
        return next_regular_open(moment)
    except (OSError, OverflowError, ValueError):
        return None


def session_next_close(
    session: Optional[str], moment_s: Any, window: Optional[SessionWindow] = None
) -> Optional[float]:
    """The epoch second a market on ``session`` next closes after ``moment_s``,
    with ``window`` answering first where given.

    ``SESSION_US_EQUITY`` reads ``market_hours.next_regular_close``, and None
    answers ``SESSION_CONTINUOUS``, every other session and a refused moment.
    """
    from ...stocks.market_hours import next_regular_close

    moment = session_moment(moment_s)
    if moment is None:
        return None
    if window is not None:
        return _window_next_close(window, moment)
    if session != SESSION_US_EQUITY:
        return None
    try:
        return next_regular_close(moment)
    except (OSError, OverflowError, ValueError):
        return None


def outside_session(session: Optional[str], moment_s: Any) -> bool:
    """True only where ``session`` is ``SESSION_US_EQUITY`` and ``session_open``
    reads it closed at ``moment_s``; every other session holds nothing."""
    return session == SESSION_US_EQUITY and session_open(session, moment_s) is False


# ``MarketSession`` decides this and not ``session_open``: a venue takes a
# whole-unit order in the pre-market and after-hours windows ``session_at`` names.
def session_unit_rule(session: Optional[str], moment_s: Any) -> Optional[str]:
    """``WHOLE_UNITS`` while ``session`` takes a whole unit alone at
    ``moment_s``, epoch seconds, and None at every other moment.

    ``SESSION_US_EQUITY`` takes a fraction inside ``MarketSession.REGULAR`` and
    a whole unit in every window outside it.
    """
    if session != SESSION_US_EQUITY:
        return None
    moment = session_moment(moment_s)
    if moment is None:
        return None
    try:
        regular = session_at(moment) == MarketSession.REGULAR
    except (OSError, OverflowError, ValueError):
        return None
    return None if regular else WHOLE_UNITS


# ``market_replaces_market_order`` reads this at the order site and not off the
# cached record, which carries one answer for the whole day.
def session_order_types(session: Optional[str], moment_s: Any) -> Optional[str]:
    """``ORDER_TYPES_LIMIT_ONLY`` while ``session`` takes a limit order alone at
    ``moment_s``, epoch seconds, and None at every other moment.

    ``SESSION_US_EQUITY`` takes a market order inside ``MarketSession.REGULAR``
    and a limit order alone in every window outside it.
    """
    if session_unit_rule(session, moment_s) != WHOLE_UNITS:
        return None
    return ORDER_TYPES_LIMIT_ONLY


#: The three shapes a venue's size field takes: a count of whole units, a count
#: carrying a fraction, and a cash amount in the quote currency.
SHAPE_WHOLE_UNITS = "whole units"
SHAPE_FRACTIONAL_UNITS = "fractional units"
SHAPE_CASH_AMOUNT = "cash amount"

#: The three names above, closed. A name outside this set is no shape, so a
#: corrupt recorded value names nothing rather than widening what is permitted.
SIZE_SHAPES = (SHAPE_WHOLE_UNITS, SHAPE_FRACTIONAL_UNITS, SHAPE_CASH_AMOUNT)

#: The order the shapes are read in: the finest count first, so a market
#: permitting a fraction names the step the venue published for it.
SHAPE_PREFERENCE = (SHAPE_FRACTIONAL_UNITS, SHAPE_WHOLE_UNITS, SHAPE_CASH_AMOUNT)

#: The two sides a venue's permission set names a shape on separately.
SIDE_BUY = "buy"
SIDE_SELL = "sell"
ORDER_SIDES = (SIDE_BUY, SIDE_SELL)


def shapes_named(shapes: Any) -> str:
    """``shapes`` as one phrase in ``SHAPE_PREFERENCE`` order, empty for a set
    naming no member of it."""
    held = shapes or frozenset()
    return ", ".join(one for one in SHAPE_PREFERENCE if one in held)


def permits_size_shapes(recorded: Any) -> bool:
    """True while ``recorded`` publishes a permission set on either side,
    telling an absent set from one naming no shape."""
    for name in ("buy_size_shapes", "sell_size_shapes"):
        if isinstance(getattr(recorded, name, None), (frozenset, set)):
            return True
    return False


def permitted_size_shapes(recorded: Any, side: Any) -> Optional[frozenset]:
    """The shapes ``recorded`` permits on ``side``, off ``buy_size_shapes`` or
    ``sell_size_shapes``.

    None where the venue published no set, an empty frozenset where it published
    one naming no shape, and ``ValueError`` for a side outside ``ORDER_SIDES``.
    """
    held = str(side)
    if held == SIDE_BUY:
        published = getattr(recorded, "buy_size_shapes", None)
    elif held == SIDE_SELL:
        published = getattr(recorded, "sell_size_shapes", None)
    else:
        raise ValueError(f"order side {side!r} is not one of {ORDER_SIDES}")
    if not isinstance(published, (frozenset, set)):
        return None
    return frozenset(str(one) for one in published if str(one) in SIZE_SHAPES)


def session_size_shapes(session: Any, moment_s: Any) -> Optional[frozenset]:
    """The shapes ``session`` leaves at ``moment_s``, epoch seconds.

    ``SHAPE_WHOLE_UNITS`` alone where ``session_unit_rule`` reads
    ``WHOLE_UNITS``, and None at every other moment.
    """
    if session_unit_rule(session, moment_s) != WHOLE_UNITS:
        return None
    return frozenset({SHAPE_WHOLE_UNITS})


def permitted_order_shape(
    recorded: Any, side: Any, moment_s: Any = None
) -> Optional[str]:
    """The shape an order of ``side`` into ``recorded`` names at ``moment_s``,
    the first of ``SHAPE_PREFERENCE`` both its permission set and
    ``session_size_shapes`` leave.

    None where the record publishes no permission set and None where the set and
    the session leave no shape, which ``permits_size_shapes`` tells apart.
    """
    allowed = permitted_size_shapes(recorded, side)
    if allowed is None:
        return None
    narrowed = session_size_shapes(getattr(recorded, "session", None), moment_s)
    if narrowed is not None:
        allowed = allowed & narrowed
    for shape in SHAPE_PREFERENCE:
        if shape in allowed:
            return shape
    return None


def shape_unit_rule(shape: Any) -> Optional[str]:
    """The ``UNIT_RULES`` member ``shape`` sizes a unit count under.

    ``FRACTIONAL_UNITS`` for ``SHAPE_FRACTIONAL_UNITS``, ``WHOLE_UNITS`` for
    ``SHAPE_WHOLE_UNITS``, and None for ``SHAPE_CASH_AMOUNT``, which names no
    unit count.
    """
    held = str(shape)
    if held == SHAPE_FRACTIONAL_UNITS:
        return FRACTIONAL_UNITS
    if held == SHAPE_WHOLE_UNITS:
        return WHOLE_UNITS
    return None


#: The four answers ``tradeable_answer`` gives; neither ``TRADEABLE_UNKNOWN`` nor
#: ``TRADEABLE_NO_RATE`` is ever read as yes or no.
TRADEABLE_YES = "can size a scrum"
TRADEABLE_NO = "cannot size a scrum"
TRADEABLE_UNKNOWN = "size rules not read"
TRADEABLE_NO_RATE = "no dollar rate read"

#: The Target Balance and interval a caller holding no bot assumes.
ASSUMED_TARGET_BALANCE_USD = 350.0
ASSUMED_SCRUMMING_INTERVAL_PCT = 5.0

#: The excess ``tradeable_answer`` assumes for a caller holding no bot, so a
#: ``TRADEABLE_NO`` from this figure speaks for the assumed target alone.
#: ``bot_scrum_excess_usd`` answers one bot's own excess.
REFERENCE_SCRUM_EXCESS_USD = scrumming_interval_usd(
    ASSUMED_TARGET_BALANCE_USD, ASSUMED_SCRUMMING_INTERVAL_PCT
)

#: What a screen measuring against ``REFERENCE_SCRUM_EXCESS_USD`` says it
#: measured against, so the assumption reaches the screen.
ASSUMED_EXCESS_NOTE_FORMAT = (
    "against an assumed scrum excess of ${excess:,.2f}, from a ${target:,.2f} "
    "Target Balance at a {interval:g}% interval"
)

#: What a screen measuring against the saved fleet's own largest excess says.
FLEET_EXCESS_NOTE_FORMAT = (
    "against ${excess:,.2f}, the largest scrum excess the {held} saved bot(s) "
    "produce"
)


def assumed_excess_note() -> str:
    """``ASSUMED_EXCESS_NOTE_FORMAT`` over the assumed pair, the sentence a
    screen draws where no bot and no saved fleet give an excess."""
    return ASSUMED_EXCESS_NOTE_FORMAT.format(
        excess=REFERENCE_SCRUM_EXCESS_USD,
        target=ASSUMED_TARGET_BALANCE_USD,
        interval=ASSUMED_SCRUMMING_INTERVAL_PCT,
    )


def fleet_excess_note(excess_usd: Any, held: Any) -> str:
    """``FLEET_EXCESS_NOTE_FORMAT`` over ``excess_usd`` and the ``held`` count,
    the sentence a screen draws for a figure read from the saved fleet."""
    return FLEET_EXCESS_NOTE_FORMAT.format(excess=float(excess_usd), held=int(held))


def bot_scrum_excess_usd(target_balance: Any, scrumming_interval_pct: Any) -> float:
    """One bot's own scrum excess, the figure ``tradeable_answer`` measures that
    bot's market against.

    ``scrumming_interval_usd`` over the bot's own two figures, and
    ``REFERENCE_SCRUM_EXCESS_USD`` where ``target_balance`` or
    ``scrumming_interval_pct`` is unreadable or not positive.
    """
    if type(target_balance) not in (int, float):
        return REFERENCE_SCRUM_EXCESS_USD
    if type(scrumming_interval_pct) not in (int, float):
        return REFERENCE_SCRUM_EXCESS_USD
    target = float(target_balance)
    interval = float(scrumming_interval_pct)
    if not math.isfinite(target) or target <= 0.0:
        return REFERENCE_SCRUM_EXCESS_USD
    if not math.isfinite(interval) or interval <= 0.0:
        return REFERENCE_SCRUM_EXCESS_USD
    held = scrumming_interval_usd(target, interval)
    if not math.isfinite(held) or held <= 0.0:
        return REFERENCE_SCRUM_EXCESS_USD
    return held


def smallest_amount_units(rules: Any) -> Optional[float]:
    """``MarketRules.smallest_amount`` in base units through ``MarketRules.contract_size``, None where the venue published no amount."""
    amount = getattr(rules, "smallest_amount", None)
    if amount is None:
        return None
    return float(
        units_for_contracts(float(amount), getattr(rules, "contract_size", None))
    )


def smallest_amount_cost(rules: Any, price: Optional[float]) -> Optional[float]:
    """``smallest_amount_units`` at ``price`` in the quote currency, None while either is unread or ``price`` is not positive."""
    units = smallest_amount_units(rules)
    if units is None or price is None or not math.isfinite(price) or price <= 0.0:
        return None
    return units * float(price)


def smallest_amount_usd(
    rules: Any, price: Optional[float], *, rate: QuoteRate
) -> Optional[float]:
    """``smallest_amount_cost`` in dollars through ``quote_usd`` at ``rate``."""
    return quote_usd(smallest_amount_cost(rules, price), rate)


def smallest_order_cost(rules: Any, price: Optional[float]) -> Optional[float]:
    """The larger of ``smallest_amount_cost`` and a published ``min_cost``, None while the venue published neither or ``price`` is unread."""
    cost = getattr(rules, "min_cost", None)
    cost_published = cost is not None and math.isfinite(cost)
    floor = float(cost) if cost_published else 0.0
    if getattr(rules, "smallest_amount", None) is None:
        return floor if cost_published else None
    amount = smallest_amount_cost(rules, price)
    if amount is None:
        return None
    return max(floor, amount)


def smallest_order_usd(
    rules: Any, price: Optional[float], *, rate: QuoteRate
) -> Optional[float]:
    """``smallest_order_cost`` in dollars through ``quote_usd`` at ``rate``."""
    return quote_usd(smallest_order_cost(rules, price), rate)


def whole_unit_order_usd(
    rules: Any, price: Optional[float], *, rate: QuoteRate
) -> Optional[float]:
    """``smallest_amount_usd`` while ``recorded_unit_rule`` reads ``WHOLE_UNITS``, else None."""
    if recorded_unit_rule(rules) != WHOLE_UNITS:
        return None
    return smallest_amount_usd(rules, price, rate=rate)


def smallest_whole_order_over_excess(
    rules: Any, price: Optional[float], excess_usd: float, *, rate: QuoteRate
) -> bool:
    """True while ``whole_unit_order_usd`` at ``price`` costs more than a positive finite ``excess_usd``."""
    unit_usd = whole_unit_order_usd(rules, price, rate=rate)
    return (
        unit_usd is not None
        and math.isfinite(excess_usd)
        and excess_usd > 0.0
        and unit_usd > excess_usd
    )


def tradeable_answer(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> str:
    """Whether ``excess_usd`` meets the smallest order ``rules`` accept.

    ``TRADEABLE_YES`` while the smallest order the venue accepts costs no more
    than ``excess_usd``, ``TRADEABLE_NO`` while it costs more, and
    ``TRADEABLE_UNKNOWN`` while no record was read or no price is known.

    OVERTAKEN: "``TRADEABLE_UNKNOWN`` while no record was read or no price is
    known."
    ``TRADEABLE_UNKNOWN`` while no record was read, no price is known, or
    ``smallest_order_usd`` answers None because the venue published no size rule
    and no minimum cost.
    """
    if rules is None or not getattr(rules, "read", False):
        return TRADEABLE_UNKNOWN
    if not math.isfinite(excess_usd) or excess_usd <= 0.0:
        return TRADEABLE_UNKNOWN
    floor_usd = smallest_order_usd(rules, price, rate=rate)
    if floor_usd is None:
        if rate_unread(smallest_order_cost(rules, price), rate):
            return TRADEABLE_NO_RATE
        return TRADEABLE_UNKNOWN
    return TRADEABLE_YES if floor_usd <= excess_usd else TRADEABLE_NO


#: The bot as written, and the three variants the venue comparison names. Each
#: variant is named by the venue shape it absorbs.
# OVERTAKEN, the comment above reading "Each variant is named by the venue shape
# it absorbs": a variant is named by the SECTOR it serves, and the venue shape it
# absorbs is a mechanic the variant reads. ``SECTOR_VARIANTS`` names the first
# axis and ``MECHANIC_MARKETS`` the second.
# OVERTAKEN, the four names below reading ``VARIANT_NONE``,
# ``VARIANT_LIMIT_ONLY``, ``VARIANT_CASH_AMOUNT`` and
# ``VARIANT_ROLLING_POSITION``: each named a venue order-formatting mechanic
# rather than a sector, so each is a ``MECHANIC_`` name below and none is a
# variant. ``VARIANT_CASH_AMOUNT`` is gone; ``size_shape_refusal`` names the
# shape ``permitted_order_shape`` left instead.

#: The variant each sector names, the first axis: a variant exists because a
#: sector needs one. Every key is spelled as ``ata_spm.ASSET_CLASSES`` spells it.
SECTOR_VARIANTS: dict[str, str] = {
    CLASS_CRYPTO: "Crypto Scrumming",
    CLASS_STOCKS: "Stock Scrumming",
    CLASS_COMMODITIES: "Commodity Scrumming",
    CLASS_FOREX: "Forex Scrumming",
    CLASS_INDICES: "Index Scrumming",
    CLASS_FUTURES_PERPS: "Futures Scrumming",
}

#: The variant a market sized in whole units trades under while
#: ``whole_unit_order_usd`` costs more than the excess, whatever its sector.
VARIANT_WHOLE_UNIT = "Whole Unit Scrumming"

#: The variant a market read with no sector named trades under, which the Market
#: Inspector's ticker rows and ``variant_trades_market`` ask for.
VARIANT_SECTOR_UNNAMED = "Scrumming"

#: What a market naming a sector no ``SECTOR_VARIANTS`` row holds carries, so a
#: sector with no variant is refused rather than traded under another's.
SECTOR_VARIANT_UNBUILT_FORMAT = "{sector} Scrumming"

#: The second axis: the one order-formatting difference one venue's own protocol
#: puts on a market. A mechanic is a property a sector variant reads while
#: sizing, never a variant of its own.
MECHANIC_NONE = "no order-formatting difference"
MECHANIC_LIMIT_ONLY = "the venue declares no market order"
MECHANIC_EXPIRY = "the venue expires this market on a date"
MECHANIC_SMALLEST_ORDER_OVER_EXCESS = (
    "the market's smallest whole-unit order costs more than the excess"
)

#: A market whose own permission set names which of ``SIZE_SHAPES`` each side
#: may take, so one market names three sizes at three hours of one day.
MECHANIC_PERMITTED_SHAPE = "the venue publishes the size shapes each side may take"

#: The market shape each mechanic absorbs, one row per mechanic.
MECHANIC_MARKETS: dict[str, str] = {
    MECHANIC_NONE: "a market naming a unit count on a venue taking a market order",
    MECHANIC_LIMIT_ONLY: "a market on a venue declaring no market order",
    MECHANIC_SMALLEST_ORDER_OVER_EXCESS: (
        "a market sized in whole units whose smallest order costs more than the "
        "excess"
    ),
    MECHANIC_EXPIRY: "a market the venue expires on a date",
    MECHANIC_PERMITTED_SHAPE: (
        "a market whose own permission set names the size shapes each side may "
        "take, narrowed by its session"
    ),
}

#: The variants the running program holds: one per sector, the operator's
#: approved whole-unit variant, and the one a market read with no sector asked
#: trades under. A sector outside ``SECTOR_VARIANTS`` is absent here, so
#: ``variant_holds_market`` refuses it.
VARIANTS_BUILT = frozenset(SECTOR_VARIANTS.values()) | {
    VARIANT_WHOLE_UNIT,
    VARIANT_SECTOR_UNNAMED,
}

#: What a market no built variant trades carries, naming the variant it needs
#: and the shape that variant absorbs.
UNTRADEABLE_REASON_FORMAT = "{variant} is not built: {market}"

#: The market shape a sector variant absorbs, read into
#: ``UNTRADEABLE_REASON_FORMAT`` where ``VARIANTS_BUILT`` holds no variant for
#: the sector the market names.
SECTOR_MARKET_FORMAT = "a market the venue serves in its {sector} sector"

#: What ``untradeable_reason`` names for a ``VARIANT_WHOLE_UNIT`` market that
#: ``market_unit_rule`` does not read in ``WHOLE_UNITS``.
WHOLE_UNIT_STEP_IS_A_FRACTION = (
    "Whole Unit Scrumming sizes whole units and this market steps in "
    "fractions, so no built variant sizes an order costing this much"
)

#: What ``untradeable_reason`` names for a market ``contract_fits_no_variant`` reads True.
CONTRACT_FITS_NO_VARIANT_FORMAT = (
    "This contract's smallest order, {units:g} units, costs ${cost:,.2f}, more "
    "than the ${excess:,.2f} excess, and it {step}, so no built variant sizes it"
)

#: The two steps ``CONTRACT_FITS_NO_VARIANT_FORMAT`` names, by ``recorded_unit_rule``.
CONTRACT_STEP_IN_PARTS = "steps in parts of one contract"
CONTRACT_STEP_UNPUBLISHED = "publishes no size step"

#: What ``untradeable_reason`` names for a market whose ``variant_test_cost`` has no dollar rate.
NO_QUOTE_RATE_FORMAT = (
    "This market's smallest order, {units:g} units, costs {cost:g} {quote}, and "
    "no {pair} rate has been read, so it cannot be set against the "
    "${excess:,.2f} excess"
)


# OVERTAKEN in venue_variant's docstring below: "``VARIANT_WHOLE_UNIT`` while
# ``tradeable_answer`` reads ``TRADEABLE_NO``, ``VARIANT_LIMIT_ONLY`` while the
# record declares ``ORDER_TYPES_LIMIT_ONLY``, and ``VARIANT_NONE`` for every
# other record, an unread one included."
# ``VARIANT_ROLLING_POSITION`` is answered first, while ``MarketRules.expires``
# is True; the three answers above follow it unchanged and read no expiry.
# ``VARIANT_PERMITTED_SHAPE`` follows the expiry, while ``permits_size_shapes``
# reads a published permission set; a market carrying none reads no further.
# OVERTAKEN, every sentence above: ``venue_variant`` answers a ``MECHANIC_``
# name and not a variant, under the same five tests in the same order, so no
# market's answer moves. ``sector_variant`` answers the variant.
# ``MECHANIC_EXPIRY`` is answered first, then ``MECHANIC_PERMITTED_SHAPE``, then
# ``MECHANIC_SMALLEST_ORDER_OVER_EXCESS``, then ``MECHANIC_LIMIT_ONLY``, and
# ``MECHANIC_NONE`` answers every other record, an unread one included.
def venue_variant(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> str:
    """The order-formatting mechanic one market's own rules carry, the second
    axis a ``SECTOR_VARIANTS`` variant reads while sizing.

    One ``MECHANIC_MARKETS`` name per market, the first of the five tests that
    answers.
    """
    if rules is None or not getattr(rules, "read", False):
        return MECHANIC_NONE
    if getattr(rules, "expires", False):
        return MECHANIC_EXPIRY
    if permits_size_shapes(rules):
        return MECHANIC_PERMITTED_SHAPE
    if smallest_whole_order_over_excess(rules, price, excess_usd, rate=rate):
        return MECHANIC_SMALLEST_ORDER_OVER_EXCESS
    if getattr(rules, "order_types", None) == ORDER_TYPES_LIMIT_ONLY:
        return MECHANIC_LIMIT_ONLY
    return MECHANIC_NONE


def sector_variant(
    asset_class: str = "",
    rules: Any = None,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> str:
    """The variant one market trades under: ``SECTOR_VARIANTS`` names it, and
    ``VARIANT_WHOLE_UNIT`` answers first while ``smallest_whole_order_over_excess``
    reads True.

    ``VARIANT_SECTOR_UNNAMED`` where no sector is asked, and
    ``SECTOR_VARIANT_UNBUILT_FORMAT`` for a sector ``SECTOR_VARIANTS`` has no
    row for, which ``VARIANTS_BUILT`` lacks.
    """
    if smallest_whole_order_over_excess(rules, price, excess_usd, rate=rate):
        return VARIANT_WHOLE_UNIT
    named = str(asset_class or "")
    if not named:
        return VARIANT_SECTOR_UNNAMED
    held = SECTOR_VARIANTS.get(named)
    if held is not None:
        return held
    return SECTOR_VARIANT_UNBUILT_FORMAT.format(sector=named)


def market_permits_close(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> bool:
    """True only while ``venue_variant`` reads ``MECHANIC_EXPIRY`` for one
    market, whose sell carries the expiry notice
    ``BotContainer.guarded_place_order`` emits."""
    return venue_variant(rules, price, excess_usd, rate=rate) == MECHANIC_EXPIRY


def variant_built(variant: Any) -> bool:
    """True while ``VARIANTS_BUILT`` holds ``variant``."""
    return str(variant) in VARIANTS_BUILT


def mechanic_market(mechanic: Any) -> str:
    """The market shape ``MECHANIC_MARKETS`` names for ``mechanic``, empty for a
    name no row holds."""
    return MECHANIC_MARKETS.get(str(mechanic), "")


# OVERTAKEN, quoted whole from this function's own docstring:
#   "or while ``venue_variant`` reads ``MECHANIC_LIMIT_ONLY`` for the market
#   itself"
# True today: the record's own declaration is read here directly, because
# ``venue_variant`` answers one mechanic per market and four tests win ahead of
# ``MECHANIC_LIMIT_ONLY``. Interactive Brokers' spot gold is the market that
# found it: its own Limit Order page lists ``CMDTY`` and its Market Order page
# does not, so the record declares ``ORDER_TYPES_LIMIT_ONLY``, and at $4,100 an
# ounce ``MECHANIC_SMALLEST_ORDER_OVER_EXCESS`` won first and a market order
# would have gone to a venue publishing no market order for it.
def market_replaces_market_order(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    moment_s: Any = None,
    *,
    rate: QuoteRate,
) -> bool:
    """True while ``session_order_types`` reads ``ORDER_TYPES_LIMIT_ONLY`` for
    the market's own session at ``moment_s``, while the record itself declares
    ``ORDER_TYPES_LIMIT_ONLY``, or while ``venue_variant`` reads
    ``MECHANIC_LIMIT_ONLY``.

    An omitted ``moment_s`` leaves the session out and answers off the record
    and ``venue_variant`` alone.
    """
    if (
        session_order_types(getattr(rules, "session", None), moment_s)
        == ORDER_TYPES_LIMIT_ONLY
    ):
        return True
    if getattr(rules, "order_types", None) == ORDER_TYPES_LIMIT_ONLY:
        return True
    return venue_variant(rules, price, excess_usd, rate=rate) == MECHANIC_LIMIT_ONLY


def variant_trades_market(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> bool:
    """True while the program holds the variant one market selects, with no
    class and no venue asked, so ``market_unit_rule`` reads the recorded step."""
    return variant_holds_market(rules, "", "", price, excess_usd, rate=rate)


def variant_test_cost(rules: Any, price: Optional[float]) -> Optional[float]:
    """``smallest_amount_cost`` of a market ``sector_variant`` or ``contract_fits_no_variant`` sets against the excess, else None."""
    if rules is None or not getattr(rules, "read", False):
        return None
    whole = recorded_unit_rule(rules) == WHOLE_UNITS
    if not whole and not contract_size_divides(getattr(rules, "contract_size", None)):
        return None
    return smallest_amount_cost(rules, price)


def contract_fits_no_variant(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> bool:
    """True while a market with a published ``contract_size`` steps outside ``WHOLE_UNITS`` and ``smallest_amount_usd`` exceeds ``excess_usd``."""
    if rules is None or not getattr(rules, "read", False):
        return False
    if not contract_size_divides(getattr(rules, "contract_size", None)):
        return False
    if recorded_unit_rule(rules) == WHOLE_UNITS:
        return False
    order_usd = smallest_amount_usd(rules, price, rate=rate)
    return (
        order_usd is not None
        and math.isfinite(excess_usd)
        and excess_usd > 0.0
        and order_usd > excess_usd
    )


def variant_holds_market(
    rules: Any,
    asset_class: str = "",
    venue: str = "",
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> bool:
    """True while ``VARIANTS_BUILT`` holds ``sector_variant``, ``rate_unread`` and ``contract_fits_no_variant`` read False, and Whole Unit sizes ``WHOLE_UNITS``."""
    variant = sector_variant(asset_class, rules, price, excess_usd, rate=rate)
    if not variant_built(variant):
        return False
    if rate_unread(variant_test_cost(rules, price), rate):
        return False
    if contract_fits_no_variant(rules, price, excess_usd, rate=rate):
        return False
    if variant != VARIANT_WHOLE_UNIT:
        return True
    return market_unit_rule(rules, asset_class, venue) == WHOLE_UNITS


def variant_refuses_sale(
    rules: Any,
    asset_class: str = "",
    venue: str = "",
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    *,
    rate: QuoteRate,
) -> bool:
    """True while a sale out of one market refuses as a buy into it refuses:
    ``variant_holds_market`` denies the market and ``market_permits_close``
    denies the mechanic, the pair ``BotContainer.guarded_place_order`` reads for
    a sell.
    """
    held = variant_holds_market(rules, asset_class, venue, price, excess_usd, rate=rate)
    return not held and not market_permits_close(rules, price, excess_usd, rate=rate)


def untradeable_reason(
    rules: Any,
    price: Optional[float] = None,
    excess_usd: float = REFERENCE_SCRUM_EXCESS_USD,
    asset_class: str = "",
    venue: str = "",
    *,
    rate: QuoteRate,
) -> str:
    """Why ``variant_holds_market`` refuses one market, in its order of tests, empty while it holds the market."""
    variant = sector_variant(asset_class, rules, price, excess_usd, rate=rate)
    if variant_holds_market(rules, asset_class, venue, price, excess_usd, rate=rate):
        return ""
    if not variant_built(variant):
        return UNTRADEABLE_REASON_FORMAT.format(
            variant=variant,
            market=SECTOR_MARKET_FORMAT.format(sector=str(asset_class or "")),
        )
    tested = variant_test_cost(rules, price)
    if rate_unread(tested, rate):
        return NO_QUOTE_RATE_FORMAT.format(
            units=smallest_amount_units(rules),
            cost=tested,
            quote=rate.quote,
            pair=rate_symbol(rate.quote),
            excess=excess_usd,
        )
    if contract_fits_no_variant(rules, price, excess_usd, rate=rate):
        return CONTRACT_FITS_NO_VARIANT_FORMAT.format(
            units=smallest_amount_units(rules),
            cost=smallest_amount_usd(rules, price, rate=rate),
            excess=excess_usd,
            step=(
                CONTRACT_STEP_IN_PARTS
                if recorded_unit_rule(rules) == FRACTIONAL_UNITS
                else CONTRACT_STEP_UNPUBLISHED
            ),
        )
    return WHOLE_UNIT_STEP_IS_A_FRACTION


#: Why a product's own permission set refuses an order: it names no shape at all
#: for that side, so no count and no cash amount may be sent.
NO_PERMITTED_SHAPE_FORMAT = (
    "the venue's own permission set for this product names no {side} size "
    "shape, so no whole unit, no fraction and no cash amount may be named"
)

#: Why a product's session refuses every shape its permission set permits.
SESSION_REFUSES_SHAPES_FORMAT = (
    "the venue permits {allowed} on a {side} of this product, and its "
    "{session} session takes a whole unit alone at this hour, so no shape is "
    "left to name"
)

#: Why a product permitting a cash amount alone is not sized: the bot names a
#: unit count and ``VARIANT_CASH_AMOUNT`` has no caller.
# OVERTAKEN, the comment above: ``VARIANT_CASH_AMOUNT`` is gone, because a cash
# amount is a venue order-formatting difference and not a sector, so no variant
# is named here and every ``VARIANTS_BUILT`` name sizes a unit count.
CASH_SHAPE_ONLY_FORMAT = (
    "the venue permits a {shape} alone on a {side} of this product, and every "
    "built variant sizes a unit count rather than a cash amount in the quote "
    "currency"
)


def size_shape_refusal(recorded: Any, side: Any, moment_s: Any = None) -> str:
    """Why ``recorded`` refuses an order of ``side`` at ``moment_s`` on its own
    permitted shape, through one of three formats naming the permission set.

    Empty where the record publishes no set and empty where the shape
    ``permitted_order_shape`` leaves names a unit count.
    """
    if not permits_size_shapes(recorded):
        return ""
    allowed = permitted_size_shapes(recorded, side) or frozenset()
    shape = permitted_order_shape(recorded, side, moment_s)
    if shape is None:
        if not allowed:
            return NO_PERMITTED_SHAPE_FORMAT.format(side=side)
        return SESSION_REFUSES_SHAPES_FORMAT.format(
            allowed=shapes_named(allowed),
            side=side,
            session=getattr(recorded, "session", None),
        )
    if shape_unit_rule(shape) is not None:
        return ""
    return CASH_SHAPE_ONLY_FORMAT.format(shape=shape, side=side)


#: The clearing venues each venue's own order path reaches, keyed by venue id and
#: spelled as the venue publishes the word. A venue with no row here publishes no
#: clearing venue, so nothing is compared and nothing is refused.
#:
#: coinbase publishes ``product_venue`` on every market record it serves and it
#: holds four words. The venue's own ``trading_disabled`` flag separates them:
#:
#: ``CBE``  925 spot rows, 917 tradable, 8 the venue halted
#: ``CCM``  1000 equity rows, 1000 tradable, 972 of them buy-enabled
#: ``FCM``  100 dated contracts, 100 tradable, 46 of them ``view_only``
#: ``INTX`` 131 perpetuals, 0 tradable
#:
#: The three words below are the ones carrying a tradable row. INTX is Coinbase
#: International Exchange, which serves orders on its own service and not on the
#: ``POST /orders`` endpoint ``place_order`` calls. The 8 halted CBE rows are a
#: per-product state, which ``is_listed_market`` already drops.
#:
#: kraken publishes ``execution_venue`` on all 1461 of its market records and it
#: holds one word, ``international``, so the venue names its clearing house and
#: separates no row.
CITED_VENUE_CLEARING_REACH: dict[str, frozenset] = {
    "coinbase": frozenset({"CBE", "CCM", "FCM"}),
    "kraken": frozenset({"international"}),
}

#: Why the clearing venue a product publishes refuses an order: the venue clears
#: it somewhere this platform's order path does not reach, so the order cannot
#: fill however it is sized.
CLEARING_REFUSED_FORMAT = (
    "the venue clears this product on {clearing}, and this platform's order "
    "path reaches {reached} alone on {venue}, so an order on it cannot fill"
)

#: Why the venue's own view-only mark refuses an order: the venue publishes the
#: product for reading alone, so no order on it can fill however it is sized.
#: The clearing venue is a separate fact and 46 of coinbase's 100 dated
#: contracts carry this mark while clearing on a word the order path reaches.
VIEW_ONLY_REFUSED_FORMAT = (
    "the venue marks this product view only on {venue}, so it publishes it for "
    "reading alone and an order on it cannot fill"
)


def venue_clearing_reach(venue: Any) -> Optional[frozenset]:
    """The clearing venues ``CITED_VENUE_CLEARING_REACH`` cites for ``venue``, or
    None where it cites none."""
    return CITED_VENUE_CLEARING_REACH.get(str(venue or ""))


def clearing_reach_named(reach: Any) -> str:
    """``reach`` as one phrase in alphabetical order, empty for a set naming
    nothing."""
    held = reach or frozenset()
    return ", ".join(sorted(str(one) for one in held))


def clearing_venue_reached(recorded: Any, venue: Any) -> bool:
    """Whether ``venue``'s order path reaches the clearing venue ``recorded``
    publishes, folding case on the comparison.

    True where ``recorded`` publishes no clearing venue and True where
    ``venue_clearing_reach`` cites none for ``venue``.
    """
    clearing = getattr(recorded, "clearing_venue", None)
    if type(clearing) is not str or not clearing.strip():
        return True
    reach = venue_clearing_reach(venue)
    if not reach:
        return True
    return clearing.strip().casefold() in {str(one).casefold() for one in reach}


def view_only_marked(recorded: Any) -> bool:
    """Whether ``recorded`` carries the venue's own view-only mark, True only
    for the venue's own True.

    A ``recorded`` publishing no mark carries None, which ``view_only_marked``
    reads False.
    """
    return getattr(recorded, "view_only", None) is True


def view_only_refusal(recorded: Any, venue: Any) -> str:
    """Why the view-only mark ``recorded`` carries refuses an order on
    ``venue``, through ``VIEW_ONLY_REFUSED_FORMAT`` and empty where
    ``view_only_marked`` answers False."""
    if not view_only_marked(recorded):
        return ""
    return VIEW_ONLY_REFUSED_FORMAT.format(venue=str(venue or ""))


def clearing_refusal(recorded: Any, venue: Any) -> str:
    """Why the venue's own product record refuses an order on ``venue``, with
    ``CLEARING_REFUSED_FORMAT`` answering first wherever
    ``clearing_venue_reached`` answers False and ``view_only_refusal``
    answering second.

    ``BotContainer.guarded_place_order`` raises it before an order is composed
    and ``bot_wizard_surface.market_reason`` draws it on the page that offers
    the market.
    """
    if not clearing_venue_reached(recorded, venue):
        return CLEARING_REFUSED_FORMAT.format(
            clearing=str(getattr(recorded, "clearing_venue", "")).strip(),
            reached=clearing_reach_named(venue_clearing_reach(venue)),
            venue=str(venue or ""),
        )
    return view_only_refusal(recorded, venue)


def sized_units(units: float, rule: str) -> float:
    """``units`` under ``rule``: unchanged when fractional, floored to a whole
    number when whole, with a count within ``WHOLE_UNIT_GRAIN`` of a whole
    number read as that number."""
    if rule == FRACTIONAL_UNITS:
        return units
    if rule == WHOLE_UNITS:
        return float(math.floor(units + WHOLE_UNIT_GRAIN))
    raise ValueError(f"unit rule {rule!r} is not one of {UNIT_RULES}")


def scrum_units(delta_usd: float, price: float, rule: str) -> float:
    """The units ``delta_usd`` buys at ``price``, sized under ``rule``."""
    return sized_units(abs(delta_usd) / price, rule)


#: Units a sale may pass ``units_above_target`` by and still read as inside it.
SALE_ROOM_TOLERANCE_UNITS = 1e-9

#: The ``origin`` of a Stack Tranche a buy opened: a fold's ladder or its distribution set.
FOLD_STACK_ORIGINS = ("fold", "dist")

#: The bookers of an open sale ``sales_past_target`` walks at each read.
TARGET_HELD_SALE_BOOKERS = (
    "_book_scrum_fill",
    "_book_dist_fill",
    "_book_stack_spend",
    "_book_manual_sale",
)

#: ``OrderWatch.refusal`` for a sale the order door refuses past ``units_above_target``.
BELOW_TARGET_SALE = "the sale would take the held units below the Target"

#: Why a Manual Fire sale sends nothing; its log line, REFUSED line and Fire tooltip name it.
NO_UNITS_ABOVE_TARGET = (
    "no units stand above the Target past the open sales this bot sent"
)
UNDER_VENUE_MINIMUM = "the units above the Target sit under the venue's minimum order"

#: The reason a sale's venue cancel was sent with, kept on its record until the venue closes it.
CANCEL_SENT_KEY = "cancel_sent"

#: An open order record's mark once a read finds the price in its side's BB Tolerance zone.
ZONE_SEEN_KEY = "zone_seen"

#: An open order record's ``zone_cancel_wait`` text while its cancel waits.
CANCEL_WAIT_KEY = "cancel_waits"

#: Why a bot cancels an open order that stood in its side's zone once the price leaves it.
ZONE_LEFT_CANCEL = "price left the BB Tolerance zone on its side"

#: Why a cancel waits while the read price stands in the order's side's zone.
ZONE_HOLDS_CANCEL = "price still stands in the BB Tolerance zone on its side"

#: Why a cancel waits while no band is read.
ZONE_UNREAD = "no band is read, so nothing shows the price has left its zone"

#: What a Fold Tranche's Fire refused short of its rebuy price says last.
TRANCHE_REACH_PRESS_AGAIN = (
    "Nothing is sent, so press it again once the price reaches it"
)


def zone_cancel_wait(in_zone: Optional[bool]) -> str:
    """``ZONE_HOLDS_CANCEL`` while ``in_zone`` is True, ``ZONE_UNREAD`` while it is None, else empty."""
    if in_zone is None:
        return ZONE_UNREAD
    return ZONE_HOLDS_CANCEL if in_zone else ""


def units_above_target(
    held_units: float, target_usd: float, price: float, quote_to_usd: float = 1.0
) -> float:
    """``held_units`` less ``target_usd`` priced at ``price`` and ``quote_to_usd``, never below 0."""
    unit_usd = price * quote_to_usd
    if not (math.isfinite(unit_usd) and unit_usd > 0.0):
        return 0.0
    if not (math.isfinite(held_units) and math.isfinite(target_usd)):
        return 0.0
    return max(0.0, held_units - target_usd / unit_usd)


def units_below_target(
    held_units: float, target_usd: float, price: float, quote_to_usd: float = 1.0
) -> float:
    """``target_usd`` priced at ``price`` and ``quote_to_usd`` less ``held_units``, never below 0; the mirror of ``units_above_target``."""
    unit_usd = price * quote_to_usd
    if not (math.isfinite(unit_usd) and unit_usd > 0.0):
        return 0.0
    if not (math.isfinite(held_units) and math.isfinite(target_usd)):
        return 0.0
    return max(0.0, target_usd / unit_usd - held_units)


@dataclass(frozen=True)
class RestingSale:
    """One sale's ``price``, the ``units`` it can still sell, and the ``record`` it stands for."""

    price: float
    units: float
    record: Any = None


def sales_within_target(
    sales: Sequence[RestingSale],
    held_units: float,
    target_usd: float,
    quote_to_usd: float = 1.0,
    trim: bool = False,
) -> list[float]:
    """The units of each of ``sales`` that ``units_above_target`` admits, lowest ``price`` first, after those admitted under it; whole or none unless ``trim``."""
    admitted = [0.0] * len(sales)
    taken = 0.0
    for index in sorted(range(len(sales)), key=lambda one: sales[one].price):
        sale = sales[index]
        room = units_above_target(
            held_units - taken, target_usd, sale.price, quote_to_usd
        )
        if sale.units <= room + SALE_ROOM_TOLERANCE_UNITS:
            admitted[index] = sale.units
        elif trim:
            admitted[index] = room
        taken += admitted[index]
    return admitted


def sales_past_target(
    sales: Sequence[RestingSale],
    held_units: float,
    target_usd: float,
    quote_to_usd: float = 1.0,
) -> list[RestingSale]:
    """Each of ``sales`` whose whole ``units`` ``sales_within_target`` does not admit."""
    admitted = sales_within_target(sales, held_units, target_usd, quote_to_usd)
    return [sale for sale, units in zip(sales, admitted) if units < sale.units]


def growth_within_target(
    sales: Sequence[RestingSale],
    price: float,
    held_units: float,
    target_usd: float,
    quote_to_usd: float = 1.0,
) -> float:
    """The most units a new sale at ``price`` may hold while ``sales_within_target`` admits it and every sale of ``sales`` it admits now, never below 0."""
    admitted = sales_within_target(sales, held_units, target_usd, quote_to_usd)
    room_units = math.inf
    taken = 0.0
    passed = False
    for index in sorted(range(len(sales)), key=lambda one: sales[one].price):
        sale = sales[index]
        if not passed and sale.price > price:
            room_units = units_above_target(
                held_units - taken, target_usd, price, quote_to_usd
            )
            passed = True
        if passed and admitted[index] > 0.0:
            above = units_above_target(
                held_units - taken, target_usd, sale.price, quote_to_usd
            )
            room_units = min(room_units, above - sale.units)
        taken += admitted[index]
    if not passed:
        room_units = units_above_target(
            held_units - taken, target_usd, price, quote_to_usd
        )
    return max(0.0, room_units)


def rung_floor_units(rules: Any, price: float) -> Optional[float]:
    """``smallest_amount_units`` raised to ``min_cost`` at ``price``, ceiled onto the base-unit step; None while no amount is published."""
    smallest = smallest_amount_units(rules)
    cost = rules.min_cost
    if smallest is None or cost is None or not math.isfinite(cost) or cost <= 0.0:
        return smallest
    if not math.isfinite(price) or price <= 0.0:
        return smallest
    cost_floor_units = Decimal(repr(float(cost))) / Decimal(repr(float(price)))
    increment = rules.amount_increment
    if increment is not None and math.isfinite(increment) and increment > 0.0:
        stepped = units_for_contracts(float(increment), rules.contract_size)
        step = Decimal(repr(float(stepped)))
        steps = (cost_floor_units / step).to_integral_value(rounding=ROUND_CEILING)
        cost_floor_units = steps * step
    return max(smallest, float(cost_floor_units))


#: Which rule sized an order's amount: the market's own recorded rules, the
#: ``CITED_UNIT_RULES`` row for its class and venue, or neither.
RULE_SOURCE_RECORDED = "recorded venue rules"
RULE_SOURCE_CITED = "cited unit rule"
RULE_SOURCE_NONE = "no rule"

#: Why a sized order fills nothing: its dollars buy under one whole unit, the
#: amount steps under the venue's published minimum, or no rule sized it.
BELOW_ONE_UNIT = "below one unit"
BELOW_MINIMUM_AMOUNT = "below the venue's minimum size"
NO_SIZE_RULE = "no size rule for the pair"


@dataclass(frozen=True)
class SizedOrder:
    """The amount an order may name, the ``RULE_SOURCE`` that sized it, and the
    refusal reason while ``units`` is zero."""

    units: float
    source: str
    refusal: str = ""


def booked_price(rules: Any, price: Any) -> float:
    """``price`` moved to the venue's own ``price_increment`` through
    ``MarketRules.price_on_tick``, and ``price`` unchanged where the venue
    published no tick.

    Live, the Simulator and the Paper Trader each resolve an order's price
    through this, so one market's order is priced the same on all three.
    """
    try:
        held = float(price)
    except (TypeError, ValueError):
        return price
    if not math.isfinite(held) or held <= 0.0:
        return held
    reader = getattr(rules, "price_on_tick", None)
    if reader is None:
        return held
    stepped = reader(held)
    if stepped is None or not math.isfinite(stepped) or stepped <= 0.0:
        return held
    return float(stepped)


def rule_published(value: Any) -> bool:
    """True while ``value`` is a finite number the venue published, False for
    the None an unpublished rule carries."""
    if value is None:
        return False
    try:
        return math.isfinite(float(value))
    except (TypeError, ValueError):
        return False


def amount_on_increment(units: float, increment: Optional[float]) -> float:
    """``units`` floored onto ``increment`` in exact decimal steps.

    ``units`` is answered unchanged where ``increment`` is no positive finite
    step, and zero where ``units`` is not a positive finite amount.
    """
    if not math.isfinite(units) or units <= 0.0:
        return 0.0
    if not rule_published(increment) or float(increment or 0.0) <= 0.0:
        return units
    try:
        step = Decimal(repr(float(increment or 0.0)))
        steps = (Decimal(repr(units)) / step).to_integral_value(rounding=ROUND_FLOOR)
        return float(steps * step)
    except (ArithmeticError, InvalidOperation, TypeError, ValueError):
        return units


def grained_units(units: float, increment: Optional[float]) -> float:
    """``units`` with ``WHOLE_UNIT_GRAIN`` added where ``increment`` steps in
    whole units, and unchanged on every smaller or unpublished step.

    ``sized_units`` reads a count within ``WHOLE_UNIT_GRAIN`` of a whole number
    as that number, and this answers ``amount_on_increment`` the same count.
    """
    if type(units) not in (int, float):
        return units
    if not math.isfinite(float(units)):
        return units
    if not rule_published(increment) or float(increment or 0.0) < 1.0:
        return units
    return float(units) + WHOLE_UNIT_GRAIN


def whole_unit_over_fractional_step(rule: Any, increment: Optional[float]) -> bool:
    """True while ``rule`` reads ``WHOLE_UNITS`` and ``increment`` is a
    published step below one unit.

    The step a market publishes is the step its fractional order carries, so
    ``WHOLE_UNITS`` overrides it rather than flooring onto it.
    """
    if str(rule) != WHOLE_UNITS:
        return False
    if not rule_published(increment):
        return False
    return float(increment or 0.0) > 0.0 and float(increment or 0.0) < 1.0


def recorded_size_rules(rules: Any) -> bool:
    """True while ``rules`` was read and published a size step or a minimum
    amount, the two figures ``sized_order`` sizes and refuses by."""
    if rules is None or not getattr(rules, "read", False):
        return False
    if rule_published(getattr(rules, "amount_increment", None)):
        return True
    return rule_published(getattr(rules, "min_amount", None))


#: Why an order's amount is a contract count, naming the units one contract
#: stands for beside the two counts.
CONTRACT_COUNT_FORMAT = (
    "One contract stands for {size} units, so {units:.10f} units name "
    "{contracts:.10f} contracts."
)


def contract_size_divides(contract_size: Any) -> bool:
    """True while ``contract_size`` is a published positive finite count of base
    units.

    False for the None an unpublished contract size carries and for a published
    zero, which ``contracts_for_units`` cannot divide by.
    """
    if not rule_published(contract_size):
        return False
    return float(contract_size or 0.0) > 0.0


def contracts_for_units(units: float, contract_size: Optional[float]) -> float:
    """``units`` as the contract count the venue's size field carries.

    A contract standing for ``contract_size`` base units takes ``units`` divided
    by it, and ``units`` is answered unchanged where ``contract_size_divides``
    reads False or one contract stands for one unit.
    """
    if type(units) not in (int, float):
        return units
    try:
        held = float(units)
    except (OverflowError, TypeError, ValueError):
        return units
    if not math.isfinite(held) or not contract_size_divides(contract_size):
        return units
    size = float(contract_size or 0.0)
    if size == 1.0:
        return units
    try:
        return float(Decimal(repr(held)) / Decimal(repr(size)))
    except (ArithmeticError, InvalidOperation, TypeError, ValueError):
        return units


def units_for_contracts(contracts: float, contract_size: Optional[float]) -> float:
    """``contracts`` as the base units they stand for, the inverse of
    ``contracts_for_units``.

    ``contracts`` is answered unchanged where ``contract_size_divides`` reads
    False or one contract stands for one unit.
    """
    if type(contracts) not in (int, float):
        return contracts
    try:
        held = float(contracts)
    except (OverflowError, TypeError, ValueError):
        return contracts
    if not math.isfinite(held) or not contract_size_divides(contract_size):
        return contracts
    size = float(contract_size or 0.0)
    if size == 1.0:
        return contracts
    try:
        return float(Decimal(repr(held)) * Decimal(repr(size)))
    except (ArithmeticError, InvalidOperation, TypeError, ValueError):
        return contracts


def contract_count_note(units: float, contract_size: Optional[float]) -> str:
    """Why an order's amount is a contract count, through
    ``CONTRACT_COUNT_FORMAT``.

    Empty where ``contracts_for_units`` answers ``units`` unchanged.
    """
    counted = contracts_for_units(units, contract_size)
    if counted == units:
        return ""
    return CONTRACT_COUNT_FORMAT.format(
        size=contract_size, units=float(units), contracts=float(counted)
    )


# OVERTAKEN in sized_order's docstring below: "A market the venue published a
# ``min_amount`` for and no step is sized by ``rule`` instead."
# ``whole_unit_over_fractional_step`` sizes a ``WHOLE_UNITS`` market by ``rule``
# as well, over a published step below one unit, and measures the whole count
# against ``min_amount`` again.
def sized_order(units: float, rule: Optional[str], rules: Any = None) -> SizedOrder:
    """``units`` sized to the market's own recorded rules where it has them, and
    to ``rule`` from ``CITED_UNIT_RULES`` where it has none.

    A recorded ``amount_increment`` floors the amount through
    ``amount_increment`` and a recorded ``min_amount`` refuses it through
    ``MarketRules.steps_below_minimum``; a pair with neither a recorded rule nor
    a cited one answers ``NO_SIZE_RULE`` and zero units.

    OVERTAKEN: "A recorded ``amount_increment`` floors the amount through
    ``amount_increment``."
    A market the venue published a ``min_amount`` for and no step is sized by
    ``rule`` instead, so a ``WHOLE_UNITS`` sector still reaches a whole amount.

    OVERTAKEN: "a recorded ``min_amount`` refuses it through
    ``MarketRules.steps_below_minimum``."
    ``grained_units`` answers the count both ``MarketRules.steps_below_minimum``
    and ``amount_on_increment`` read, and a step ``sized_units`` floored is
    measured against ``min_amount`` again.
    """
    if recorded_size_rules(rules):
        held = grained_units(units, getattr(rules, "amount_increment", None))
        if rules.steps_below_minimum(held):
            return SizedOrder(0.0, RULE_SOURCE_RECORDED, BELOW_MINIMUM_AMOUNT)
        if whole_unit_over_fractional_step(rule, rules.amount_increment):
            whole = sized_units(held, WHOLE_UNITS)
            if whole <= 0.0:
                return SizedOrder(0.0, RULE_SOURCE_RECORDED, BELOW_ONE_UNIT)
            if rules.steps_below_minimum(whole):
                return SizedOrder(0.0, RULE_SOURCE_RECORDED, BELOW_MINIMUM_AMOUNT)
            return SizedOrder(whole, RULE_SOURCE_RECORDED)
        stepped = amount_on_increment(held, rules.amount_increment)
        if not rule_published(getattr(rules, "amount_increment", None)):
            if rule in UNIT_RULES:
                stepped = sized_units(stepped, str(rule))
                if rules.steps_below_minimum(stepped):
                    return SizedOrder(0.0, RULE_SOURCE_RECORDED, BELOW_MINIMUM_AMOUNT)
        if stepped <= 0.0:
            return SizedOrder(0.0, RULE_SOURCE_RECORDED, BELOW_ONE_UNIT)
        return SizedOrder(stepped, RULE_SOURCE_RECORDED)
    if rule in UNIT_RULES:
        cited = sized_units(units, str(rule))
        if cited <= 0.0:
            return SizedOrder(0.0, RULE_SOURCE_CITED, BELOW_ONE_UNIT)
        return SizedOrder(cited, RULE_SOURCE_CITED)
    return SizedOrder(0.0, RULE_SOURCE_NONE, NO_SIZE_RULE)


#: The whole units a position opens at under ``WHOLE_UNITS``. One unit cannot
#: scrum: giving it back closes the position instead of rebalancing it.
WHOLE_UNIT_POSITION_MINIMUM = 2

#: Why a ``WHOLE_UNITS`` market refuses an order that would open a position,
#: naming the units ``opening_position_minimum`` requires.
BELOW_POSITION_MINIMUM_FORMAT = "Whole Unit Scrumming opens at {minimum} units"

#: ``BELOW_POSITION_MINIMUM_FORMAT`` at ``WHOLE_UNIT_POSITION_MINIMUM``, the
#: refusal reason a caller naming no configured minimum carries.
BELOW_POSITION_MINIMUM = BELOW_POSITION_MINIMUM_FORMAT.format(
    minimum=WHOLE_UNIT_POSITION_MINIMUM
)

#: What ``position_minimum_refusal`` names: the market, the units the order
#: carries, one unit's price, and what the minimum costs.
POSITION_MINIMUM_FORMAT = (
    "{symbol}: {reason} and this order carries {units:g}. One unit prices at "
    "${price:,.8f}, so {minimum} units cost ${needed:,.4f}."
)


def opening_position_minimum(configured: Any = None) -> int:
    """The whole units an opening order carries on a ``WHOLE_UNITS`` market:
    ``configured`` where it raises ``WHOLE_UNIT_POSITION_MINIMUM``, and that
    constant otherwise.

    ``WHOLE_UNIT_POSITION_MINIMUM`` is a floor ``configured`` cannot lower.
    """
    if type(configured) not in (int, float):
        return WHOLE_UNIT_POSITION_MINIMUM
    try:
        held = float(configured)
    except (OverflowError, TypeError, ValueError):
        return WHOLE_UNIT_POSITION_MINIMUM
    if not math.isfinite(held):
        return WHOLE_UNIT_POSITION_MINIMUM
    return max(WHOLE_UNIT_POSITION_MINIMUM, int(held))


def position_minimum_reason(configured: Any = None) -> str:
    """Why a ``WHOLE_UNITS`` market refuses an opening order, through
    ``BELOW_POSITION_MINIMUM_FORMAT`` at ``opening_position_minimum``."""
    return BELOW_POSITION_MINIMUM_FORMAT.format(
        minimum=opening_position_minimum(configured)
    )


def whole_unit_position_usd(price: Any, configured: Any = None) -> Optional[float]:
    """What opening a position costs under ``WHOLE_UNITS``:
    ``opening_position_minimum`` units at ``price``.

    None where ``price`` is not a positive finite number, the same unknown
    ``smallest_order_usd`` answers for an unknown price.
    """
    if type(price) not in (int, float):
        return None
    held = float(price)
    if not math.isfinite(held) or held <= 0.0:
        return None
    return float(opening_position_minimum(configured)) * held


def opens_below_position_minimum(
    units: Any, rule: Any, position_usd: Any, configured: Any = None
) -> bool:
    """True while an order of ``units`` under ``rule`` opens a position holding
    fewer than ``opening_position_minimum`` units.

    False for every rule but ``WHOLE_UNITS``, and false while ``position_usd``
    reads a position already open.
    """
    if str(rule) != WHOLE_UNITS:
        return False
    if type(position_usd) in (int, float):
        held = float(position_usd)
        if math.isfinite(held) and held > 0.0:
            return False
    if type(units) not in (int, float):
        return True
    try:
        carried = float(units)
    except (OverflowError, TypeError, ValueError):
        return True
    if not math.isfinite(carried):
        return True
    return carried + WHOLE_UNIT_GRAIN < float(opening_position_minimum(configured))


def position_minimum_refusal(
    symbol: Any,
    units: Any,
    price: Any,
    rule: Any,
    position_usd: Any,
    configured: Any = None,
) -> str:
    """Why a ``WHOLE_UNITS`` market refuses an opening order, through
    ``POSITION_MINIMUM_FORMAT`` and naming ``symbol`` and ``price``.

    Empty while ``opens_below_position_minimum`` reads False.
    """
    if not opens_below_position_minimum(units, rule, position_usd, configured):
        return ""
    needed = whole_unit_position_usd(price, configured)
    shown_price = float(price) if needed is not None else 0.0
    try:
        shown_units = float(units) if type(units) in (int, float) else 0.0
    except (OverflowError, TypeError, ValueError):
        shown_units = 0.0
    return POSITION_MINIMUM_FORMAT.format(
        symbol=symbol,
        units=shown_units,
        reason=position_minimum_reason(configured),
        price=shown_price,
        minimum=opening_position_minimum(configured),
        needed=needed if needed is not None else 0.0,
    )


def sale_proceeds_usd(gross_usd: float, fee_usd: float) -> float:
    """``gross_usd`` less ``fee_usd``, what a settled sell leaves the bot."""
    return gross_usd - fee_usd


def estimated_fee_usd(notional_usd: float, fee_pct: float) -> float:
    """``fee_pct`` of ``notional_usd``, the fee a run with no venue books; Live
    reads the venue's reported fee and never calls this."""
    return abs(notional_usd) * fee_pct / 100.0


def tranche_sale_rate(record: dict) -> float:
    """The dollars-per-unit rate a tranche's ``usd`` sold at: its saved ``blend_rate``, else its ``ref``, else 0.0."""
    blended = float(record.get("blend_rate", 0) or 0)
    if blended > 0:
        return blended
    return float(record.get("ref", 0) or 0)


def units_at_scrum(record: dict) -> float:
    """The ``units`` the scrum behind ``record`` sold, 0.0 where that figure is
    not a positive finite number."""
    units = as_finite_float(record.get("units", 0.0))
    if units is None or units <= 0.0:
        return 0.0
    return units


def sale_surplus_usd(
    proceeds_usd: float,
    sold_units: float,
    restore_price: float,
    buy_fee_pct: Optional[float],
) -> float:
    """``gain_after_fees_usd`` of ``proceeds_usd`` once ``sold_units`` are bought
    back at ``restore_price`` with ``buy_fee_pct``, 0.0 where a figure is unreadable."""
    proceeds = as_finite_float(proceeds_usd)
    units = as_finite_float(sold_units)
    price = as_finite_float(restore_price)
    if proceeds is None or units is None or price is None:
        return 0.0
    if units <= 0.0 or price <= 0.0:
        return 0.0
    return gain_after_fees_usd(proceeds, units, price, buy_fee_pct)


def rezero_price(sale_price: float, distance: DistanceSettings) -> float:
    """``fold_rebuy_price`` of ``sale_price`` at ``distance.rezero_pct``, the price that re-zeros a sale's units."""
    return fold_rebuy_price(sale_price, distance.rezero_pct())


def sale_profit_usd(
    proceeds_usd: float,
    sold_units: float,
    sale_price: float,
    distance: DistanceSettings,
) -> float:
    """The Profit every engine's wires share: ``gain_after_fees_usd`` of ``proceeds_usd`` past ``sold_units`` at ``rezero_price``, else 0.0."""
    proceeds = as_finite_float(proceeds_usd)
    units = as_finite_float(sold_units)
    price = as_finite_float(sale_price)
    if proceeds is None or units is None or price is None:
        return 0.0
    if units <= 0.0 or price <= 0.0:
        return 0.0
    return gain_after_fees_usd(
        proceeds, units, rezero_price(price, distance), distance.fee_pct
    )


INTERVAL_SALE_PRICE = 1.0
"""The price ``interval_sale_profit_usd`` sells at; ``sale_profit_usd`` answers the same Profit at every price."""


def interval_sale_profit_usd(
    target_balance: float, distance: DistanceSettings
) -> float:
    """``sale_profit_usd`` of a ``scrumming_interval_usd`` sale after ``estimated_fee_usd``; the Bot Swarm settings tab reads each wire's share."""
    interval = scrumming_interval_usd(target_balance, distance.interval_pct)
    proceeds = sale_proceeds_usd(
        interval, estimated_fee_usd(interval, distance.fee_pct)
    )
    return sale_profit_usd(
        proceeds, interval / INTERVAL_SALE_PRICE, INTERVAL_SALE_PRICE, distance
    )


WIRE_SHARE_KEY = "wire_share_pct"
"""The ``routed_share_pct`` of the sale behind a record, which ``fold_tranche_records`` writes."""


def routed_share_pct(proceeds_usd: float, routed_usd: float) -> float:
    """``routed_usd`` as a percent of ``proceeds_usd`` through ``clamped_wire_pct``,
    ``WIRE_ABSENT_PCT`` where ``proceeds_usd`` is no positive finite figure."""
    proceeds = as_finite_float(proceeds_usd)
    routed = as_finite_float(routed_usd)
    if proceeds is None or routed is None or proceeds <= 0.0:
        return WIRE_ABSENT_PCT
    return clamped_wire_pct(100.0 * routed / proceeds)


def recorded_wire_share_pct(record: dict) -> float:
    """``record``'s ``WIRE_SHARE_KEY`` through ``clamped_wire_pct``,
    ``WIRE_ABSENT_PCT`` where it holds no finite figure."""
    held = as_finite_float(record.get(WIRE_SHARE_KEY, WIRE_ABSENT_PCT))
    if held is None:
        return WIRE_ABSENT_PCT
    return clamped_wire_pct(held)


def tranche_wire_share_pct(record: dict, fee_pct: Optional[float]) -> float:
    """The percent of ``units`` times ``ref`` after ``fee_pct`` that
    ``tranche_sale_usd`` does not hold, ``WIRE_ABSENT_PCT`` inside
    ``units_dust_at`` of that figure or where a figure is unreadable."""
    units = as_finite_float(record.get("units", 0.0))
    ref = as_finite_float(record.get("ref", 0.0))
    fee = as_finite_float(fee_pct)
    if units is None or ref is None or fee is None or units <= 0.0 or ref <= 0.0:
        return WIRE_ABSENT_PCT
    produced = units * ref * (1.0 - fee / 100.0)
    if produced <= 0.0:
        return WIRE_ABSENT_PCT
    short = produced - tranche_sale_usd(record)
    if short <= units_dust_at(produced):
        return WIRE_ABSENT_PCT
    return clamped_wire_pct(100.0 * short / produced)


def rate_after_wire(ref: float, wire_share_pct: float) -> float:
    """``ref`` less ``clamped_wire_pct`` of ``wire_share_pct``: the sale price a
    record's own dollars stand for."""
    return float(ref) * (1.0 - clamped_wire_pct(wire_share_pct) / 100.0)


def tranche_restore_price(record: dict) -> Optional[float]:
    """The price at which ``tranche_sale_usd`` of ``record`` buys back its
    ``units_at_scrum``, None where it holds no units or no readable ``usd``."""
    units = units_at_scrum(record)
    if units <= 0.0 or as_finite_float(record.get("usd", 0.0)) is None:
        return None
    return max(0.0, tranche_sale_usd(record)) / units


def tranche_rebuy_price(
    record: dict, distance: DistanceSettings, band: Any = None
) -> float:
    """``fold_rebuy_price`` of ``record``'s ``ref`` at ``distance.distance_at_band``
    of ``band``, held down to ``tranche_restore_price`` where that sits lower."""
    floor = fold_rebuy_price(
        float(record.get("ref", 0)), distance.distance_at_band(band)
    )
    restore = tranche_restore_price(record)
    if restore is None or not math.isfinite(floor):
        return floor
    return min(floor, restore)


def tranche_short_at_fill(
    record: dict, distance: DistanceSettings, fill_price: float
) -> bool:
    """True where ``tranche_restore_price`` holds ``record`` under its normal floor and
    ``fill_price`` sits past it, so its dollars would not buy back its units."""
    restore = tranche_restore_price(record)
    if restore is None:
        return False
    floor = rezero_price(float(record.get("ref", 0)), distance)
    return restore < floor and fill_price > restore


def eligible_fold_tranches(
    tranches: list, ticker_last: float, distance: DistanceSettings, band: Any = None
) -> list:
    """The tranches in ``tranches`` whose ``tranche_rebuy_price`` at ``distance``
    and ``band`` is at or above ``ticker_last``."""
    return [
        t for t in tranches if ticker_last <= tranche_rebuy_price(t, distance, band)
    ]


def restore_cost_usd(units: float, price: float, buy_fee_pct: float) -> float:
    """``units`` at ``price`` plus ``buy_fee_pct``: the dollars ``gain_after_fees_usd`` buys ``units`` back with."""
    return priced_usd(units, price) * (1.0 + buy_fee_pct / 100.0)


def gain_after_fees_usd(
    dollars_usd: float, units: float, price: float, buy_fee_pct: Optional[float]
) -> float:
    """``dollars_usd`` less ``units`` at ``price`` plus ``buy_fee_pct``, never below
    zero, and 0.0 where ``buy_fee_pct`` is unreadable."""
    fee = as_finite_float(buy_fee_pct)
    if fee is None:
        return 0.0
    return max(0.0, dollars_usd - restore_cost_usd(units, price, fee))


def units_bought_after_fee(
    dollars_usd: float, price: float, buy_fee_pct: float, quote_to_usd: float = 1.0
) -> float:
    """The units ``dollars_usd`` buys at ``price`` and ``quote_to_usd`` with ``buy_fee_pct`` on top, as ``gain_after_fees_usd`` prices them."""
    unit_cost = priced_usd(1.0, price, quote_to_usd) * (1.0 + buy_fee_pct / 100.0)
    return dollars_usd / unit_cost


def discharge_gain_usd(
    record: dict, units: float, price: float, buy_fee_pct: Optional[float]
) -> float:
    """``gain_after_fees_usd`` of ``units`` at ``record``'s ``tranche_restore_price``."""
    restore = tranche_restore_price(record)
    if restore is None:
        return 0.0
    return gain_after_fees_usd(units * restore, units, price, buy_fee_pct)


def fold_gain_usd(
    bought_usd: float, units: float, fill_price: float, buy_fee_pct: Optional[float]
) -> float:
    """``discharge_gain_usd`` of ``units`` restored by ``bought_usd`` at ``fill_price`` and ``buy_fee_pct``."""
    return discharge_gain_usd(
        {"units": units, "usd": bought_usd}, units, fill_price, buy_fee_pct
    )


WIRE_CREDIT_DETAIL_KEY = "wire_credits"
WIRE_CREDIT_ROLLED_KEY = "wire_credits_rolled"

NO_READABLE_FIGURE = "no readable figure"
NO_UNITS = "no units"
NO_DOLLARS = "no dollars"
NO_SALE_PRICE = "no sale price"
NO_LOT_BEHIND_THE_UNITS = "no lot behind its units"
FEWER_DOLLARS_THAN_PRODUCED = "fewer dollars than its sale produced"
MORE_DOLLARS_THAN_PRODUCED = "more dollars than its sale could produce"

FEE_JUDGED_REASONS = (FEWER_DOLLARS_THAN_PRODUCED, MORE_DOLLARS_THAN_PRODUCED)
"""The two ``unproduced_fold_amount`` reasons whose edge is a bot's own Trading
Fee %, where the other five hold at every fee."""


def tranche_wire_usd(record: dict) -> float:
    """The Smart Wire dollars a fold tranche records, ``WIRE_CREDIT_DETAIL_KEY``
    plus ``WIRE_CREDIT_ROLLED_KEY``.

    ``wire_routing._roll_wire_credit_overflow`` moves the oldest detail entries
    into the aggregate, so ``unproduced_fold_amount`` has to read both.
    """
    total = 0.0
    for entry in record.get(WIRE_CREDIT_DETAIL_KEY) or []:
        if isinstance(entry, dict):
            total += as_finite_float(entry.get("usd", 0.0)) or 0.0
    rolled = record.get(WIRE_CREDIT_ROLLED_KEY)
    if isinstance(rolled, dict):
        total += as_finite_float(rolled.get("total_usd", 0.0)) or 0.0
    return total


CYCLE_PROFIT_KEY = "cycle_profit_usd"
"""The dollars of a Fold Tranche's ``usd`` its sale did not produce: its filled parts' profit ``route_filled_parts`` sent back, and each whole unit ``standing_funding`` funded."""

CYCLE_PROFIT_UNITS_KEY = "cycle_profit_units"
"""The units of a Stack Tranche's ``size`` that a later buy's cycle profit added."""

LEFT_BY_KEY = "left_by"
"""The opposing trade that left a tranche unfilled or part filled: its ``order``, ``units``
and ``usd``, and ``closed_by``, the order that grew the tranche."""


def held_cycle_profit(record: dict, key: str = CYCLE_PROFIT_KEY) -> float:
    """``record``'s ``key`` as a finite figure above zero, else 0.0."""
    held = as_finite_float(record.get(key, 0.0))
    return held if held is not None and held > 0.0 else 0.0


def scale_cycle_profit(record: dict, kept: float) -> None:
    """Multiply ``record``'s ``CYCLE_PROFIT_KEY`` by ``kept``, the share of its ``usd`` it keeps."""
    held = held_cycle_profit(record)
    if held > 0.0:
        record[CYCLE_PROFIT_KEY] = held * max(0.0, kept)


def note_left_by(record: dict, order: str, units: float, usd: float) -> None:
    """Write on ``record`` that the trade ``order`` of ``units`` for ``usd`` left it unfilled, adding to an open ``LEFT_BY_KEY`` of that ``order``."""
    held = record.get(LEFT_BY_KEY)
    if (
        isinstance(held, dict)
        and held.get("order") == order
        and held.get("closed_by") is None
    ):
        held["units"] = (as_finite_float(held.get("units")) or 0.0) + float(units)
        held["usd"] = (as_finite_float(held.get("usd")) or 0.0) + float(usd)
        return
    record[LEFT_BY_KEY] = {
        "order": order,
        "units": float(units),
        "usd": float(usd),
        "closed_by": None,
    }


def open_left_by(record: dict, order: str) -> Optional[dict]:
    """``record``'s ``LEFT_BY_KEY`` that a trade of ``order`` grows from: one no order closed, or one ``order`` closed."""
    held = record.get(LEFT_BY_KEY)
    if not isinstance(held, dict):
        return None
    closed_by = held.get("closed_by")
    if closed_by is None or (order and closed_by == order):
        return held
    return None


def tranche_unfilled(record: dict) -> bool:
    """True where an order of ``order_records`` of ``record`` has ``rung_open_units`` left and no ``CANCEL_SENT_KEY``."""
    from ..stack_math import order_records, rung_open_units

    return any(
        rung_open_units(one) > 0.0 and not one.get(CANCEL_SENT_KEY)
        for one in order_records(record)
    )


FILLED_PARTS_KEY = "filled_parts"
"""The parts of a Fold Tranche that folds paid while it stayed queued, each one ``note_filled_part`` writes."""


def note_filled_part(
    record: dict,
    order: str,
    sale_usd: float,
    restored_units: float,
    price: float,
    fee_pct: Optional[float],
    transit: Optional[float],
    moment: float,
) -> None:
    """Add to ``record``'s ``FILLED_PARTS_KEY`` what a fold of ``order`` at ``price`` paid: ``sale_usd``, the units it buys, ``restored_units``."""
    paid = as_finite_float(sale_usd)
    took = as_finite_float(restored_units)
    at = as_finite_float(price)
    if paid is None or took is None or at is None or paid <= 0.0 or at <= 0.0:
        return
    bought = units_bought_after_fee(paid, at, as_finite_float(fee_pct) or 0.0)
    parts = record.get(FILLED_PARTS_KEY)
    if not isinstance(parts, list):
        parts = record[FILLED_PARTS_KEY] = []
    for part in parts:
        if isinstance(part, dict) and part.get("order") == order:
            part["usd"] = (as_finite_float(part.get("usd")) or 0.0) + paid
            part["units"] = (as_finite_float(part.get("units")) or 0.0) + bought
            part["restored"] = (as_finite_float(part.get("restored")) or 0.0) + max(
                0.0, took
            )
            return
    parts.append(
        {
            "order": order,
            "usd": paid,
            "units": bought,
            "restored": max(0.0, took),
            "price": at,
            "transit": as_finite_float(transit),
            "ts": as_finite_float(moment),
        }
    )


@dataclass(frozen=True)
class FilledPartSale:
    """The ``units`` of one ``tranche``'s filled part a sale sold, the ``usd`` and ``profit`` sent back where ``reached``."""

    tranche: dict
    units: float
    usd: float
    profit: float
    fold_price: float
    transit: Optional[float]
    reached: bool


def route_filled_parts(
    tranches: list, sold_units: float, sale_rate: float, price: float
) -> list:
    """Sell ``sold_units`` at ``price`` from ``tranches``' open ``FILLED_PARTS_KEY`` parts, oldest first; a reached ``transit`` sends ``sale_rate`` dollars back."""
    left = as_finite_float(sold_units)
    rate = as_finite_float(sale_rate)
    at = as_finite_float(price)
    if left is None or rate is None or at is None or left <= UNITS_DUST:
        return []
    held = [
        (as_finite_float(part.get("ts")) or 0.0, index, tranche, part)
        for index, tranche in enumerate(tranches)
        if isinstance(tranche, dict) and not is_shadow(tranche)
        for part in (tranche.get(FILLED_PARTS_KEY) or [])
        if isinstance(part, dict)
        and (as_finite_float(part.get("units")) or 0.0) > UNITS_DUST
    ]
    sales: list = []
    for _stamp, _index, tranche, part in sorted(held, key=lambda one: one[:2]):
        if left <= UNITS_DUST:
            break
        part_units = as_finite_float(part.get("units")) or 0.0
        take = min(left, part_units)
        part_share = take / part_units
        part_usd = (as_finite_float(part.get("usd")) or 0.0) * part_share
        restored = (as_finite_float(part.get("restored")) or 0.0) * part_share
        transit = as_finite_float(part.get("transit"))
        reached = transit is not None and 0.0 < transit <= at and rate > 0.0
        usd = take * rate if reached else 0.0
        profit = max(0.0, usd - part_usd)
        if reached:
            tranche["usd"] = (as_finite_float(tranche.get("usd")) or 0.0) + usd
            tranche["units"] = (as_finite_float(tranche.get("units")) or 0.0) + restored
            if profit > 0.0:
                tranche[CYCLE_PROFIT_KEY] = held_cycle_profit(tranche) + profit
        part["units"] = part_units - take
        part["usd"] = (as_finite_float(part.get("usd")) or 0.0) - part_usd
        part["restored"] = (as_finite_float(part.get("restored")) or 0.0) - restored
        left -= take
        sales.append(
            FilledPartSale(
                tranche,
                take,
                usd,
                profit,
                as_finite_float(part.get("price")) or 0.0,
                transit,
                reached,
            )
        )
    for _stamp, _index, tranche, _part in held:
        kept = [
            one
            for one in (tranche.get(FILLED_PARTS_KEY) or [])
            if isinstance(one, dict)
            and (as_finite_float(one.get("units")) or 0.0) > UNITS_DUST
        ]
        if kept:
            tranche[FILLED_PARTS_KEY] = kept
        else:
            tranche.pop(FILLED_PARTS_KEY, None)
    return sales


def tranche_sale_usd(record: dict) -> float:
    """A fold tranche's ``usd`` less ``tranche_wire_usd`` and ``held_cycle_profit``,
    the dollars its own sale produced and the figure ``unproduced_fold_amount`` measures.
    """
    return (
        (as_finite_float(record.get("usd", 0.0)) or 0.0)
        - tranche_wire_usd(record)
        - held_cycle_profit(record)
    )


def held_wire_usd(record: dict) -> float:
    """``tranche_wire_usd`` of ``record`` held to its ``usd``, never below zero."""
    usd = as_finite_float(record.get("usd", 0.0)) or 0.0
    return max(0.0, min(tranche_wire_usd(record), usd))


def scale_wire_credits(record: dict, kept: float) -> None:
    """Multiply each ``WIRE_CREDIT_DETAIL_KEY`` entry's ``usd`` and every
    ``WIRE_CREDIT_ROLLED_KEY`` total of ``record`` by ``kept``."""
    for entry in record.get(WIRE_CREDIT_DETAIL_KEY) or []:
        if isinstance(entry, dict):
            entry["usd"] = (as_finite_float(entry.get("usd", 0.0)) or 0.0) * kept
    rolled = record.get(WIRE_CREDIT_ROLLED_KEY)
    if isinstance(rolled, dict):
        rolled["total_usd"] = (
            as_finite_float(rolled.get("total_usd", 0.0)) or 0.0
        ) * kept
        by_source = rolled.get("by_source")
        if isinstance(by_source, dict):
            for source in list(by_source):
                by_source[source] = (as_finite_float(by_source[source]) or 0.0) * kept


def merge_wire_credit_records(survivor: dict, absorbed: dict) -> None:
    """Add ``absorbed``'s ``WIRE_CREDIT_DETAIL_KEY`` entries and
    ``WIRE_CREDIT_ROLLED_KEY`` totals to ``survivor``'s."""
    entries = [
        e for e in absorbed.get(WIRE_CREDIT_DETAIL_KEY) or [] if isinstance(e, dict)
    ]
    if entries:
        survivor.setdefault(WIRE_CREDIT_DETAIL_KEY, []).extend(dict(e) for e in entries)
    rolled = absorbed.get(WIRE_CREDIT_ROLLED_KEY)
    if not isinstance(rolled, dict):
        return
    held = survivor.setdefault(
        WIRE_CREDIT_ROLLED_KEY,
        {
            "count": 0,
            "total_usd": 0.0,
            "by_source": {},
            "first_ts": None,
            "last_ts": None,
        },
    )
    held["count"] = int(held.get("count", 0) or 0) + int(rolled.get("count", 0) or 0)
    held["total_usd"] = (as_finite_float(held.get("total_usd", 0.0)) or 0.0) + (
        as_finite_float(rolled.get("total_usd", 0.0)) or 0.0
    )
    by_source = held.setdefault("by_source", {})
    for source, usd in (rolled.get("by_source") or {}).items():
        by_source[source] = (as_finite_float(by_source.get(source, 0.0)) or 0.0) + (
            as_finite_float(usd) or 0.0
        )
    stamps = [
        s for s in (held.get("first_ts"), rolled.get("first_ts")) if s is not None
    ]
    held["first_ts"] = min(stamps) if stamps else None
    stamps = [s for s in (held.get("last_ts"), rolled.get("last_ts")) if s is not None]
    held["last_ts"] = max(stamps) if stamps else None


def wire_credit_entries(record: dict) -> list:
    """``record``'s ``WIRE_CREDIT_DETAIL_KEY`` entries, then one entry per
    ``by_source`` total of its ``WIRE_CREDIT_ROLLED_KEY``, as ledger entries."""
    entries = [
        dict(e) for e in record.get(WIRE_CREDIT_DETAIL_KEY) or [] if isinstance(e, dict)
    ]
    rolled = record.get(WIRE_CREDIT_ROLLED_KEY)
    if isinstance(rolled, dict):
        for source, usd in (rolled.get("by_source") or {}).items():
            entries.append(
                {
                    "ts": rolled.get("last_ts"),
                    "source": source,
                    "usd": as_finite_float(usd) or 0.0,
                    "ref": WIRE_CREDIT_ROLLED_KEY,
                }
            )
    return entries


def unproduced_fold_amount(record: dict, fee_pct: Optional[float]) -> str:
    """Why no sale produced this fold tranche's amount, or "" where one could,
    read as ``tranche_sale_usd`` against ``units`` times ``tranche_sale_rate``
    less ``fee_pct``, with one ``MERGE_THRESHOLD`` of slack at each edge, the
    distance at which ``within_merge_distance`` already calls two prices one.

    A ``fee_pct`` that is not a finite number at or above zero leaves the
    window no lower edge, so only the reasons outside ``FEE_JUDGED_REASONS``
    are answered.
    """
    from ..stack_math import MERGE_THRESHOLD

    units = as_finite_float(record.get("units", 0.0))
    usd = as_finite_float(record.get("usd", 0.0))
    basis = as_finite_float(record.get("initial_buy_price", 0.0))
    rate = as_finite_float(tranche_sale_rate(record))
    if units is None or usd is None or basis is None or rate is None:
        return NO_READABLE_FIGURE
    if units <= 0.0:
        return NO_UNITS
    if usd <= 0.0:
        return NO_DOLLARS
    if rate <= 0.0:
        return NO_SALE_PRICE
    if basis <= 0.0:
        return NO_LOT_BEHIND_THE_UNITS
    produced = units * rate
    share = tranche_sale_usd(record)
    if share > produced * (1.0 + MERGE_THRESHOLD):
        return MORE_DOLLARS_THAN_PRODUCED
    fee = as_finite_float(fee_pct)
    if fee is None or fee < 0.0:
        return ""
    wired = 1.0 - recorded_wire_share_pct(record) / 100.0
    if share < produced * (1.0 - fee / 100.0) * wired * (1.0 - MERGE_THRESHOLD):
        return FEWER_DOLLARS_THAN_PRODUCED
    return ""


def tranche_implied_fee_pct(record: dict) -> Optional[float]:
    """The fee per cent a fold tranche's own figures imply, ``tranche_sale_usd``
    against ``units`` times ``tranche_sale_rate`` less ``recorded_wire_share_pct``.

    None answers a record whose units or rate are not a positive finite number,
    or whose wire took the whole sale, and ``unaligned_fold_tranches`` reads it to
    find the records whose figure no other queued record shares.
    """
    units = as_finite_float(record.get("units", 0.0))
    rate = as_finite_float(tranche_sale_rate(record))
    if units is None or rate is None or units <= 0.0 or rate <= 0.0:
        return None
    kept = 1.0 - recorded_wire_share_pct(record) / 100.0
    if kept <= 0.0:
        return None
    return 100.0 * (1.0 - tranche_sale_usd(record) / (units * rate * kept))


def _fee_reading_shared(record: dict, queue: list) -> bool:
    """Does another record in ``queue`` read the same
    ``tranche_implied_fee_pct`` as ``record``, inside one ``MERGE_THRESHOLD``
    of fee per cent."""
    from ..stack_math import MERGE_THRESHOLD

    mine = tranche_implied_fee_pct(record)
    if mine is None:
        return False
    for other in queue:
        if other is record:
            continue
        theirs = tranche_implied_fee_pct(other)
        if theirs is not None and abs(theirs - mine) <= MERGE_THRESHOLD * 100.0:
            return True
    return False


def unaligned_fold_tranches(
    tranches: list, fee_pct: Optional[float]
) -> tuple[list, int]:
    """The queued records ``unproduced_fold_amount`` condemns, each beside its
    reason, and how many the fee window spared.

    A record reading ``FEWER_DOLLARS_THAN_PRODUCED`` stays, and
    ``tranche_rebuy_price`` holds it until its dollars restore its units. A record
    condemned on the other ``FEE_JUDGED_REASONS`` reading is spared where another
    queued record shares its ``tranche_implied_fee_pct``, or where no record
    passed the window.
    """
    judged = [(one, unproduced_fold_amount(one, fee_pct)) for one in tranches or []]
    queue = [one for one, _why in judged]
    passed = any(not _why for _one, _why in judged)
    out: list = []
    spared = 0
    for one, why in judged:
        if not why or why == FEWER_DOLLARS_THAN_PRODUCED:
            continue
        if why in FEE_JUDGED_REASONS and (
            not passed or _fee_reading_shared(one, queue)
        ):
            spared += 1
            continue
        out.append((one, why))
    return out, spared


UNITS_DUST = 1e-12
"""The units difference this module calls zero, the figure ``fold_tranche_records``
already treats as an emptied lot."""


def units_dust_at(scale: float) -> float:
    """``UNITS_DUST`` read against ``scale``, the larger of the absolute figure
    and that share of it.

    One bit of a figure above ten thousand units is already wider than the
    absolute dust, so a queue summing to exactly its held total could read one
    bit above it; ``tranches_beyond_held_total`` compares against this instead.
    """
    size = as_finite_float(scale)
    if size is None:
        return UNITS_DUST
    return max(UNITS_DUST, abs(size) * UNITS_DUST)


BEYOND_THE_HELD_TOTAL = "beyond the units the bot holds"

FOLD_AGE_KEY = "created_ts"
"""The stamp that dates a fold tranche, written by ``fold_tranche_records``."""

STACK_AGE_KEY = "opened_ts"
"""The stamp that dates a stack rung, written by ``_open_fold_stack``."""


def tranches_beyond_held_total(
    records: list,
    units_key: str,
    age_key: str,
    held_units: Optional[float],
    pinned_ids: frozenset = frozenset(),
) -> tuple[list, dict]:
    """The queued records to drop so the units they mark stop exceeding
    ``held_units``, oldest first by ``age_key``, each beside its reason.

    A record whose ``age_key`` is not a positive finite number sorts as the
    oldest and counts in ``ageless``, so the report states how many records the
    ordering could not place; a record in ``pinned_ids`` is never dropped and
    its units are charged against ``held_units`` first.

    Args:
      records: one bot's queued fold tranches, or the stack rungs
        ``rung_is_pending`` admits; every record passed counts in ``marked``.
      units_key: ``units`` on the fold side, ``size`` on the stack side.
      age_key: ``created_ts`` on the fold side, ``opened_ts`` on the stack side.
      held_units: the units the bot holds; a figure that is not above zero
        refuses the whole reading.
      pinned_ids: ``id`` of every record that is kept whatever the arithmetic
        says, such as a rung holding a resting venue order.

    Returns:
      ``(dropped, report)``. ``dropped`` is ``(record, reason)`` oldest first.
      ``report`` carries ``marked``, ``held``, ``kept``, ``ageless``,
      ``unreadable``, ``pinned``, ``refused`` and ``breached``. ``refused`` is
      True where ``held_units`` gave the reading no ceiling, and ``breached``
      is True where the pinned records alone still mark more than
      ``held_units``.
    """
    held = as_finite_float(held_units)
    rows = [one for one in records or [] if isinstance(one, dict)]
    figures = [as_finite_float(one.get(units_key)) for one in rows]
    unreadable = sum(1 for one in figures if one is None or one < 0.0)
    ageless = sum(1 for one in rows if _record_age(one, age_key) is None)
    # math.fsum is exactly rounded, so accumulation order cannot push a queue
    # equal to its held total above it.
    marked = math.fsum(one for one in figures if one is not None and one >= 0.0)
    report = {
        "marked": marked,
        "held": held,
        "kept": marked,
        "ageless": ageless,
        "unreadable": unreadable,
        "pinned": 0,
        "refused": held is None or held <= 0.0,
        "breached": False,
    }
    if report["refused"]:
        return [], report
    oldest_first = sorted(
        range(len(rows)),
        key=lambda i: (
            _record_age(rows[i], age_key) is not None,
            _record_age(rows[i], age_key) or 0.0,
            i,
        ),
    )
    out: list = []
    gone: set = set()
    kept = marked
    dust = units_dust_at(held)
    for i in oldest_first:
        if kept - held <= dust:
            break
        if id(rows[i]) in pinned_ids:
            report["pinned"] += 1
            continue
        gone.add(i)
        if figures[i] is None or figures[i] < 0.0:
            out.append((rows[i], NO_READABLE_FIGURE))
            continue
        out.append((rows[i], BEYOND_THE_HELD_TOTAL))
        kept = math.fsum(
            one
            for n, one in enumerate(figures)
            if n not in gone and one is not None and one >= 0.0
        )
    report["kept"] = kept
    report["breached"] = kept - held > dust
    return out, report


def _record_age(record: dict, age_key: str) -> Optional[float]:
    """The stamp ``age_key`` holds on ``record``, or None where it holds no
    positive finite number."""
    stamp = as_finite_float(record.get(age_key))
    if stamp is None or stamp <= 0.0:
        return None
    return stamp


EVENT_ID_KEY = "opposing_event_id"
EVENT_UNITS_KEY = "opposing_event_units"
EVENT_USD_KEY = "opposing_event_usd"


def opposing_event_id(label: str, created_ts: float) -> str:
    """The identity every tranche of one sale or buy carries, from that trade's
    ``label`` and the ``created_ts`` its records are stamped with."""
    return f"{label}:{created_ts:.6f}"


#: The decisions ``decision_purpose`` carries: a sale of the excess over target and a
#: buy of the shortfall under it, shared by every path whose booker reads units.
EXCESS_SALE = "excess_sale"
SHORTFALL_BUY = "shortfall_buy"
ENTRY_BUY = "entry_buy"
HEDGE_BUY = "hedge_buy"
CALIBRATING_BUY = "calibrating_buy"
DETONATION_SALE = "detonation_sale"
DIST_SALE = "dist_sale"
SELF_DESTRUCT_SALE = "self_destruct_sale"

#: The hedge budget in dollars at or under which a bot's own fold and hedge buy wait.
HEDGE_SPENT_USD = 0.01


def average_entry_price(lots: Sequence[dict]) -> float:
    """The unit-weighted ``initial_buy_price`` of ``lots``, 0.0 where no lot holds a priced unit."""
    units: list[float] = []
    costs: list[float] = []
    for lot in lots:
        held = as_finite_float(lot.get("units"))
        paid = as_finite_float(lot.get("initial_buy_price"))
        if held is None or paid is None or held <= 0.0 or paid <= 0.0:
            continue
        units.append(held)
        costs.append(held * paid)
    total = math.fsum(units)
    return math.fsum(costs) / total if total > 0.0 else 0.0


def hedge_fold_room_usd(
    active: bool, budget_usd: float, price: float, entry_price: float
) -> float:
    """Dollars one own fold may spend: ``math.inf`` hedging off or at ``entry_price`` and over, 0.0 spent, else ``budget_usd``."""
    if not active:
        return math.inf
    if budget_usd <= HEDGE_SPENT_USD:
        return 0.0
    if 0.0 < price < entry_price:
        return budget_usd
    return math.inf


def hedge_budget_after(
    budget_usd: float,
    hedge_balance_usd: float,
    sold: bool,
    value_usd: float,
    price: float,
    entry_price: float,
) -> float:
    """``budget_usd`` after a fill worth ``value_usd``: a sale adds it up to ``hedge_balance_usd``, a buy under ``entry_price`` subtracts it."""
    if not (math.isfinite(value_usd) and value_usd > 0.0):
        return budget_usd
    if sold:
        return min(hedge_balance_usd, budget_usd + value_usd)
    if 0.0 < price < entry_price:
        return max(0.0, budget_usd - value_usd)
    return budget_usd


def hedge_held_usd(open_buys: Sequence[dict], entry_price: float, rate: float) -> float:
    """Dollars the unfilled units of ``open_buys`` priced under ``entry_price`` take from the budget at fill."""
    held: list[float] = []
    for record in open_buys:
        price = as_finite_float(record.get("price")) or 0.0
        unfilled = (as_finite_float(record.get("asked")) or 0.0) - (
            as_finite_float(record.get("booked")) or 0.0
        )
        if 0.0 < price < entry_price and unfilled > 0.0:
            held.append(priced_usd(unfilled, price, rate))
    return math.fsum(held)


#: What ``_execute_manual_rebalance`` answers: an order went out or may have, a gate
#: refused it, or the wallet left it nothing it may spend.
REBALANCE_SENT = "sent"
REBALANCE_REFUSED = "refused"
REBALANCE_UNFUNDED = "unfunded"

FOLD_DECISION_PREFIX = "fold:"
SHADOW_EXIT_PREFIX = "shadow_exit:"

#: How far two sizes of one order may sit apart and read as one size.
SAME_SIZE_REL = 1e-6

#: The percent an order's dollars may slip from the dollars it was sized for.
SLIPPAGE_TOLERANCE_PCT = 0.5


def tranche_event_names(record: dict) -> frozenset:
    """The events ``record`` names in ``EVENT_ID_KEY``, or its ``ref`` and
    ``initial_buy_price`` where it names none."""
    names = frozenset(
        name for name in str(record.get(EVENT_ID_KEY, "") or "").split("+") if name
    )
    if names:
        return names
    ref = float(record.get("ref", 0.0) or 0.0)
    basis = float(record.get("initial_buy_price", 0.0) or 0.0)
    return frozenset((f"{ref:.8f}@{basis:.8f}",))


def _named_events(prefix: str, records: list) -> str:
    """``prefix`` and the sorted ``tranche_event_names`` of ``records``."""
    names: set[str] = set()
    for record in records:
        names.update(tranche_event_names(record))
    return prefix + "+".join(sorted(names))


def fold_decision(tranches: list) -> str:
    """The decision a fold or a manual tranche fire of ``tranches`` names,
    ``FOLD_DECISION_PREFIX`` and their events."""
    return _named_events(FOLD_DECISION_PREFIX, tranches)


def shadow_exit_decision(rows: list) -> str:
    """The decision a shadow detonation of ``rows`` names."""
    return _named_events(SHADOW_EXIT_PREFIX, rows)


def _decision_events(decision: str, prefix: str) -> frozenset:
    """The events ``_named_events`` wrote into ``decision`` under ``prefix``, empty for
    any other."""
    if not decision.startswith(prefix):
        return frozenset()
    return frozenset(decision[len(prefix) :].split("+"))


def decision_tranche_events(decision: str) -> list:
    """The sorted events the fold ``decision`` names, empty for any other."""
    return sorted(_decision_events(decision, FOLD_DECISION_PREFIX))


def lost_fold_tranches(decision: str, queue: list) -> list:
    """The tranches of ``queue`` sharing an event with the fold ``decision``, so a
    tranche merged after the send stays named."""
    events = set(decision_tranche_events(decision))
    return [one for one in queue if tranche_event_names(one) & events]


def _event_stamp(name: str) -> float:
    """The seconds ``opposing_event_id`` wrote into ``name``, 0.0 for a name with none."""
    try:
        return float(name.rpartition(":")[2])
    except ValueError:
        return 0.0


def queued_by(record: dict, moment: float) -> bool:
    """True where ``record``'s ``FOLD_AGE_KEY`` and each ``_event_stamp`` of its events
    stand at or before ``moment``, so a merged tranche reads its newest."""
    stamps = [as_finite_float(record.get(FOLD_AGE_KEY, 0.0)) or 0.0]
    stamps.extend(_event_stamp(name) for name in tranche_event_names(record))
    return max(stamps) <= moment


def standing_fold_decision(decisions: list, queue: list) -> str:
    """The first of ``decisions`` with ``lost_fold_tranches`` left in ``queue``, empty
    where none has."""
    for decision in decisions:
        if lost_fold_tranches(decision, queue):
            return decision
    return ""


#: The decisions of the two buys that re-zero the Target Delta: Manual Fire's and the Fold's.
REZERO_BUY_DECISIONS = (SHORTFALL_BUY, CALIBRATING_BUY)


def rezero_buy_decision(decisions: list, queue: list, own: str) -> str:
    """The first of ``decisions`` in ``REZERO_BUY_DECISIONS`` or with ``lost_fold_tranches`` in ``queue``, else ``own``."""
    for decision in decisions:
        if decision in REZERO_BUY_DECISIONS or lost_fold_tranches(decision, queue):
            return decision
    return own


def standing_shadow_exit(decisions: list, rows: list) -> str:
    """The first of ``decisions`` naming an event of ``rows``, the shadow exit a wider
    ``rows`` repeats, empty where none does."""
    named = {name for row in rows for name in tranche_event_names(row)}
    for decision in decisions:
        if _decision_events(decision, SHADOW_EXIT_PREFIX) & named:
            return decision
    return ""


def repeated_fold_decision(eligible: list, sends: list) -> str:
    """The oldest of ``sends`` a fold of ``eligible`` repeats: a fold naming one of them
    or a ``SHORTFALL_BUY`` sent after one was queued, empty where none is."""
    for send in sends:
        decision = send.intent.decision
        if decision == SHORTFALL_BUY:
            if any(queued_by(one, send.issued_at) for one in eligible):
                return decision
        elif lost_fold_tranches(decision, eligible):
            return decision
    return ""


def narrower_shadow_exit(decision: str, rows: list, standing: list) -> bool:
    """True where ``standing`` holds a row the shadow exit ``decision`` names that
    ``rows`` leaves out, so sending ``rows`` could settle fewer rows than it sold."""
    named = _decision_events(decision, SHADOW_EXIT_PREFIX)
    sent = {name for row in rows for name in tranche_event_names(row)}
    return any((tranche_event_names(row) & named) - sent for row in standing)


def answer_is_send(asked_units: float, sent_units: float, venue_read: bool) -> bool:
    """True where ``venue_read`` holds the venue's own record of the order and that
    record asked ``sent_units``, so the answer is this send's own order."""
    return venue_read and math.isclose(asked_units, sent_units, rel_tol=SAME_SIZE_REL)


def answer_fits_plan(
    asked_units: float,
    filled_units: float,
    price: float,
    spend: float,
    restored_units: float,
    tolerance_pct: float,
) -> bool:
    """True where ``filled_units`` restore ``restored_units`` and ``asked_units`` at
    ``price`` costs ``spend`` to within ``tolerance_pct``, so a repeated decision's
    answer is the order the plan sized."""
    return (
        filled_units >= restored_units
        and abs(asked_units * price - spend) <= spend * tolerance_pct / 100.0
    )


def booked_at_audit(decision: str) -> bool:
    """True where ``_settle_lost_order`` may book ``decision``: the excess sale, ``REZERO_BUY_DECISIONS``, a tranche fire, ``SELF_DESTRUCT_SALE``."""
    return decision in (
        EXCESS_SALE,
        *REZERO_BUY_DECISIONS,
        SELF_DESTRUCT_SALE,
    ) or decision.startswith(FOLD_DECISION_PREFIX)


def order_units_moved(
    side: str, filled: float, fee: float, fee_currency: str, asset: str
) -> float:
    """The units of ``asset`` an order on ``side`` moved at the venue: ``filled``, less
    a ``fee`` charged in ``asset`` on ``SIDE_BUY`` and plus one on a sale."""
    charged = fee if fee_currency.strip().upper() == asset.strip().upper() else 0.0
    return filled - charged if side == SIDE_BUY else filled + charged


def order_spent_credit(spent_usd: float, tranches: list) -> bool:
    """True where ``spent_usd`` passes the ``tranche_sale_usd`` and ``held_cycle_profit`` of
    ``tranches`` by half their ``held_wire_usd`` or more, so the order bought with those credits too.
    """
    credit = math.fsum(held_wire_usd(one) for one in tranches)
    sale = math.fsum(tranche_sale_usd(one) + held_cycle_profit(one) for one in tranches)
    return credit > 0.0 and spent_usd >= sale + credit / 2.0


def combined_event_reference(survivor: dict, absorbed: dict) -> dict:
    """``EVENT_ID_KEY``, ``EVENT_UNITS_KEY`` and ``EVENT_USD_KEY`` for two
    combining tranches: the amounts add and the identities join once each."""
    names: list[str] = []
    for part in (survivor.get(EVENT_ID_KEY), absorbed.get(EVENT_ID_KEY)):
        for name in str(part or "").split("+"):
            if name and name not in names:
                names.append(name)
    out: dict = {EVENT_ID_KEY: "+".join(names)}
    for key in (EVENT_UNITS_KEY, EVENT_USD_KEY):
        if key in survivor or key in absorbed:
            out[key] = (as_finite_float(survivor.get(key)) or 0.0) + (
                as_finite_float(absorbed.get(key)) or 0.0
            )
    return out


def combined_wire_share(survivor: dict, absorbed: dict) -> dict:
    """``WIRE_SHARE_KEY`` for two combining records, each ``recorded_wire_share_pct``
    weighted by its ``units`` times ``tranche_sale_rate``; empty where neither
    carries one."""
    if WIRE_SHARE_KEY not in survivor and WIRE_SHARE_KEY not in absorbed:
        return {}
    pair = (survivor, absorbed)
    weights = [
        (as_finite_float(one.get("units", 0.0)) or 0.0) * tranche_sale_rate(one)
        for one in pair
    ]
    total = sum(weights)
    if total <= 0.0:
        return {WIRE_SHARE_KEY: max(recorded_wire_share_pct(one) for one in pair)}
    return {
        WIRE_SHARE_KEY: sum(
            w * recorded_wire_share_pct(one) for w, one in zip(weights, pair)
        )
        / total
    }


def fold_tranche_records(
    lots: list,
    fill_price: float,
    sold_units: float,
    proceeds_usd: float,
    event_id: str,
    created_ts: float,
    wire_share_pct: float = WIRE_ABSENT_PCT,
) -> tuple[list, float]:
    """One sale's fold-tranche records out of ``lots``, every amount handed out
    of that sale's own ``sold_units`` and ``proceeds_usd``, plus the units no
    lot covered; each record carries ``fill_price`` as ``ref``, ``event_id``,
    the sale's two amounts, and ``WIRE_SHARE_KEY`` where ``wire_share_pct`` is
    above ``WIRE_ABSENT_PCT``."""
    share = clamped_wire_pct(wire_share_pct)
    units_budget = as_finite_float(sold_units)
    usd_budget = as_finite_float(proceeds_usd)
    price = as_finite_float(fill_price)
    if (
        units_budget is None
        or usd_budget is None
        or price is None
        or units_budget <= 0.0
        or price <= 0.0
    ):
        return [], 0.0
    records: list[dict] = []
    remaining = units_budget
    for lot in list(lots):
        if remaining <= 1e-12:
            break
        lot_units = as_finite_float(lot.get("units", 0.0))
        basis = as_finite_float(lot.get("initial_buy_price", 0.0))
        if lot_units is None or basis is None or lot_units <= 1e-12:
            continue
        take = min(lot_units, remaining)
        if take <= 1e-12:
            continue
        record = {
            "usd": (take / units_budget) * usd_budget,
            "units": take,
            "ref": price,
            "initial_buy_price": basis,
            "created_ts": created_ts,
            EVENT_ID_KEY: event_id,
            EVENT_UNITS_KEY: units_budget,
            EVENT_USD_KEY: usd_budget,
        }
        if share > WIRE_ABSENT_PCT:
            record[WIRE_SHARE_KEY] = share
        records.append(record)
        lot["units"] = lot_units - take
        remaining -= take
        if lot["units"] <= 1e-12:
            lots.remove(lot)
    return records, max(0.0, remaining)


def merge_fold_tranches_within_distance(tranches: list) -> tuple[list, int, float]:
    """The fold tranches left after every pair inside
    ``within_merge_distance`` of each other in ``ref`` combines, with how many
    combined and the USD moved.

    A survivor keeps the lower ``ref``, sums ``usd``, ``units`` and
    ``held_cycle_profit``, takes the units-weighted ``initial_buy_price``, keeps a
    ``LEFT_BY_KEY`` either record holds and both records' ``FILLED_PARTS_KEY`` parts,
    and carries ``combined_event_reference``, ``combined_wire_share`` and both records'
    wire credits through ``merge_wire_credit_records``; an ``is_shadow`` or
    ``is_standing`` record neither combines nor takes one in."""
    from ..stack_math import is_standing, within_merge_distance

    kept: list = []
    merged_n = 0
    merged_usd = 0.0
    for record in tranches:
        if is_shadow(record) or is_standing(record):
            kept.append(record)
            continue
        ref = as_finite_float(record.get("ref", 0.0))
        units = as_finite_float(record.get("units", 0.0))
        usd = as_finite_float(record.get("usd", 0.0))
        basis = as_finite_float(record.get("initial_buy_price", 0.0))
        if ref is None or units is None or usd is None or basis is None:
            kept.append(record)
            continue
        if ref <= 0.0 or units <= 0.0:
            kept.append(record)
            continue
        target = None
        for candidate in kept:
            if is_shadow(candidate) or is_standing(candidate):
                continue
            candidate_ref = as_finite_float(candidate.get("ref", 0.0))
            candidate_units = as_finite_float(candidate.get("units", 0.0))
            if candidate_ref is None or candidate_units is None:
                continue
            if candidate_units <= 0.0 or candidate_ref <= 0.0:
                continue
            if within_merge_distance(candidate_ref, ref):
                target = candidate
                break
        if target is None:
            kept.append(record)
            continue
        target_units = as_finite_float(target.get("units", 0.0)) or 0.0
        target_usd = as_finite_float(target.get("usd", 0.0)) or 0.0
        target_basis = as_finite_float(target.get("initial_buy_price", 0.0)) or 0.0
        target_ref = as_finite_float(target.get("ref", 0.0)) or 0.0
        wire_share = combined_wire_share(target, record)
        total_units = target_units + units
        profit = held_cycle_profit(target) + held_cycle_profit(record)
        if profit > 0.0:
            target[CYCLE_PROFIT_KEY] = profit
        left = target.get(LEFT_BY_KEY) or record.get(LEFT_BY_KEY)
        if left:
            target[LEFT_BY_KEY] = left
        parts = [
            *(target.get(FILLED_PARTS_KEY) or []),
            *(record.get(FILLED_PARTS_KEY) or []),
        ]
        if parts:
            target[FILLED_PARTS_KEY] = parts
        target["usd"] = target_usd + usd
        target["units"] = total_units
        target["ref"] = min(target_ref, ref)
        target["initial_buy_price"] = (
            target_units * target_basis + units * basis
        ) / total_units
        target.update(combined_event_reference(target, record))
        target.update(wire_share)
        merge_wire_credit_records(target, record)
        merged_n += 1
        merged_usd += usd
    return kept, merged_n, merged_usd


def cycle_growth_cap_usd(
    target_balance: float, consumed_usd: float, growth_pct: float
) -> float:
    """The per-cycle growth cap: ``growth_pct`` of ``target_balance`` less
    ``consumed_usd``, never below zero."""
    base = max(0.0, target_balance - consumed_usd)
    return base * (growth_pct / 100.0)


def fold_cap_remaining_usd(cycle_cap_usd: float, consumed_usd: float) -> float:
    """What is left of ``cycle_cap_usd`` after ``consumed_usd``, never below
    zero: the room target growth applies under."""
    return max(0.0, cycle_cap_usd - consumed_usd)


SHADOW_SALE_USD_KEY = "shadow_sale_usd"
"""The dollars of a marked fold slice its own sale produced, ``tranche_sale_usd``'s
share of what a fold paid it; wire dollars stay out of it."""


def shadow_take_units(
    eligible: list, bought_units: float, share_filled: float
) -> float:
    """The units of one fold fill past ``units_at_scrum`` that the
    ``SHADOW_SALE_USD_KEY`` dollars of the ``is_shadow`` slices in ``eligible``
    bought, never more than the fill's whole extra and 0.0 where no slice is
    marked."""
    marked = [one for one in eligible if is_shadow(one)]
    bought = as_finite_float(bought_units)
    share = as_finite_float(share_filled)
    if not marked or bought is None or share is None or bought <= 0.0:
        return 0.0
    spent = math.fsum(float(one.get("usd", 0.0) or 0.0) for one in eligible)
    if spent <= 0.0:
        return 0.0
    take = math.fsum(
        bought * float(one.get(SHADOW_SALE_USD_KEY, 0.0) or 0.0) / spent
        - units_at_scrum(one) * share
        for one in marked
    )
    extra = bought - math.fsum(units_at_scrum(one) for one in eligible) * share
    return max(0.0, min(take, extra))


def fold_slices(reached: list, order_usd: float) -> list:
    """One ``shadow_take_units`` slice per ``(tranche, entry)`` in ``reached``, and one for the ``order_usd`` no tranche paid."""
    from ..stack_math import SHADOW_KIND, TRANCHE_KIND_KEY

    slices = []
    for tranche, entry in reached:
        paid_usd = as_finite_float(entry.get("usd")) or 0.0
        piece = {"usd": paid_usd, "units": units_at_scrum(entry)}
        held_usd = as_finite_float(tranche.get("usd")) or 0.0
        if is_shadow(tranche) and held_usd > 0.0:
            piece[TRANCHE_KIND_KEY] = SHADOW_KIND
            piece[SHADOW_SALE_USD_KEY] = (
                paid_usd * max(0.0, tranche_sale_usd(tranche)) / held_usd
            )
        slices.append(piece)
    rest_usd = (as_finite_float(order_usd) or 0.0) - math.fsum(
        piece["usd"] for piece in slices
    )
    if rest_usd > 0.0:
        slices.append({"usd": rest_usd, "units": 0.0})
    return slices


def settle_fold_plan(tranches: list, plan: list) -> tuple[list, int, int]:
    """Take from each source tranche in ``plan`` what it says, the same share of
    its wire credits and ``held_cycle_profit``, and answer the tranches left, how
    many records left ``tranches``, and how many were drained to nothing."""
    pre_remove = len(tranches)
    spent: set[int] = set()
    for src, took_usd, took_units in plan:
        held_usd = float(src.get("usd", 0) or 0)
        src["usd"] = max(0.0, held_usd - took_usd)
        src["units"] = max(0.0, float(src.get("units", 0) or 0) - took_units)
        if held_usd > 0.0:
            scale_wire_credits(src, src["usd"] / held_usd)
            scale_cycle_profit(src, src["usd"] / held_usd)
        if src["usd"] <= 1e-9 or src["units"] <= 1e-12:
            spent.add(id(src))
    kept = [t for t in tranches if id(t) not in spent]
    return kept, pre_remove - len(kept), len(spent)


def plan_source_price(plan: list) -> float:
    """The scrum price a fold under ``plan`` re-enters against: each source
    tranche's ``ref`` weighted by the USD the plan takes from it; zero for an
    empty ``plan`` or one taking no USD."""
    taken_usd = sum(float(take_usd) for _src, take_usd, _units in plan)
    if taken_usd <= 0.0:
        return 0.0
    weighted = sum(
        float(src.get("ref", 0) or 0) * float(take_usd)
        for src, take_usd, _units in plan
    )
    return weighted / taken_usd


def opposing_trade_distance_pct(scrum_price: float, fold_price: float) -> float:
    """``scrum_price`` less ``fold_price`` as a percentage of ``scrum_price``,
    positive for a fold that re-entered below its scrum."""
    return 100.0 * (float(scrum_price) - float(fold_price)) / float(scrum_price)


def opposing_trade_distances(pairs: Sequence[Sequence[float]]) -> dict:
    """``opposing_trade_distance_pct`` over each ``(scrum_price, fold_price)``
    in ``pairs`` whose scrum price is above zero: the ``count``, the
    ``mean_pct``, the ``median_pct`` and the ``distances_pct``, the two figures
    None when ``count`` is zero."""
    distances = [
        opposing_trade_distance_pct(scrum, fold)
        for scrum, fold in pairs
        if float(scrum) > 0.0
    ]
    return {
        "count": len(distances),
        "mean_pct": statistics.mean(distances) if distances else None,
        "median_pct": statistics.median(distances) if distances else None,
        "distances_pct": distances,
    }


def tranche_surplus_usd(
    reached_usd: float,
    units_bought: float,
    fill_price: float,
    buy_fee_pct: Optional[float],
) -> float:
    """The Surplus a buy of ``units_bought`` at ``fill_price`` leaves of ``reached_usd``, through ``gain_after_fees_usd`` at ``buy_fee_pct``."""
    return gain_after_fees_usd(reached_usd, units_bought, fill_price, buy_fee_pct)


ARMED_FOLD_SOURCE = "ARMED_FOLD"
"""The ``TargetGrowth.source`` of a fold whose gain is ``surplus_share_below_vwap`` of ``tranche_surplus_usd`` of the Fold Tranches it reached."""

TRANCHE_FIRE_SOURCE = "MANUAL_TRANCHE_SURPLUS"
"""The ``TargetGrowth.source`` of a Manual Tranche Fire whose gain is ``tranche_surplus_usd`` of its own dollars."""

MANUAL_FIRE_SOURCE = "MANUAL_FIRE_SURPLUS"
"""The ``TargetGrowth.source`` of a Manual Fire buy whose gain is ``surplus_share_below_vwap`` of ``tranche_surplus_usd`` of the Fold Tranches it paid."""

EARLIER_ORDER_SOURCE = "EARLIER_ORDER_SURPLUS"
"""The ``TargetGrowth.source`` of an earlier order whose gain is ``surplus_share_below_vwap`` of ``tranche_surplus_usd`` of the Fold Tranches it paid."""

SURPLUS_GROWTH_SOURCES = (
    ARMED_FOLD_SOURCE,
    TRANCHE_FIRE_SOURCE,
    MANUAL_FIRE_SOURCE,
    EARLIER_ORDER_SOURCE,
)
"""The ``TargetGrowth.source`` names whose gain is ``surplus_share_below_vwap`` of ``tranche_surplus_usd``."""

GROWTH_DUST_USD = 1e-9
"""The dollars at or under which ``target_growth_applied`` reads a surplus, a pool or a cap room as none."""


def growth_surplus_usd(gain: float, quote_to_usd: float) -> float:
    """``gain`` at ``quote_to_usd``: the surplus ``target_growth_applied`` reads."""
    return float(gain) * quote_to_usd


def target_growth_applied(
    surplus_usd: float, standing_usd: float, cap_remaining_usd: float
) -> tuple[float, float]:
    """What ``_apply_fold_target_growth`` adds to the target and what it parks:
    ``(applied, standing_after)`` where the applied growth is the surplus plus
    the standing pool held to ``cap_remaining_usd``, and the rest stays
    standing; nothing is applied when the cap is consumed.

    ``finite_reading`` reads each figure, so a surplus or pool that is not a finite
    number counts as 0.0 and such a cap room as consumed; with surplus and pool
    both within ``GROWTH_DUST_USD`` nothing moves.
    """
    from ..bot_container import finite_reading

    surplus = max(0.0, finite_reading(surplus_usd))
    standing = max(0.0, finite_reading(standing_usd))
    if surplus <= GROWTH_DUST_USD and standing <= GROWTH_DUST_USD:
        return 0.0, standing
    room = finite_reading(cap_remaining_usd)
    if room <= GROWTH_DUST_USD:
        return 0.0, standing + surplus
    available = surplus + standing
    applied = min(available, room)
    return applied, max(0.0, available - applied)


def vwap_figure(value: Any) -> Optional[float]:
    """``value`` as a VWAP: a finite figure above zero, else None."""
    figure = as_finite_float(value)
    return figure if figure is not None and figure > 0.0 else None


def below_vwap(threshold: Any, vwap: Any) -> bool:
    """True where ``threshold`` and ``vwap_figure`` of ``vwap`` are finite figures above zero and ``threshold`` sits under ``vwap``."""
    held = as_finite_float(threshold)
    line = vwap_figure(vwap)
    return held is not None and line is not None and 0.0 < held < line


def surplus_share_below_vwap(paid: Sequence[tuple[Any, float]], vwap: Any) -> float:
    """The dollars of ``paid`` ``(threshold, usd)`` pairs ``below_vwap`` over all ``paid`` dollars: their share of one fill's Surplus."""
    total = math.fsum(max(0.0, as_finite_float(usd) or 0.0) for _t, usd in paid)
    if total <= 0.0:
        return 0.0
    below = math.fsum(
        max(0.0, as_finite_float(usd) or 0.0)
        for threshold, usd in paid
        if below_vwap(threshold, vwap)
    )
    return min(1.0, below / total)


def wire_landing_shares(thresholds: Sequence[Any], vwap: Any) -> list[float]:
    """Even shares of one Wire Credit over ``thresholds``, each share not ``below_vwap`` moved to the highest ``below_vwap`` one."""
    count = len(thresholds)
    below = [at for at, one in enumerate(thresholds) if below_vwap(one, vwap)]
    shares = [0.0] * count
    if not below:
        return shares
    top = max(below, key=lambda at: float(thresholds[at]))
    for at in range(count):
        shares[at if at in below else top] += 1.0 / count
    return shares


#: Why a Wire Credit waits while ``wire_credit_tranches`` keeps none of the open Fold Tranches.
STANDING_TAKES_NO_WIRE = (
    "every open Fold Tranche is a Standing Tranche, which takes no Wire Credit"
)


def wire_credit_tranches(records: Sequence[dict]) -> list[dict]:
    """The Fold Tranches of ``records`` a Wire Credit lands on: each one ``is_standing`` leaves out."""
    from ..stack_math import is_standing

    return [one for one in records if not is_standing(one)]


def short_of_whole_unit(record: dict, threshold: Any, buy_fee_pct: Any) -> bool:
    """True where ``record``'s readable ``usd`` buys fewer than its ``units_at_scrum`` and one more whole unit at ``threshold``, ``buy_fee_pct`` included."""
    usd = as_finite_float(record.get("usd"))
    price = as_finite_float(threshold)
    fee = as_finite_float(buy_fee_pct)
    units = units_at_scrum(record)
    if usd is None or price is None or fee is None or units <= 0.0 or price <= 0.0:
        return False
    return usd < restore_cost_usd(units + 1.0, price, fee)


def standing_funding(
    standing: Sequence[tuple[dict, Any]], profits_usd: Any, buy_fee_pct: Any
) -> tuple[list[tuple[dict, float]], float]:
    """Each ``(record, unit_usd)`` that ``profits_usd`` funds with one whole unit at its threshold, lowest first, and the dollars left."""
    held = max(0.0, as_finite_float(profits_usd) or 0.0)
    fee = as_finite_float(buy_fee_pct)
    if fee is None:
        return [], held
    priced = sorted(
        (
            (record, restore_cost_usd(1.0, price, fee))
            for record, threshold in standing
            if (price := as_finite_float(threshold)) is not None and price > 0.0
        ),
        key=lambda pair: pair[1],
    )
    funded: list[tuple[dict, float]] = []
    for record, unit_usd in priced:
        if held < unit_usd:
            break
        funded.append((record, unit_usd))
        held -= unit_usd
    return funded, held


def standing_profit_share(
    paid: Sequence[tuple[Any, float]], standing_usd: Any
) -> float:
    """The share of one fill's Surplus that ``standing_usd`` of paid Standing Tranches holds beside the ``paid`` ``(threshold, usd)`` pairs."""
    standing = max(0.0, as_finite_float(standing_usd) or 0.0)
    total = standing + math.fsum(
        max(0.0, as_finite_float(usd) or 0.0) for _threshold, usd in paid
    )
    return standing / total if total > 0.0 else 0.0


def whole_unit_sale_price(
    held_units: Any, target_usd: Any, units: float, quote_to_usd: Any = 1.0
) -> Optional[float]:
    """The lowest price at which ``units_above_target`` of ``held_units`` reaches ``units``, None where ``held_units`` holds no more than ``units``."""
    held = as_finite_float(held_units)
    target = as_finite_float(target_usd)
    rate = as_finite_float(quote_to_usd)
    if held is None or target is None or rate is None or target <= 0.0 or rate <= 0.0:
        return None
    left = held - float(units)
    if left <= 0.0:
        return None
    return target / (left * rate)


def whole_unit_rungs(
    prices: Sequence[float],
    units: float,
    held_units: float,
    target_usd: float,
    quote_to_usd: float,
    tick: Any,
) -> list[tuple[float, float]]:
    """``units`` in whole units over the lowest ``prices``, each raised to ``whole_unit_sale_price`` of the units through it, ceiled to ``tick``."""
    total = int(sized_units(max(0.0, float(units)), WHOLE_UNITS))
    ladder = sorted(float(one) for one in prices)
    count = min(len(ladder), total)
    if count <= 0:
        return []
    base, extra = divmod(total, count)
    rungs: list[tuple[float, float]] = []
    taken = 0.0
    for at, price in enumerate(ladder[:count]):
        size = float(base + (1 if at < extra else 0))
        taken += size
        whole = whole_unit_sale_price(held_units, target_usd, taken, quote_to_usd)
        if whole is None:
            break
        rungs.append((max(price, price_toward_side(whole, tick, SIDE_BUY)), size))
    return rungs


def record_event_ids(records: Sequence) -> tuple[str, ...]:
    """Each name the ``EVENT_ID_KEY`` of ``records`` holds, once, in the order the names first appear."""
    names: dict[str, None] = {}
    for record in records:
        if not isinstance(record, dict):
            continue
        for name in str(record.get(EVENT_ID_KEY, "") or "").split("+"):
            if name:
                names.setdefault(name, None)
    return tuple(names)


def growth_cycle_side(
    last_side: Optional[str], bb_pos: float
) -> tuple[Optional[str], bool]:
    """The tick's growth-cycle reading over ``bb_pos``: ``(side_after,
    reset)``. A ``last_side`` of ``GROWTH_SIDE_LOWER`` resets at or above
    ``GROWTH_CYCLE_UPPER_BB``, ``GROWTH_SIDE_UPPER`` at or below
    ``GROWTH_CYCLE_LOWER_BB``, and no side takes the extreme it sits at."""
    at = max(0.0, min(1.0, float(bb_pos)))
    at_upper = at >= GROWTH_CYCLE_UPPER_BB
    at_lower = at <= GROWTH_CYCLE_LOWER_BB
    if last_side == GROWTH_SIDE_LOWER and at_upper:
        return None, True
    if last_side == GROWTH_SIDE_UPPER and at_lower:
        return None, True
    if last_side is None and (at_upper or at_lower):
        return (GROWTH_SIDE_LOWER if at_lower else GROWTH_SIDE_UPPER), False
    return last_side, False


def wallet_capped_spend_usd(spend_usd: float, available_usd: float) -> float:
    """``spend_usd`` held to ``available_usd``, the cap Manual Fire applies."""
    return min(spend_usd, available_usd)


def fold_units(spend_usd: float, price: float, rule: str) -> float:
    """The units a buy of ``spend_usd`` at ``price`` books, sized under
    ``rule``."""
    return sized_units(spend_usd / price, rule)


def position_ceiling(anchor_target_balance: float, multiple: float) -> float:
    """``anchor_target_balance`` times ``multiple`` clamped to
    ``CEILING_MULTIPLE_MIN`` and ``CEILING_MULTIPLE_MAX``."""
    mult = max(CEILING_MULTIPLE_MIN, min(CEILING_MULTIPLE_MAX, multiple))
    return anchor_target_balance * mult


def ratio_to_ceiling(position_usd: float, ceiling_usd: float) -> float:
    """How much of ``ceiling_usd`` the position at ``position_usd`` fills."""
    return position_usd / ceiling_usd


def fold_size_taper(ratio: float) -> float:
    """The multiplier on a fold's USD size for ``ratio``: full under
    ``TAPER_START_RATIO``, then linear by ``TAPER_DROP`` to 1.0, and nothing
    from 1.0 up."""
    if ratio >= 1.0:
        return 0.0
    if ratio < TAPER_START_RATIO:
        return 1.0
    return 1.0 - (ratio - TAPER_START_RATIO) / TAPER_START_RATIO * TAPER_DROP


def cartridge_threshold_usd(target_balance: float, cartridge_pct: float) -> float:
    """The Target Delta that sets the fast read: ``cartridge_pct`` of
    ``target_balance``."""
    return target_balance * cartridge_pct / 100.0


def band_range_pct(upper: float, lower: float, middle: float) -> Optional[float]:
    """The band range ``upper`` to ``lower`` as a percent of ``middle``; None with no band."""
    if not all(map(math.isfinite, (upper, lower, middle))):
        return None
    if upper <= 0.0 or lower <= 0.0 or middle <= 0.0:
        return None
    return (upper - lower) / middle * 100.0


def smart_cartridge_pct(
    upper: float, lower: float, middle: float, interval_pct: float, ceiling_pct: float
) -> Optional[float]:
    """Smart Cartridge's Max Cartridge Size percent: ``band_range_pct``, floored at ``interval_pct`` and capped at ``ceiling_pct`` unless it reads ``SMART_CARTRIDGE_CEILING_OFF``; None with no band."""
    from ..container.config import SMART_CARTRIDGE_CEILING_OFF

    range_pct = band_range_pct(upper, lower, middle)
    if range_pct is None or not all(map(math.isfinite, (interval_pct, ceiling_pct))):
        return None
    if ceiling_pct != SMART_CARTRIDGE_CEILING_OFF:
        range_pct = min(ceiling_pct, range_pct)
    return max(interval_pct, range_pct)


def cartridge_reached(
    position_usd: float, target_balance: float, cartridge_pct: float
) -> bool:
    """True when ``cartridge_pct`` and ``target_balance`` exceed zero and the Target Delta reaches ``cartridge_threshold_usd``."""
    if not (cartridge_pct > 0.0 and target_balance > 0.0):
        return False
    delta = target_delta_usd(position_usd, target_balance)
    return abs(delta) >= cartridge_threshold_usd(target_balance, cartridge_pct)


__all__ = [
    "ARMED_FOLD_SOURCE",
    "ASSUMED_EXCESS_NOTE_FORMAT",
    "ASSUMED_SCRUMMING_INTERVAL_PCT",
    "ASSUMED_TARGET_BALANCE_USD",
    "BELOW_INTERVAL_EXIT_FORMAT",
    "BELOW_POSITION_MINIMUM",
    "BELOW_POSITION_MINIMUM_FORMAT",
    "BELOW_TOLERANCE_EXIT_FORMAT",
    "CASH_SHAPE_ONLY_FORMAT",
    "CEILING_MULTIPLE_MAX",
    "CEILING_MULTIPLE_MIN",
    "CITED_CASH_MARKET_BUY",
    "CITED_UNIT_RULES",
    "CITED_VENUE_ORDER_TYPES",
    "CITED_VENUE_BASE_SECTORS",
    "CITED_VENUE_MARKET_SECTORS",
    "CITED_VENUE_CLEARING_REACH",
    "CITED_VENUE_SESSIONS",
    "CITED_VENUE_SETTLEMENT",
    "CLEARING_REFUSED_FORMAT",
    "CLASS_COMMODITIES",
    "CLASS_CRYPTO",
    "CLASS_FOREX",
    "CLASS_FUTURES_PERPS",
    "CLASS_INDICES",
    "CLASS_STOCKS",
    "CONTRACT_COUNT_FORMAT",
    "CONTRACT_FITS_NO_VARIANT_FORMAT",
    "CONTRACT_STEP_IN_PARTS",
    "CONTRACT_STEP_UNPUBLISHED",
    "DRAWDOWN_STATE",
    "EARLIER_ORDER_SOURCE",
    "FLEET_EXCESS_NOTE_FORMAT",
    "FRACTIONAL_UNITS",
    "FREE_CASH_UNREAD",
    "FreeCash",
    "free_cash_shortfall",
    "kept_sale_settlements",
    "sale_settlement",
    "INTERVAL_TRIGGER_FORMAT",
    "GROWTH_CYCLE_LOWER_BB",
    "GROWTH_CYCLE_UPPER_BB",
    "GROWTH_SIDE_LOWER",
    "GROWTH_SIDE_UPPER",
    "HELD_OUTSIDE_SESSION",
    "HELD_UNSETTLED_CASH",
    "MANUAL_FIRE_SOURCE",
    "MARKET_BUY_NAMES_CASH",
    "NO_MARKET_ORDER",
    "NO_PERMITTED_SHAPE_FORMAT",
    "NO_QUOTE_RATE_FORMAT",
    "ORDER_SIDES",
    "ORDER_TYPES_DECLARED",
    "ORDER_TYPES_LIMIT_ONLY",
    "ORDER_TYPES_WITH_MARKET",
    "POSITION_MINIMUM_FORMAT",
    "REFERENCE_SCRUM_EXCESS_USD",
    "SESSIONS_DECLARED",
    "SESSION_CONTINUOUS",
    "SESSION_REFUSES_SHAPES_FORMAT",
    "SESSION_US_EQUITY",
    "SessionWindow",
    "SETTLEMENT_DAY_SECONDS",
    "SETTLE_LEG",
    "SHAPE_CASH_AMOUNT",
    "SHAPE_FRACTIONAL_UNITS",
    "SHAPE_PREFERENCE",
    "SHAPE_WHOLE_UNITS",
    "SIDE_BUY",
    "SIDE_SELL",
    "SIZE_SHAPES",
    "SURPLUS_GROWTH_SOURCES",
    "TAPER_DROP",
    "TAPER_START_RATIO",
    "TOLERANCE_TRIGGER_FORMAT",
    "QuoteRate",
    "TRADEABLE_NO",
    "TRADEABLE_NO_RATE",
    "TRADEABLE_UNKNOWN",
    "TRADEABLE_YES",
    "TRANCHE_FIRE_SOURCE",
    "UNIT_RULES",
    "UNTRADEABLE_REASON_FORMAT",
    "MECHANIC_EXPIRY",
    "MECHANIC_LIMIT_ONLY",
    "MECHANIC_MARKETS",
    "MECHANIC_NONE",
    "MECHANIC_PERMITTED_SHAPE",
    "MECHANIC_SMALLEST_ORDER_OVER_EXCESS",
    "SECTOR_MARKET_FORMAT",
    "SECTOR_VARIANTS",
    "SECTOR_VARIANT_UNBUILT_FORMAT",
    "VARIANTS_BUILT",
    "VARIANT_SECTOR_UNNAMED",
    "VARIANT_WHOLE_UNIT",
    "VIEW_ONLY_REFUSED_FORMAT",
    "WHOLE_UNITS",
    "WHOLE_UNIT_GRAIN",
    "WHOLE_UNIT_POSITION_MINIMUM",
    "WHOLE_UNIT_STEP_IS_A_FRACTION",
    "assumed_excess_note",
    "below_trigger_exit",
    "bot_scrum_excess_usd",
    "band_range_pct",
    "cartridge_reached",
    "cartridge_threshold_usd",
    "smart_cartridge_pct",
    "clearing_reach_named",
    "clearing_refusal",
    "clearing_venue_reached",
    "contract_count_note",
    "contract_fits_no_variant",
    "contract_size_divides",
    "contracts_for_units",
    "cycle_growth_cap_usd",
    "delta_below_interval",
    "eligible_fold_tranches",
    "estimated_fee_usd",
    "fleet_excess_note",
    "fold_cap_remaining_usd",
    "fold_size_taper",
    "fold_units",
    "grained_units",
    "growth_cycle_side",
    "interval_sale_profit_usd",
    "is_usd_stable_quote",
    "market_buy_names_cash",
    "market_permits_close",
    "market_replaces_market_order",
    "market_unit_rule",
    "mechanic_market",
    "opening_position_minimum",
    "opens_below_position_minimum",
    "opposing_trade_distance_pct",
    "opposing_trade_distances",
    "order_types_for",
    "outside_session",
    "permits_size_shapes",
    "permitted_order_shape",
    "permitted_size_shapes",
    "plan_source_price",
    "position_ceiling",
    "position_minimum_reason",
    "position_minimum_refusal",
    "price_toward_side",
    "priced_usd",
    "quote_rate",
    "quote_usd",
    "rate_quote",
    "rate_symbol",
    "rate_unread",
    "ratio_to_ceiling",
    "recorded_unit_rule",
    "rezero_price",
    "sale_proceeds_usd",
    "sale_profit_usd",
    "sale_surplus_usd",
    "scrum_units",
    "sector_variant",
    "scrumming_interval_usd",
    "session_for",
    "session_moment",
    "session_next_close",
    "session_next_open",
    "session_open",
    "session_size_shapes",
    "session_order_types",
    "session_unit_rule",
    "session_window",
    "settle_fold_plan",
    "shape_unit_rule",
    "shapes_named",
    "size_shape_refusal",
    "single_unit_tolerance_usd",
    "sized_units",
    "smallest_amount_cost",
    "smallest_amount_units",
    "smallest_amount_usd",
    "smallest_order_cost",
    "smallest_order_usd",
    "spend_less_unsettled_usd",
    "taker_limit_price",
    "target_delta_pct",
    "target_delta_usd",
    "record_event_ids",
    "below_vwap",
    "surplus_share_below_vwap",
    "target_growth_applied",
    "vwap_figure",
    "wire_landing_shares",
    "tolerance_units",
    "trade_trigger_usd",
    "tradeable_answer",
    "tranche_sale_rate",
    "tranche_surplus_usd",
    "trigger_words",
    "unit_rule",
    "units_at_scrum",
    "units_for_contracts",
    "unsettled_usd",
    "untradeable_reason",
    "variant_built",
    "variant_holds_market",
    "variant_refuses_sale",
    "variant_test_cost",
    "variant_trades_market",
    "venue_base_sector",
    "venue_clearing_reach",
    "venue_market_sector",
    "venue_order_types",
    "venue_session",
    "venue_settlement_days",
    "venue_variant",
    "view_only_marked",
    "view_only_refusal",
    "wallet_capped_spend_usd",
    "whole_unit_buy_needs_limit",
    "whole_unit_order_usd",
    "whole_unit_over_fractional_step",
    "whole_unit_position_usd",
]
