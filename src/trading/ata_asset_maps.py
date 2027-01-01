"""The assets each ATA-SPM sector holds, and the venue that lists each one.

``listings_for`` answers one sector's ``AssetListing`` rows, ``venue_candles``
reads one listed name's candles through ``YahooChartAdapter``, and a row
carrying ``NO_VENUE`` is reported by ``ata_spm.evaluate`` and never scanned.
``stock_list``, ``forex_list``, ``commodity_list`` and ``index_list`` read those
Sectors' lists at press time, each row naming its source in ``AssetListing.source``.
``futures_listings`` reads the named venue's contract markets at press time.
"""

from __future__ import annotations

import asyncio
import json
import logging
import math
import threading
import time
import urllib.parse
from dataclasses import dataclass, replace
from typing import Any, Optional

from ..core.asset_logos import LogoAnswer, LogoCache
from ..core.safe_url import SafeRequest, openable_url, safe_urlopen
from ..exchange.api_logger import get_api_log
from ..exchange.base import MarketRules
from ..exchange.ccxt_connector import (
    CCXT_DECIMAL_PLACES,
    FUTURES_DETAILS_KEY,
    market_asset_class,
    market_rules,
)
from ..exchange.crypto_assets import AssetManager
from ..exchange.market_inspector_fetcher import (
    DAILY_BARS,
    NO_VENUE_TEXT,
    WEEKLY_BARS,
    contract_markets,
    exchange_timeframes,
    venue_refusal,
)
from ..exchange.market_pairs_scout import row_quote_volume_24h
from ..simulator.portfolios import CRYPTO_SYMBOLS, SYMBOLS
from .ata_spm import (
    CLASS_COMMODITIES,
    CLASS_CRYPTO,
    CLASS_FOREX,
    CLASS_FUTURES_PERPS,
    CLASS_INDICES,
    CLASS_STOCKS,
    NO_ASSET_CLASS,
    RETIRED_CLASS_DERIVATIVES,
    EXCHANGE_PACE_S,
    EXCHANGE_RATE_LIMIT_WAIT_S,
    YAHOO_PACE_S,
    YAHOO_RATE_LIMIT_WAIT_S,
    asset_class_named,
    contract_class,
    ReadPace,
)
from .indicators.types import CandleDomainError, candles_from_raw
from .stock_groups import QUOTE_SECTOR_KEY, StockProfile, grouped
from .stone_tablets.ra_fetcher import (
    RA_TIMEFRAME,
    DAY_MS,
    RATE_LIMIT_HTTP_CODE,
    RETRYABLE_HTTP_CODES,
    USER_AGENT,
    YAHOO_INTERVALS,
    YahooChartAdapter,
)

logger = logging.getLogger("acervator.ata_asset_maps")

VENUE_FETCH_FAILED_LOG = "ata asset map: %s answered no candles: %s"

#: The predefined Yahoo screener the stocks list is read from at press time.
SCREENER_URL = "https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved"
SCREENER_ID = "most_actives"
#: The screener serves at most 250 quotes per call.
SCREENER_COUNT = 250
SCREENER_TIMEOUT_S = 20.0
SCREENER_VOLUME_KEY = "regularMarketVolume"
SCREENER_SECTOR_KEY = QUOTE_SECTOR_KEY
SCREENER_SYMBOL_KEY = "symbol"
SCREENER_QUOTE_TYPE_KEY = "quoteType"
SCREENER_EQUITY = "EQUITY"
SCREENER_SOURCE_TEXT = "yahoo most_actives volume"
SCREENER_EMPTY_TEXT = "the screener answered no quote"
SCREENER_REFUSED_LOG = "ata asset map: screener refused: %s"
SCREENER_ACTION = "FETCH_MARKETS"
SCREENER_REASON = "ATA-SPM scan: the most active US equities by volume"
SCREENER_RESULT_FORMAT = "{count} quotes received, {sectors} sector(s)"
VENUE_ACTION = "FETCH_OHLCV"
VENUE_REASON_FORMAT = "ATA-SPM scan: {timeframe} candles for {ticker}"
VENUE_RESULT_FORMAT = "{count} candles received"
VENUE_NO_CANDLES_RESULT = "No data"
API_LEVEL_SUCCESS = "success"
API_LEVEL_WARNING = "warning"
API_DATA_USAGE = "Fed into the ATA-SPM voters and the live trade gates"

_READ_ROWS: dict[str, "AssetListing"] = {}
"""Every row a press-time stocks, forex or fund list read answered, by upper-case symbol."""

#: The field naming a contract's underlying root, where the venue's record
#: carries ``FUTURES_DETAILS_KEY``.
FUTURES_ROOT_KEY = "contract_root_unit"
FUTURES_UNPLACED_LOG = "ata asset map: %s names root %r, no class holds it"
SECTOR_MAP_READ_LOG = "ata asset map: crypto sector map read failed: %s"
#: What the order line names as the source of one venue's contract list.
FUTURES_SOURCE_FORMAT = "{venue} contract markets, 24 h quote volume"
#: What ``futures_listings`` answers for a venue whose own reads list no contract.
FUTURES_NONE_FORMAT = "{venue} offers no contract market"
#: What joins the refusals of several venues' contract or stock lists into one.
REFUSAL_JOIN = "; "
FUTURES_REFUSED_LOG = "ata asset map: contract list refused: %s"
FUTURES_FIGURES_LOG = "ata asset map: %s answered no ticker read: %s"

_FUTURES: dict[str, "AssetListing"] = {}
"""The rows the last ``futures_listings`` read answered, by upper-case symbol."""

_LOGOS = LogoCache()
"""The one logo cache ``asset_logo`` reads when a caller passes none. Building it
writes nothing; the directory is made when the first logo is kept."""

_FUTURES_UNPLACED: dict[str, str] = {}
"""The contract symbols ``futures_placement`` could place in no class, upper
case, each holding the root read off its own record. They are counted
and named on the order line rather than guessed into a class."""

#: The least gap between two venue reads, the interval the exchange
#: connector already keeps between its own calls.
VENUE_MIN_INTERVAL_S = 0.1
_VENUE_LOCK = threading.Lock()
_VENUE_LAST_CALL_MONO: float = 0.0


def _venue_wait() -> None:
    """Hold the venue route to one call per ``VENUE_MIN_INTERVAL_S``."""
    global _VENUE_LAST_CALL_MONO
    with _VENUE_LOCK:
        gap = VENUE_MIN_INTERVAL_S - (time.monotonic() - _VENUE_LAST_CALL_MONO)
        if gap > 0:
            time.sleep(gap)
        _VENUE_LAST_CALL_MONO = time.monotonic()


#: The refusals ``venue_candle_read`` names, one per reason it read nothing.
UNMAPPED_TEXT = "no map lists {symbol}"
UNVENUED_TEXT = "no configured venue lists {symbol}"
UNSERVED_TEXT = "{venue} does not serve {timeframe}"
NO_ADAPTER_TEXT = "no fetcher serves {venue}"
UNVOLUMED_TEXT = "{venue} sends volume 0 on every bar of {symbol}"
NO_COMPLETE_BAR_TEXT = "{venue} sent no bar for {symbol}"
VENUE_ROWS_REFUSED_LOG = "ata asset map: %s kept %d row(s), refused %d: %s"

#: A listed name whose venue read no figure ranks with this one.
NO_VOLUME_FIGURE = 0.0

MS_PER_S = 1000
#: Seconds in one UTC day, the unit every ``AssetListing`` candle is stamped in.
DAY_S = DAY_MS // MS_PER_S

#: ``venue_quote_volume`` reads this timeframe over ``VOLUME_WINDOW_DAYS``,
#: the least window holding one complete session across a weekend.
VOLUME_TIMEFRAME = RA_TIMEFRAME
VOLUME_WINDOW_DAYS = 7

#: ``YahooChartAdapter.exchange_id``, the one non-crypto venue configured here.
VENUE_YAHOO = "yahoo"

#: The venue field of a name no configured venue lists.
NO_VENUE = ""

#: The transient codes an ATA-SPM venue read retries inside one read: every
#: retryable code but 429, which the walk answers with a hold, never a retry.
VENUE_RETRY_CODES = frozenset(RETRYABLE_HTTP_CODES - {RATE_LIMIT_HTTP_CODE})


def paced_venues(venues: Any) -> tuple:
    """The venue ids one walk reads: each of ``venues``, or ``NO_VENUE`` where it names none."""
    held = tuple(str(one) for one in venues or () if str(one))
    return held or (NO_VENUE,)


def scan_all_pace(venues: Any = (), on_hold: Any = None) -> ReadPace:
    """Scan All's ``ReadPace`` over each of ``venues`` and ``VENUE_YAHOO``, reporting
    holds to ``on_hold``."""
    named = paced_venues(venues)
    return ReadPace(
        {**dict.fromkeys(named, EXCHANGE_PACE_S), VENUE_YAHOO: YAHOO_PACE_S},
        {
            **dict.fromkeys(named, EXCHANGE_RATE_LIMIT_WAIT_S),
            VENUE_YAHOO: YAHOO_RATE_LIMIT_WAIT_S,
        },
        on_hold=on_hold,
    )


def scan_now_pace(venues: Any = (), on_hold: Any = None) -> ReadPace:
    """One Scan Now ``ReadPace``: no gap between reads, and the holds
    ``scan_all_pace`` keeps after a rate refusal."""
    named = paced_venues(venues)
    return ReadPace(
        {},
        {
            **dict.fromkeys(named, EXCHANGE_RATE_LIMIT_WAIT_S),
            VENUE_YAHOO: YAHOO_RATE_LIMIT_WAIT_S,
        },
        on_hold=on_hold,
    )


def host_of(symbol: Any, venue: Any = NO_VENUE) -> str:
    """The venue one scanned symbol reads from: its listing's, else ``venue``."""
    found = listing_of(symbol)
    if found is not None and found.listed:
        return str(found.venue)
    return str(venue or NO_VENUE)


WEEKLY_TIMEFRAME = "1w"

#: The timeframes ``VENUE_YAHOO`` answers: ``YahooChartAdapter.fetch_chunk``
#: refuses every key outside ``YAHOO_INTERVALS``.
VENUE_TIMEFRAMES: dict[str, tuple[str, ...]] = {
    VENUE_YAHOO: tuple(YAHOO_INTERVALS),
}

#: The daily depth ``fetch_htf_universe`` reads for crypto, so both classes
#: vote over one window length.
VENUE_WINDOW_DAYS: int = DAILY_BARS

#: Days one bar of each ``VENUE_TIMEFRAMES`` key covers.
TIMEFRAME_BAR_DAYS: dict[str, float] = {
    "1h": 1.0 / 24.0,
    RA_TIMEFRAME: 1.0,
    "1w": 7.0,
    "1M": 30.0,
}

#: Bars each key is asked for, the two depths ``_fetch_one_symbol`` already reads.
TIMEFRAME_BARS_ASKED: dict[str, int] = {
    "1h": DAILY_BARS,
    RA_TIMEFRAME: DAILY_BARS,
    "1w": WEEKLY_BARS,
    "1M": WEEKLY_BARS,
}

MIN_WINDOW_DAYS: int = 1

SECTOR_MAJOR = "major"
SECTOR_MINOR = "minor"
SECTOR_EXOTIC = "exotic"
SECTOR_PORTFOLIO = "portfolio"

#: The five sectors the S&P GSCI divides the commodities class into, spelled
#: as that index spells them, in the lower case every sector key here uses.
SECTOR_ENERGY = "energy"
SECTOR_INDUSTRIAL_METALS = "industrial metals"
SECTOR_PRECIOUS_METALS = "precious metals"
SECTOR_AGRICULTURE = "agriculture"
SECTOR_LIVESTOCK = "livestock"

#: A sector name an earlier taxonomy drew, and the sector now holding those
#: markets. ``sector_named`` reads it only where the class's own map has no
#: key of the name typed, so a name a live sector already uses is never moved.
RETIRED_SECTORS: dict[str, str] = {
    "spot": SECTOR_PRECIOUS_METALS,
    "base": SECTOR_INDUSTRIAL_METALS,
    "petroleum": SECTOR_ENERGY,
    "gas": SECTOR_ENERGY,
}

#: The published exchange root codes a non-crypto futures contract can carry,
#: each with the class, the sector and the underlying that root names.
NON_CRYPTO_ROOTS: dict[str, tuple] = {
    "SI": (CLASS_COMMODITIES, SECTOR_PRECIOUS_METALS, "silver"),
    "GC": (CLASS_COMMODITIES, SECTOR_PRECIOUS_METALS, "gold"),
    "PL": (CLASS_COMMODITIES, SECTOR_PRECIOUS_METALS, "platinum"),
    "PA": (CLASS_COMMODITIES, SECTOR_PRECIOUS_METALS, "palladium"),
    "HG": (CLASS_COMMODITIES, SECTOR_INDUSTRIAL_METALS, "copper"),
    "ALI": (CLASS_COMMODITIES, SECTOR_INDUSTRIAL_METALS, "aluminium"),
    "CL": (CLASS_COMMODITIES, SECTOR_ENERGY, "WTI crude oil"),
    "BZ": (CLASS_COMMODITIES, SECTOR_ENERGY, "Brent crude oil"),
    "NG": (CLASS_COMMODITIES, SECTOR_ENERGY, "natural gas"),
    "RB": (CLASS_COMMODITIES, SECTOR_ENERGY, "RBOB gasoline"),
    "HO": (CLASS_COMMODITIES, SECTOR_ENERGY, "heating oil"),
    "ZC": (CLASS_COMMODITIES, SECTOR_AGRICULTURE, "corn"),
    "ZW": (CLASS_COMMODITIES, SECTOR_AGRICULTURE, "wheat"),
    "ZS": (CLASS_COMMODITIES, SECTOR_AGRICULTURE, "soybeans"),
    "SB": (CLASS_COMMODITIES, SECTOR_AGRICULTURE, "sugar"),
    "LE": (CLASS_COMMODITIES, SECTOR_LIVESTOCK, "live cattle"),
    "HE": (CLASS_COMMODITIES, SECTOR_LIVESTOCK, "lean hogs"),
    "ES": (CLASS_INDICES, "", "S&P 500 index"),
    "NQ": (CLASS_INDICES, "", "Nasdaq-100 index"),
    "YM": (CLASS_INDICES, "", "Dow Jones Industrial Average"),
    "RTY": (CLASS_INDICES, "", "Russell 2000 index"),
}

USD = "USD"

#: The contract form one listing takes. ISO 10962, the CFI standard, sorts a
#: financial product by the instrument it is rather than by its underlying, so
#: the form is a property of the listing and the class belongs to what the
#: listing is written on.
FORM_SPOT = "spot"
FORM_EQUITY = "equity"
FORM_ETF = "etf"
FORM_FUTURE = "future"
FORM_PERPETUAL = "perpetual future"
FORM_INDEX = "index"

#: The words a row and an offer draw for each ``FORM_`` key.
FORM_LABELS: dict[str, str] = {
    FORM_SPOT: "spot",
    FORM_EQUITY: "equity",
    FORM_ETF: "ETF",
    FORM_FUTURE: "future",
    FORM_PERPETUAL: "perpetual",
    FORM_INDEX: "index",
}

#: The forms a contract row ``futures_listings`` reads takes.
CONTRACT_FORMS: frozenset[str] = frozenset({FORM_FUTURE, FORM_PERPETUAL})


@dataclass(frozen=True)
class AssetListing:
    """One asset a sector holds, with the venue and ticker carrying it.

    ``quote`` is the currency the venue prices ``ticker`` in, which
    ``YahooChartAdapter.fetch_chunk`` checks its answer against; ``volumed``
    says whether ``venue`` sends a volume figure on ``ticker``'s bars;
    ``served`` is the venue's own timeframe table when the row was read off
    one; ``sector`` the sector, or a stock's group, the row is filed under;
    ``form`` the contract form the row takes, drawn by ``form_label``;
    ``underlying`` what the row is written on, answered by ``underlying_name``;
    and ``profile`` a stock's ``StockProfile``, which ``grouped`` writes.
    """

    symbol: str
    quote: str = USD
    venue: str = NO_VENUE
    ticker: str = ""
    volumed: bool = True
    served: tuple = ()
    sector: str = ""
    form: str = FORM_SPOT
    underlying: str = ""
    asset_class: str = ""
    # ata_spm.untradeable_markets reads this; None is a row read off a source
    # publishing no order rules.
    rules: Optional[MarketRules] = None
    profile: Optional[StockProfile] = None
    source: str = ""

    @property
    def listed(self) -> bool:
        """True when ``venue`` and ``ticker`` both name something."""
        return bool(self.venue) and bool(self.ticker)

    @property
    def form_label(self) -> str:
        """The word ``FORM_LABELS`` draws for this row's ``form``."""
        return FORM_LABELS.get(self.form, self.form)

    @property
    def underlying_name(self) -> str:
        """``underlying`` while the row carries one, else ``symbol``."""
        return self.underlying or self.symbol

    def serves(self, timeframe: Any) -> bool:
        """True when ``venue`` answers candles on ``timeframe``: ``served``
        while the row carries a table, else ``VENUE_TIMEFRAMES``."""
        if self.served:
            return str(timeframe) in self.served
        return str(timeframe) in VENUE_TIMEFRAMES.get(self.venue, ())


def _yahoo_fx(symbol: str) -> AssetListing:
    """One currency pair as the ``VENUE_YAHOO`` ticker spelling it.

    ``volumed`` is False: ``MAP_SOURCES`` records volume 0 on every bar.
    """
    base, _, quote = symbol.partition("/")
    return AssetListing(
        symbol=symbol,
        quote=quote,
        venue=VENUE_YAHOO,
        ticker=f"{base}{quote}=X",
        volumed=False,
        form=FORM_SPOT,
    )


#: The seven pairs holding USD, the highest liquidity tier.
FOREX_MAJOR: tuple[AssetListing, ...] = tuple(
    _yahoo_fx(one)
    for one in (
        "EUR/USD",
        "USD/JPY",
        "GBP/USD",
        "USD/CHF",
        "AUD/USD",
        "NZD/USD",
        "USD/CAD",
    )
)

#: The major currencies other than USD, in the order a cross names them.
CROSS_ORDER: tuple[str, ...] = ("EUR", "GBP", "AUD", "NZD", "CAD", "CHF", "JPY")

#: Every cross of two ``CROSS_ORDER`` currencies, the tier holding no USD.
FOREX_MINOR: tuple[AssetListing, ...] = tuple(
    _yahoo_fx(f"{base}/{quote}")
    for at, base in enumerate(CROSS_ORDER)
    for quote in CROSS_ORDER[at + 1 :]
)

#: A major against a smaller economy. No pair is named for this tier yet.
FOREX_EXOTIC: tuple[AssetListing, ...] = ()

#: The four spot pairs, quoted per troy ounce. ``VENUE_YAHOO`` answers 404
#: for every spelling of all four, measured 2026-09-09.
METALS_SPOT: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, form=FORM_SPOT)
    for one in ("XAU/USD", "XAG/USD", "XPT/USD", "XPD/USD")
)

#: The listed instrument for each ``METALS_SPOT`` metal: a fund holding the
#: metal, priced in dollars, with no expiry and no contract roll.
METALS_PHYSICAL: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, venue=VENUE_YAHOO, ticker=one, form=FORM_ETF)
    for one in ("GLD", "SLV", "PPLT", "PALL")
)

#: The listed instrument for each base metal, a fund of the same kind: CPER
#: for copper and DBB for aluminium, zinc and copper together.
METALS_BASE: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, venue=VENUE_YAHOO, ticker=one, form=FORM_ETF)
    for one in ("CPER", "DBB")
)

#: The listed instrument for each petroleum product: a fund priced in
#: dollars whose shares carry no expiry, so its chart is one series.
ENERGY_PETROLEUM: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, venue=VENUE_YAHOO, ticker=one, form=FORM_ETF)
    for one in ("USO", "BNO", "UGA")
)

#: The listed instrument for natural gas, a fund of the same kind.
ENERGY_GAS: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, venue=VENUE_YAHOO, ticker=one, form=FORM_ETF)
    for one in ("UNG",)
)

#: The names the commodities map already carries, kept off the stocks map.
_MAPPED_FUNDS: frozenset[str] = frozenset(
    one.symbol for one in METALS_PHYSICAL + METALS_BASE + ENERGY_PETROLEUM + ENERGY_GAS
)

#: The operator's RA portfolio equities, every non-crypto ``SYMBOLS`` name
#: no other map carries, on ``VENUE_YAHOO`` in ``SYMBOLS`` order.
STOCKS_PORTFOLIO: tuple[AssetListing, ...] = tuple(
    AssetListing(symbol=one, quote=USD, venue=VENUE_YAHOO, ticker=one, form=FORM_EQUITY)
    for one in SYMBOLS
    if one not in CRYPTO_SYMBOLS and one not in _MAPPED_FUNDS
)


#: The source a ``MAPS`` row names, the rows written into this module.
FIXED_ROWS_SOURCE = "fixed rows"
#: The source each press-time row names, which its walked line and its order line read.
SCREENER_ROWS_SOURCE = "Yahoo most_actives screener"
FUND_ROWS_SOURCE = "Yahoo Commodity ETFs screener"
VENUE_PRODUCTS_FORMAT = "{venue} product list"
VENUE_CONTRACTS_FORMAT = "{venue} contract markets"


def _under(sector: str, rows: tuple[AssetListing, ...]) -> tuple[AssetListing, ...]:
    """``rows`` each carrying ``sector`` as the sector this map lists it under.

    ``ata_spm.sector_key_of`` reads the field back, so a scan of a sector named
    as an earlier taxonomy named it is labelled by the sector holding it.
    """
    return tuple(replace(one, sector=sector, source=FIXED_ROWS_SOURCE) for one in rows)


MAPS: dict[str, dict[str, tuple[AssetListing, ...]]] = {
    CLASS_FOREX: {
        SECTOR_MAJOR: _under(SECTOR_MAJOR, FOREX_MAJOR),
        SECTOR_MINOR: _under(SECTOR_MINOR, FOREX_MINOR),
        SECTOR_EXOTIC: _under(SECTOR_EXOTIC, FOREX_EXOTIC),
    },
    CLASS_COMMODITIES: {
        SECTOR_ENERGY: _under(SECTOR_ENERGY, ENERGY_PETROLEUM + ENERGY_GAS),
        SECTOR_INDUSTRIAL_METALS: _under(SECTOR_INDUSTRIAL_METALS, METALS_BASE),
        SECTOR_PRECIOUS_METALS: _under(
            SECTOR_PRECIOUS_METALS, METALS_SPOT + METALS_PHYSICAL
        ),
        SECTOR_AGRICULTURE: (),
        SECTOR_LIVESTOCK: (),
    },
    CLASS_STOCKS: {SECTOR_PORTFOLIO: _under(SECTOR_PORTFOLIO, STOCKS_PORTFOLIO)},
}

#: Why one class's declared sectors hold no listed market. ``ticker_note``
#: reads it beside ``unlisted_sectors``, so a sector the standard names and
#: this map cannot fill says so under the field instead of drawing nothing.
SECTOR_ABSENCE: dict[str, str] = {
    CLASS_FOREX: "the map names none, and a forex scan reads them from the ECB's currencies",
    CLASS_COMMODITIES: (
        "the map names no fund for them, and a commodities scan adds only "
        "Yahoo's broad commodity funds and the venue's contracts"
    ),
}

#: The standard naming the instrument categories a listing's ``form`` spells.
#: ``MAP_SOURCES`` cites it for the contract-form point and every class record
#: below reads against it.
FORM_SOURCE = (
    "ISO 10962, the CFI standard, https://www.iso.org/standard/81140.html. It "
    "sorts a financial product into six categories -- equities, debt, "
    "entitlements, options, futures and other -- so a future is an instrument "
    "category and not an asset class. A futures contract is written on an "
    "underlying and that underlying carries the asset class, which is why "
    "AssetListing.form holds the contract form and futures_placement reads "
    "each product's own underlying for its class and its sector."
)

#: The organisation behind one non-crypto listing, by the map's own symbol: the
#: operating company for an equity, the issuer for a fund share, and the
#: currency's issuing central bank for a pair, keyed on the base currency.
#: ``organisation_site`` reads it, and ``logo_candidates`` and ``organisation_page``
#: build their addresses from the same domain, so one entry answers the mark and
#: the way out together.
ORGANISATION_SITES: dict[str, str] = {
    "GLD": "www.spdrgoldshares.com",
    "SLV": "ishares.com",
    "PPLT": "www.abrdn.com",
    "PALL": "www.abrdn.com",
    "CPER": "uscfinvestments.com",
    "DBB": "invesco.com",
    "USO": "uscfinvestments.com",
    "BNO": "uscfinvestments.com",
    "UGA": "uscfinvestments.com",
    "UNG": "uscfinvestments.com",
    "USD": "federalreserve.gov",
    "EUR": "ecb.europa.eu",
    "JPY": "boj.or.jp",
    "GBP": "www.bankofengland.co.uk",
    "CHF": "snb.ch",
    "AUD": "rba.gov.au",
    "NZD": "rbnz.govt.nz",
    "CAD": "bankofcanada.ca",
    "AAPL": "apple.com",
    "AGG": "ishares.com",
    "AMC": "amctheatres.com",
    "AMD": "amd.com",
    "AMZN": "amazon.com",
    "ARKF": "ark-funds.com",
    "ARKG": "ark-funds.com",
    "ARKK": "ark-funds.com",
    "ARKW": "ark-funds.com",
    "BABA": "alibabagroup.com",
    "BIDU": "baidu.com",
    "BND": "vanguard.com",
    "COIN": "coinbase.com",
    "CVNA": "carvana.com",
    "DKNG": "draftkings.com",
    "GME": "gamestop.com",
    "GOOGL": "abc.xyz",
    "IEF": "ishares.com",
    "IWM": "ishares.com",
    "JD": "www.jd.com",
    "KOSS": "koss.com",
    "MCHI": "ishares.com",
    "META": "meta.com",
    "MSFT": "microsoft.com",
    "NIO": "nio.com",
    "NVDA": "nvidia.com",
    "OPEN": "opendoor.com",
    "PLTR": "palantir.com",
    "PRNT": "ark-funds.com",
    "PTON": "onepeloton.com",
    "QQQ": "invesco.com",
    "ROKU": "roku.com",
    "SNDL": "sndl.com",
    "SOFI": "sofi.com",
    "SPY": "ssga.com",
    "TDOC": "teladochealth.com",
    "TIP": "ishares.com",
    "TLT": "ishares.com",
    "TSLA": "tesla.com",
    "UWMC": "uwm.com",
    "VNQ": "vanguard.com",
    "XLU": "sectorspdrs.com",
    "ZM": "zoom.com",
}

#: The ``STOCKS_PORTFOLIO`` tickers whose company no longer trades, so no
#: organisation publishes a mark for them: Bed Bath & Beyond, Churchill Capital
#: IV, Express, and Social Capital Hedosophia VI. ``logo_absence`` names them.
DELISTED_TICKERS: frozenset[str] = frozenset({"BBBY", "CCIV", "EXPR", "IPOF"})

#: The ``METALS_SPOT`` symbols, a metal quoted per troy ounce rather than a
#: share in anything. ``logo_absence`` reads it.
UNISSUED_SYMBOLS: frozenset[str] = frozenset(
    {"XAU/USD", "XAG/USD", "XPT/USD", "XPD/USD"}
)

#: The ``ORGANISATION_SITES`` domains that are a trading venue or a broker:
#: Coinbase Global for COIN and SoFi Technologies for SOFI. ``logo_candidates``
#: and ``organisation_page`` answer nothing for these, so no logo read ever
#: reaches a venue.
VENUE_DOMAINS: frozenset[str] = frozenset({"coinbase.com", "sofi.com"})

#: Why one listing resolves no mark. A metal has no issuer; a company that no
#: longer trades publishes nothing; a listing holding no domain has no site to
#: read one from; and a venue's own domain is never read.
NO_ISSUER_REASON = (
    "{symbol} is a metal quote with no issuer, so no organisation publishes a mark"
)
NO_COMPANY_REASON = "{symbol} no longer trades, so no organisation publishes a mark"
NO_DOMAIN_REASON = "no web address is held for {symbol}, so its own mark cannot be read"
VENUE_DOMAIN_REASON = (
    "{symbol} is the venue {domain}, which this platform never reads a mark from"
)

#: The organisation's own site, the address a logo click opens.
ORGANISATION_URL_FORMAT = "https://{domain}"

#: What ``organisation_page`` logs when ``openable_url`` refuses the address it
#: built from ``ORGANISATION_URL_FORMAT``.
ORGANISATION_PAGE_REFUSED_LOG = "ata asset maps: %s's page at %s does not open: %s"

#: The two standard locations an organisation serves its own mark at, asked in
#: this order: the touch icon carries the higher fidelity and the second is the
#: default every browser already asks for.
ORGANISATION_ICON_FORMATS: tuple[str, ...] = (
    "https://{domain}/apple-touch-icon.png",
    "https://{domain}/favicon.ico",
)

#: Where the non-crypto organisation domains came from, and what each one does
#: not answer.
SITE_SOURCES = (
    "The 10 fund tickers name their own issuer: State Street's SPDR Gold "
    "Shares for GLD, BlackRock's iShares Silver Trust for SLV, abrdn for PPLT "
    "and PALL, Invesco for DBB, and United States Commodity Funds for CPER, "
    "USO, BNO, UGA and UNG. The 8 currencies name their issuing central bank, "
    "which ISO 4217 assigns one of to each code. Each mark is read from the "
    "organisation's own domain at the two standard icon locations, so no "
    "third-party logo service is contacted and no key and no on-screen "
    "attribution is required; three keyless ticker-keyed services were read "
    "and every one of them wanted a publishable token, an on-screen "
    "attribution link, or a domain rather than a ticker. "
    "OVERTAKEN, the two sentences that followed here: 'NOT PROVEN LIVE: no icon "
    "address above was fetched, because this unit's one permitted logo fetch "
    "went to the crypto record's own address. WHAT IS NOT ANSWERED: the four "
    "METALS_SPOT pairs, which are metal quotes and have no issuer; and every "
    "STOCKS_PORTFOLIO equity's mark, because a company's own domain is not a "
    "fact this repository holds for a ticker.' "
    "The 43 STOCKS_PORTFOLIO domains added 2026-09-26 name the company or the "
    "fund issuer the ticker belongs to: the operating company for an equity, and "
    "BlackRock's iShares, Vanguard, Invesco, ARK Invest, State Street Global "
    "Advisors and Select Sector SPDRs for a fund share. PROVEN LIVE 2026-09-26, "
    "each read once through the guarded fetch and each kept file read back off "
    "disk: apple.com answered a 4,506-byte PNG, microsoft.com an 843-byte JPEG, "
    "nvidia.com a 25,214-byte ICO at its second location, roku.com a 4,342-byte "
    "PNG, and koss.com a 2,997-byte PNG at the address its own page declares. "
    "nvidia.com/apple-touch-icon.png answered 200 and was not an image, and the "
    "signature check refused it. gamestop.com answered neither location: its "
    "certificate chain does not verify, and no verification was relaxed to get "
    "past it. NOT PROVEN LIVE: the other 38 domains, because 12 reads was this "
    "unit's whole bound; and coinbase.com and sofi.com specifically, which were "
    "not read at all because that unit may not contact a venue or a broker. "
    "The public company register was read once for a company's own web address "
    "and does not hold one: data.sec.gov answered website and investorWebsite "
    "both empty for Apple Inc., so the association is held here rather than "
    "looked up. WHAT IS NOT ANSWERED: the four METALS_SPOT pairs, named by "
    "UNISSUED_SYMBOLS, and the four DELISTED_TICKERS companies; logo_absence "
    "answers each with its own reason. "
    "ADDED 2026-09-26, read live through the logo library's fill: apple.com "
    "answered a 4,506-byte PNG and microsoft.com an 843-byte JPEG at the first "
    "location, nvidia.com a 25,214-byte ICO at the second. Two domains answered "
    "nothing and neither was worked around: spdrgoldshares.com answered HTTP 530 "
    "at both icon locations and at the favicon-96x96.png its own page declares, "
    "and ecb.europa.eu failed certificate verification at both locations and at "
    "its own page, with no verification relaxed. "
    "The coinbase.com and sofi.com refusal is now held in VENUE_DOMAINS, so "
    "logo_candidates and organisation_page answer nothing for COIN and SOFI and "
    "no logo read can reach a venue. "
    "CORRECTED 2026-09-27, four domains that named a host not serving the site, "
    "each read twice, bare name then www name, with nothing relaxed: "
    "bankofengland.co.uk answered a hostname-mismatch certificate and "
    "www.bankofengland.co.uk a 4,926-byte PNG; spdrgoldshares.com answered HTTP "
    "530 and www.spdrgoldshares.com a 7,043-byte PNG; jd.com answered 686 bytes "
    "of a page and www.jd.com a 25,214-byte ICO; abrdn.com answered an expired "
    "certificate and www.abrdn.com a 1,150-byte ICO at the icons/favicon.ico its "
    "own page declares. Those four carry ten assets: the six GBP pairs, GLD, JD, "
    "PPLT and PALL. "
    "OVERTAKEN, the sentence that followed here: 'STILL UNANSWERED 2026-09-27, "
    "read at both the bare and the www name: amctheatres.com, rbnz.govt.nz and "
    "tesla.com answered HTTP 403 to this platform's own user agent, which was "
    "not changed; alibabagroup.com answered 58,268 bytes of a page at both icon "
    "locations and declares no icon tag; and rba.gov.au, snb.ch, ecb.europa.eu "
    "and gamestop.com failed certificate verification on this machine, with no "
    "verification relaxed.' "
    "CORRECTED 2026-09-27, four of those certificate refusals are a fact about "
    "the reading machine and not about the host: curl verified ecb.europa.eu, "
    "rba.gov.au, snb.ch and gamestop.com on the same machine that refused them, "
    "and Windows fills its root store on demand, so three then answered an icon "
    "to the guarded fetch with no verification relaxed: ecb.europa.eu a "
    "1,150-byte ICO, rba.gov.au a 5,430-byte ICO, snb.ch a 15,086-byte ICO, and "
    "nio.com a 6,328-byte ICO. Those four carry fourteen assets, the seven EUR "
    "pairs, the five AUD pairs, CHF/JPY and NIO. "
    "STILL UNANSWERED 2026-09-27 after a second reading at both names: "
    "amctheatres.com, rbnz.govt.nz and tesla.com answer HTTP 403 to this "
    "platform's own user agent, which was not changed; alibabagroup.com answers "
    "a page at both icon locations and declares no icon tag; and gamestop.com "
    "fails certificate verification, with no verification relaxed. Those five "
    "carry eight assets, AMC, the four NZD pairs, TSLA, BABA and GME."
)

#: What each class's map was built from, and when its tickers were measured.
MAP_SOURCES: dict[str, str] = {
    CLASS_CRYPTO: (
        "Hand-curated asset tags in sector_map.json, read by load_sector_map. "
        "Candles come from the Market Inspector universe scan, or from the "
        "named venue's own candle read. The market list at press time is "
        "every base the named venue's own market table lists as trading "
        "against a dollar quote, less STABLECOIN_DENYLIST, each carrying the "
        "tag sector_map.json gives it; a listed base that does not trade is "
        "named on the order line and never fetched. "
        "A contract on a crypto underlying is not in this class: "
        "futures_placement reads its class off the venue's own record, "
        "contract_class files the row under futures_perps, and its sector is "
        "the tag load_sector_map holds for its root. " + FORM_SOURCE
    ),
    CLASS_FOREX: (
        "At press time forex_list builds the pairs from the currencies the ECB "
        "data API quotes, else from those the ECB daily reference file quotes, "
        "else it walks these fixed pairs: the major and minor pairs whose two "
        "currencies are quoted, and each major against every other quoted "
        "currency as an exotic pair. "
        "Liquidity tiers: major holds USD, minor crosses two majors, exotic "
        "pairs a major with a smaller economy. 28 tickers measured on the "
        "yahoo chart endpoint 2026-09-08, 283 daily rows each. Every daily "
        "bar carries volume 0, so VolumeAnalysis abstains on every pair: "
        "0 of 2,676 bars over 10 pairs, measured 2026-09-09."
    ),
    CLASS_COMMODITIES: (
        "S&P Dow Jones Indices, S&P GSCI methodology, "
        "https://www.spglobal.com/spdji/en/documents/methodologies/"
        "methodology-sp-gsci-quick-guide.pdf. That index makes commodities the "
        "asset class and divides it into five sectors: energy (crude oil, "
        "heating oil, natural gas, gasoline), industrial metals (aluminium, "
        "copper, lead, nickel, zinc), precious metals (gold, silver), "
        "agriculture (wheat, corn, soybeans, sugar) and livestock (lean hogs, "
        "live cattle). MAPS carries those five names. Energy holds the four "
        "petroleum and gas funds, industrial metals the two base-metal funds, "
        "and precious metals the four spot pairs with the four metal funds; "
        "platinum and palladium are placed there by kind, and the index's own "
        "constituents name gold and silver alone. At press time commodity_list "
        "adds the broad commodity funds Yahoo's predefined Commodity ETFs "
        "screener lists, which fund_listings reads. Agriculture and livestock "
        "hold 0 listed markets: the map names no fund for them, and this "
        "map carries no futures because a chart of a futures series joins "
        "contracts at a price nobody traded. sectors_for answers only the "
        "sectors holding a market, so neither is walked or offered; "
        "unlisted_sectors names both under the ticker field with "
        "SECTOR_ABSENCE. "
        "OVERTAKEN 2026-09-24, metals and energy were asset classes and this "
        "record replaces both. The metals record read: 'Spot pairs against "
        "the dollar, quoted per troy ounce. No configured venue lists any of "
        "the four, measured 2026-09-09. The listed instrument for each metal "
        "is the fund holding it, measured the same day: GLD SLV PPLT PALL, "
        "274 daily rows each, every bar carrying volume. The futures GC=F "
        "SI=F PL=F PA=F answer the same window and are not carried: a chart "
        "of them joins contracts at a price nobody traded, and PL=F sends 132 "
        "of 275 bars with volume 0. The base metals under the same rule, "
        "measured 2026-09-20: CPER for copper and DBB for aluminium, zinc and "
        "copper together, 250 daily rows each, the last complete daily bar "
        "carrying volume; the notes JJN JJU JJT LD for nickel, aluminium, tin "
        "and lead answered HTTP 404, so no listed instrument carries any of "
        "those four alone.' "
        "The energy record read: 'S&P GSCI groups energy as petroleum and "
        "natural gas. The listed instrument for each product is the fund "
        "holding it, measured on the yahoo chart endpoint 2026-09-15: USO for "
        "WTI crude, BNO for Brent crude, UGA for gasoline, UNG for natural "
        "gas, 252 daily rows each, every bar carrying volume. The futures "
        "CL=F BZ=F NG=F answer the same window and are not carried: a chart "
        "of them joins contracts at a price nobody traded. UHN, the heating "
        "oil fund, answered 0 rows, so no listed instrument carries heating "
        "oil; read again 2026-09-20 it answered HTTP 404 on every timeframe, "
        "and no fund holding gasoil is listed, so the class stays at the four "
        "funds.' Every ticker and every figure both records measured is "
        "unchanged: this unit contacted no venue and re-measured nothing. The "
        "readings above are what the 14 markets were last read at."
    ),
    CLASS_STOCKS: (
        "At press time stock_list reads Yahoo's predefined most_actives "
        "screener, unauthenticated, up to 250 US equities ranked by "
        "regularMarketVolume, then every stock the named venue's own product "
        "records list, then every other stock the SEC ticker and exchange file "
        "https://www.sec.gov/files/company_tickers_exchange.json names, or "
        "Nasdaq Trader's symbol directory names where the SEC refuses, ETFs "
        "and test issues left out. "
        "stock_groups.grouped files each stock "
        "under one of 11 groups named in plain words, from the industry code "
        "the SEC publishes for its company at https://data.sec.gov/submissions/ "
        "through the ticker file https://www.sec.gov/files/company_tickers.json, "
        "checked against the sector the quote names where it names one. No "
        "request goes to the SEC until the Settings User tab holds an SEC "
        "contact. The quote's marketCap gives the size band FINRA publishes, "
        "its priceToBook the style, and its dividend rates the dividend. When "
        "every source refuses or answers no stock, the list is "
        "STOCKS_PORTFOLIO, grouped the same way: the operator's RA portfolio "
        "equities from src/simulator/portfolios.py, every non-crypto SYMBOLS "
        "name the commodities class's maps do not carry, on the yahoo chart "
        "endpoint in SYMBOLS order."
    ),
    RETIRED_CLASS_DERIVATIVES: (
        "The contract markets of the one venue the press names, read at press "
        "time by futures_listings through that venue's own reads: its signed-in "
        "connector's market table where one is in reach, its public reads where "
        "none is, and the second contract API a per-venue record in the venue "
        "layer names. A contract the venue marks listed and trading is kept, "
        "ranked by the venue's own 24 h quote volume where its ticker read "
        "carries one. " + FORM_SOURCE + " Each product carries FORM_FUTURE or "
        "FORM_PERPETUAL as its form, is placed under the class of its "
        "underlying by futures_placement, which reads NON_CRYPTO_ROOTS for a "
        "root the venue's record names and the venue's own sector record "
        "otherwise, and is filed by contract_class. A root no table resolves "
        "is placed nowhere, held in _FUTURES_UNPLACED, and counted on the order "
        "line through MarketOrder.unplaced."
    ),
}

#: What the two deployability questions answer for one class or sector.
#: ``reachable`` is whether a retail trader can reach the market from home at
#: all, in law and market structure; ``wired`` is whether this program has a
#: venue that can place an order on it. ATA-SPM scans either way.
DEPLOY_CHARTS_ONLY = "charts only"
DEPLOY_BOT_READY = "bot ready"
DEPLOY_NOT_RETAIL = "charts only, not retail"
DEPLOY_LINE_FORMAT = (
    "{name}: reachable from home {reachable} -- {reason}; venue wired "
    "{wired} -- {wired_reason}"
)
DEPLOY_YES = "yes"
DEPLOY_NO = "no"


@dataclass(frozen=True)
class Deployability:
    """The two answers one class or sector gives about being traded.

    ``reachable`` says whether a retail trader can reach the market from home
    at all and ``reason`` why; ``wired`` says whether this program has a venue
    that can place an order on it and ``wired_reason`` why; ``badge`` is the
    word a row draws and ``line`` the sentence an order line carries.
    """

    reachable: bool
    reason: str
    wired: bool
    wired_reason: str

    @property
    def badge(self) -> str:
        """``DEPLOY_BOT_READY``, ``DEPLOY_CHARTS_ONLY`` or ``DEPLOY_NOT_RETAIL``."""
        if not self.reachable:
            return DEPLOY_NOT_RETAIL
        return DEPLOY_BOT_READY if self.wired else DEPLOY_CHARTS_ONLY

    def line(self, name: Any) -> str:
        """``DEPLOY_LINE_FORMAT`` filled for ``name``, both answers apart."""
        return DEPLOY_LINE_FORMAT.format(
            name=name,
            reachable=DEPLOY_YES if self.reachable else DEPLOY_NO,
            reason=self.reason,
            wired=DEPLOY_YES if self.wired else DEPLOY_NO,
            wired_reason=self.wired_reason,
        )


#: What every live asset class answers. No class outside crypto has a venue
#: this program can place an order through: VENUE_YAHOO is a quote source and
#: the equities layer is unbuilt.
CLASS_DEPLOYABILITY: dict[str, Deployability] = {
    CLASS_CRYPTO: Deployability(
        reachable=True,
        reason="a retail account on a crypto venue takes orders over its API",
        wired=True,
        wired_reason="the venue's own connector is the one the live bots trade on",
    ),
    CLASS_STOCKS: Deployability(
        reachable=True,
        reason="a retail broker account takes equity orders over its API",
        wired=False,
        wired_reason=(
            "no broker connector is reachable from the running program and "
            "VENUE_YAHOO is a quote source, not a broker"
        ),
    ),
    CLASS_COMMODITIES: Deployability(
        reachable=True,
        reason="every listed row is an ETF share a retail broker account buys",
        wired=False,
        wired_reason="the same missing broker connector as the stocks class",
    ),
    CLASS_FOREX: Deployability(
        reachable=True,
        reason="a retail account at a registered FX dealer takes spot orders",
        wired=False,
        wired_reason="no FX dealer connector exists and VENUE_YAHOO only quotes",
    ),
}

#: What one sector answers where its own reading differs from its class's.
#: A sector absent here takes its class's answer through ``deployability``.
SECTOR_DEPLOYABILITY: dict[tuple, Deployability] = {
    (CLASS_COMMODITIES, SECTOR_PRECIOUS_METALS): Deployability(
        reachable=True,
        reason=(
            "the four METALS_PHYSICAL funds are ETF shares a retail broker "
            "account buys, while the four METALS_SPOT rows carry NO_VENUE and "
            "no dealer quote reaches them through this program"
        ),
        wired=False,
        wired_reason="the same missing broker connector as the stocks class",
    ),
}

#: What one contract form answers wherever the form decides rather than the
#: class. A futures row is reachable at the venue listing it and no order path
#: reaches it from here.
FORM_DEPLOYABILITY: dict[str, Deployability] = {
    FORM_FUTURE: Deployability(
        reachable=True,
        reason="the venue listing the contract publishes it for trading on its own API",
        wired=False,
        wired_reason=(
            "no module reads a contract position from its venue, so no bot "
            "deploys on a contract market"
        ),
    ),
}
FORM_DEPLOYABILITY[FORM_PERPETUAL] = FORM_DEPLOYABILITY[FORM_FUTURE]

#: ``futures_placement`` files every contract on a crypto underlying here.
CLASS_DEPLOYABILITY[CLASS_FUTURES_PERPS] = FORM_DEPLOYABILITY[FORM_FUTURE]

#: What a row carrying ``NO_VENUE`` answers. ``METALS_SPOT`` is the only such
#: listing tuple and no configured venue quotes any of its four pairs.
UNVENUED_DEPLOYABILITY = Deployability(
    reachable=False,
    reason=(
        "the row carries NO_VENUE, so no quote and no order route reaches it "
        "through this program"
    ),
    wired=False,
    wired_reason="no venue is named on the row at all",
)


def deployability(asset_class: Any, sector: Any = "") -> Deployability:
    """What one class, or one sector inside it, answers about being traded.

    ``SECTOR_DEPLOYABILITY`` answers first where it holds the pair, else
    ``CLASS_DEPLOYABILITY``; a class neither holds reads as unreachable.
    """
    key = asset_class_named(asset_class)
    held = SECTOR_DEPLOYABILITY.get((key, str(sector).strip().lower()))
    if held is not None:
        return held
    return CLASS_DEPLOYABILITY.get(
        key,
        Deployability(
            reachable=False,
            reason="no class record names this name",
            wired=False,
            wired_reason="no venue is declared for it",
        ),
    )


def deployability_line(asset_class: Any, sector: Any = "") -> str:
    """``Deployability.line`` for one class, or for one sector inside it."""
    name = (
        f"{asset_class_named(asset_class)} / {sector}"
        if sector
        else str(asset_class_named(asset_class))
    )
    return deployability(asset_class, sector).line(name)


def listing_deployability(listing: Any, asset_class: Any = "") -> Deployability:
    """What one row answers: its venue first, then its form, then its sector.

    A row carrying no venue reads ``UNVENUED_DEPLOYABILITY`` and a futures row
    reads ``FORM_DEPLOYABILITY``, so a market the class can trade and a market
    it cannot are told apart on the row itself.
    """
    if listing is None:
        return deployability(asset_class)
    if not getattr(listing, "listed", False):
        return UNVENUED_DEPLOYABILITY
    held = FORM_DEPLOYABILITY.get(str(getattr(listing, "form", "")))
    if held is not None:
        return held
    return deployability(asset_class, getattr(listing, "sector", ""))


def deployability_badge(listing: Any, asset_class: Any = "") -> str:
    """The word one listing's row draws, from ``listing_deployability``."""
    return listing_deployability(listing, asset_class).badge


def exchange_listing(
    symbol: Any,
    venue: Any = NO_VENUE,
    served: Any = (),
    sector: str = "",
    source: str = "",
) -> AssetListing:
    """One crypto name as ``venue``'s row, carrying ``served`` timeframes, its ``sector`` tag and its ``source``."""
    name = str(symbol)
    return AssetListing(
        symbol=name,
        quote=USD,
        venue=str(venue or NO_VENUE),
        ticker=name,
        form=FORM_SPOT,
        asset_class=CLASS_CRYPTO,
        served=tuple(str(one) for one in served or ()),
        sector=sector,
        source=source,
    )


def sectors_for(asset_class: Any) -> tuple[str, ...]:
    """The sector names one class carries a listed market for.

    A sector ``MAPS`` declares and holds no row for is left out, so no walk
    and no ticker offer reaches one; ``unlisted_sectors`` names those instead.
    """
    held = MAPS.get(asset_class_named(asset_class), {})
    return tuple(name for name, rows in held.items() if rows)


def unlisted_sectors(asset_class: Any) -> tuple[str, ...]:
    """The sector names one class declares and holds no listed market for.

    ``SECTOR_ABSENCE`` says why the class holds none, and ``ticker_note``
    draws both under the ticker field.
    """
    held = MAPS.get(asset_class_named(asset_class), {})
    return tuple(name for name, rows in held.items() if not rows)


def sector_absence(asset_class: Any) -> str:
    """Why one class's ``unlisted_sectors`` hold no listed market, empty for none."""
    return SECTOR_ABSENCE.get(asset_class_named(asset_class), "")


def organisation_site(symbol: Any) -> str:
    """The ``ORGANISATION_SITES`` domain one listing holds, empty for a name holding none.

    A pair keys on its base currency.
    """
    asked = str(symbol).strip().upper()
    base, separator, _ = asked.partition("/")
    return ORGANISATION_SITES.get(base if separator else asked, "")


def logo_candidates(symbol: Any) -> tuple[str, ...]:
    """Every ``ORGANISATION_ICON_FORMATS`` address one listing's mark is served at, best first.

    A ``VENUE_DOMAINS`` domain answers no address, so no read reaches a venue.
    """
    domain = organisation_site(symbol)
    if not domain or domain in VENUE_DOMAINS:
        return ()
    return tuple(one.format(domain=domain) for one in ORGANISATION_ICON_FORMATS)


def organisation_page(symbol: Any) -> str:
    """One listing's own site, empty for a name holding no ``ORGANISATION_SITES`` domain."""
    domain = organisation_site(symbol)
    if not domain or domain in VENUE_DOMAINS:
        return ""
    address, refused = openable_url(ORGANISATION_URL_FORMAT.format(domain=domain))
    if not address:
        logger.warning(ORGANISATION_PAGE_REFUSED_LOG, symbol, domain, refused)
    return address


def logo_absence(symbol: Any) -> str:
    """Why one listed name resolves no mark, empty for one that resolves a mark."""
    if logo_candidates(symbol):
        return ""
    asked = str(symbol).strip().upper()
    venue = organisation_site(symbol)
    if venue in VENUE_DOMAINS:
        return VENUE_DOMAIN_REASON.format(symbol=asked, domain=venue)
    if asked in UNISSUED_SYMBOLS:
        return NO_ISSUER_REASON.format(symbol=asked)
    if asked in DELISTED_TICKERS:
        return NO_COMPANY_REASON.format(symbol=asked)
    if listing_of(symbol) is not None:
        return NO_DOMAIN_REASON.format(symbol=asked)
    return ""


def _is_crypto(symbol: Any, asset_class: Any) -> bool:
    """True when one name carries ``CLASS_CRYPTO``, and when no map lists it."""
    named = asset_class_named(asset_class)
    if named == CLASS_CRYPTO:
        return True
    if named != NO_ASSET_CLASS:
        return False
    return listing_of(symbol) is None


def asset_logo(
    symbol: Any,
    asset_class: Any = "",
    cache: Optional[LogoCache] = None,
    folder: str = "",
) -> LogoAnswer:
    """One asset's kept logo file, or a ``LogoAnswer`` naming what it has none for.

    A listing with an ``organisation_site`` reads that organisation's icon
    addresses and then the icon its own page declares, a crypto name reads
    ``AssetManager.logo_candidates``, and every other listing answers the reason
    ``logo_absence`` gives with no address fetched.
    """
    held = cache if cache is not None else _LOGOS
    addresses = logo_candidates(symbol)
    if not addresses and _is_crypto(symbol, asset_class):
        manager = AssetManager(held.cache_dir)
        return held.resolve(
            symbol,
            manager.logo_candidates(symbol),
            no_source_reason=manager.coin_index_reason(symbol),
            folder=folder,
        )
    return held.resolve(
        symbol,
        addresses,
        page_url=organisation_page(symbol),
        no_source_reason=logo_absence(symbol),
        folder=folder,
    )


def sector_named(sector: Any, asset_class: Any) -> str:
    """The key one class's map holds for a given sector name, empty for none.

    A name the map holds answers itself without regard to case or spaces, and
    a ``RETIRED_SECTORS`` name answers the key its markets moved to.
    """
    held = MAPS.get(asset_class_named(asset_class), {})
    asked = str(sector).strip().lower()
    if asked in held:
        return asked
    moved = RETIRED_SECTORS.get(asked, "")
    return moved if moved in held else ""


def listings_for(sector: Any, asset_class: Any) -> tuple[AssetListing, ...]:
    """The rows one named sector holds, matched without regard to case.

    ``asset_class_named`` and ``sector_named`` resolve the pair, so a class or
    a sector named as an earlier taxonomy named it still answers its markets.
    """
    held = MAPS.get(asset_class_named(asset_class), {})
    return held.get(sector_named(sector, asset_class), ())


def listing_of(symbol: Any) -> Optional[AssetListing]:
    """The ``MAPS`` row for one symbol, else a press-time list read's row, else a ``futures_listings`` row, else None."""
    asked = str(symbol).strip().upper()
    for sectors in MAPS.values():
        for rows in sectors.values():
            for one in rows:
                if one.symbol.upper() == asked:
                    return one
    return _READ_ROWS.get(asked) or _FUTURES.get(asked)


def portfolio_listings() -> list:
    """The stocks rows ``MAPS`` holds, each filed by ``grouped`` under its stock group."""
    held = [
        one
        for sector in sectors_for(CLASS_STOCKS)
        for one in listings_for(sector, CLASS_STOCKS)
    ]
    return grouped(held, {}, SCREENER_TIMEOUT_S)


def futures_tickers(asset_class: Any = "") -> list:
    """The symbols the last ``futures_listings`` read admitted, sorted.

    An ``asset_class`` narrows the answer to the products ``futures_placement``
    put under that class; the default answers every admitted product.
    """
    key = asset_class_named(asset_class) if asset_class else ""
    if not key:
        return sorted(_FUTURES)
    return sorted(name for name, one in _FUTURES.items() if one.asset_class == key)


def futures_of_class(asset_class: Any) -> list:
    """The rows the last ``futures_listings`` read put under one class."""
    key = asset_class_named(asset_class)
    return [one for one in _FUTURES.values() if one.asset_class == key]


def futures_unplaced() -> list:
    """The symbols the last ``futures_listings`` read could place in no class.

    ``futures_placement`` resolved no crypto name, no ``NON_CRYPTO_ROOTS``
    root and no class on the venue's record for each one.
    """
    return sorted(_FUTURES_UNPLACED)


def _root_of(market: dict) -> str:
    """``FUTURES_ROOT_KEY`` off ``FUTURES_DETAILS_KEY``, else the market's base."""
    info = market.get("info") or {}
    details = info.get(FUTURES_DETAILS_KEY) if isinstance(info, dict) else None
    held = details.get(FUTURES_ROOT_KEY) if isinstance(details, dict) else ""
    return str(held or market.get("base") or "").strip().upper()


def _crypto_sector(root: str) -> str:
    """The sector tag ``load_sector_map`` holds for one crypto root, else empty."""
    from .topology_proposals import load_sector_map

    try:
        held = load_sector_map()
    except Exception as exc:  # noqa: BLE001 - the map is operator-editable
        logger.debug(SECTOR_MAP_READ_LOG, exc)
        return ""
    return str(held.get(root, "")).lower()


def futures_placement(market: dict, venue: Any = NO_VENUE) -> tuple[str, str, str]:
    """The underlying, the asset class and the sector one contract market takes.

    A crypto root ``CRYPTO_SYMBOLS`` or the sector map holds takes the class
    ``market_asset_class`` reads off ``venue``'s record and the map's tag,
    else its ``NON_CRYPTO_ROOTS`` entry, else the record's own other class.
    """
    root = _root_of(market)
    if not root:
        return "", NO_ASSET_CLASS, ""
    placed = market_asset_class(market, None, str(venue or NO_VENUE))
    crypto = contract_class(CLASS_CRYPTO)
    sector = _crypto_sector(root) if placed == crypto else ""
    if placed == crypto and (root in CRYPTO_SYMBOLS or sector):
        return root, placed, sector
    held = NON_CRYPTO_ROOTS.get(root)
    if held is not None:
        return held[2], contract_class(held[0]), held[1]
    if placed and placed != crypto:
        return root, placed, ""
    return root, NO_ASSET_CLASS, ""


def contract_listing(
    market: dict, venue: Any, served: Any, mode: Any
) -> Optional[AssetListing]:
    """One contract record as the ``AssetListing`` ``futures_listings`` keeps
    on ``venue``, None for one ``futures_placement`` places in no class."""
    symbol = str(market.get("symbol") or "").strip().upper()
    underlying, placed_class, placed_sector = futures_placement(market, venue)
    if not placed_class:
        _FUTURES_UNPLACED[symbol] = underlying
        logger.debug(FUTURES_UNPLACED_LOG, symbol, underlying)
        return None
    return AssetListing(
        symbol=symbol,
        quote=str(market.get("quote") or USD).upper(),
        venue=str(venue),
        ticker=str(market.get("symbol") or ""),
        served=tuple(served),
        sector=placed_sector,
        form=FORM_PERPETUAL if market.get("swap") else FORM_FUTURE,
        underlying=underlying,
        asset_class=placed_class,
        rules=market.get("rules") or market_rules(market, mode, exchange_id=str(venue)),
        source=VENUE_CONTRACTS_FORMAT.format(venue=venue),
    )


def contract_figures(venue: Any, source: Any, rows: Any) -> dict:
    """Each row's 24 h quote volume off ``source``'s ``get_all_tickers`` of the
    rows, none where it refuses or lacks one."""
    reader = getattr(source, "get_all_tickers", None)
    if reader is None:
        return {}
    try:
        tickers = asyncio.run(reader([one.ticker for one in rows])) or {}
    except Exception as exc:
        logger.debug(FUTURES_FIGURES_LOG, venue, exc)
        return {}
    found: dict = {}
    for one in rows:
        figure = row_quote_volume_24h(tickers.get(one.ticker) or {})
        if figure > NO_VOLUME_FIGURE:
            found[one.symbol] = figure
    return found


def futures_listings(reads: Any) -> tuple[list, dict, str]:
    """The contract rows each venue in ``reads`` lists as trading, their
    ``contract_figures`` by symbol, and the refusals where none answered a row.

    Each read empties ``_FUTURES`` and ``_FUTURES_UNPLACED`` first, the first
    venue keeps a symbol two venues list, and no venue named answers
    ``NO_VENUE_TEXT``.
    """
    _FUTURES.clear()
    _FUTURES_UNPLACED.clear()
    if not reads:
        return [], {}, NO_VENUE_TEXT
    rows: list = []
    figures: dict = {}
    refusals: list = []
    for venue, source in dict(reads).items():
        mine, figured, refusal = venue_contracts(venue, source)
        rows.extend(mine)
        figures.update(figured)
        if refusal:
            refusals.append(refusal)
    if not rows:
        return [], {}, REFUSAL_JOIN.join(refusals)
    return rows, figures, ""


def venue_contracts(venue: Any, source: Any) -> tuple[list, dict, str]:
    """The contract rows one venue lists that ``_FUTURES`` holds no row for, their figures, and its refusal."""
    try:
        markets = contract_markets(source)
    except Exception as exc:
        refusal = venue_refusal(str(venue), exc)
        logger.debug(FUTURES_REFUSED_LOG, refusal)
        return [], {}, refusal
    served = exchange_timeframes({venue: source})
    holder = getattr(source, "_ex", None)
    mode = getattr(holder, "precisionMode", CCXT_DECIMAL_PLACES)
    rows: list = []
    for market in markets:
        listing = contract_listing(market, venue, served, mode)
        if listing is not None and listing.symbol not in _FUTURES:
            _FUTURES[listing.symbol] = listing
            rows.append(listing)
    if not rows:
        return [], {}, FUTURES_NONE_FORMAT.format(venue=venue)
    return rows, contract_figures(venue, source, rows), ""


#: The predefined Yahoo screener listing the broad commodity funds, read at press time.
FUND_SCREENER_ID = "COMMODITY_ETFS"
FUND_KIND = "ETF"
FUND_REASON = "ATA-SPM scan: the broad commodity funds Yahoo lists"
SCREENER_PRICE_KEY = "regularMarketPrice"
#: What a list read that answered no row and named no cause is held as.
NO_NAME_TEXT = "it answered no market"
VENUE_NO_EQUITY_FORMAT = "{venue} lists no stock"
#: The eight major currencies, ``USD`` first; each pairs with every other listed currency as exotic.
MAJOR_CURRENCIES: tuple[str, ...] = (USD, *CROSS_ORDER)
PAIR_JOIN = "/"


def _screener_quotes(screen: str, count: int, timeout_s: float) -> list:
    """The quote dicts ``SCREENER_URL`` answers for the predefined screener ``screen``."""
    params = {"scrIds": screen, "count": int(count)}
    request = SafeRequest(f"{SCREENER_URL}?{urllib.parse.urlencode(params)}")
    request.add_header("User-Agent", USER_AGENT)
    with safe_urlopen(request, timeout=timeout_s) as response:
        payload = json.loads(response.read().decode("utf-8"))
    results = ((payload or {}).get("finance") or {}).get("result") or []
    return list((results[0] or {}).get("quotes") or []) if results else []


@dataclass(frozen=True)
class _ScreenAsk:
    """One predefined screener read: its id, the quote type kept, its API log reason, its size."""

    screen: str
    kind: str
    reason: str
    count: int = SCREENER_COUNT


def _record_screen(ask: _ScreenAsk, result: str, start: float, level: str) -> None:
    """One screener read in the API log, with its result, elapsed time and level."""
    get_api_log().record(
        exchange=VENUE_YAHOO,
        action=SCREENER_ACTION,
        reason=ask.reason,
        endpoint=ask.screen,
        params={"count": int(ask.count)},
        result=result,
        elapsed_ms=(time.monotonic() - start) * 1000,
        level=level,
        data_usage=API_DATA_USAGE,
    )


def _screened_quotes(ask: _ScreenAsk, timeout_s: float) -> tuple[dict, str]:
    """Each ``ask.kind`` quote by upper-case symbol in screener order, and the refusal where none came."""
    import http.client

    start = time.monotonic()
    try:
        quotes = _screener_quotes(ask.screen, ask.count, timeout_s)
    except (OSError, ValueError, http.client.HTTPException) as exc:
        refusal = f"{type(exc).__name__}: {exc}"
        logger.debug(SCREENER_REFUSED_LOG, refusal)
        _record_screen(ask, refusal, start, API_LEVEL_WARNING)
        return {}, refusal
    kept: dict = {}
    for quote in quotes:
        if not isinstance(quote, dict):
            continue
        symbol = str(quote.get(SCREENER_SYMBOL_KEY) or "").strip().upper()
        kind = str(quote.get(SCREENER_QUOTE_TYPE_KEY) or ask.kind).upper()
        if symbol and kind == ask.kind and symbol not in kept:
            kept[symbol] = quote
    sectors = {str(one.get(SCREENER_SECTOR_KEY) or "") for one in kept.values()} - {""}
    result = SCREENER_RESULT_FORMAT.format(count=len(kept), sectors=len(sectors))
    _record_screen(ask, result, start, API_LEVEL_SUCCESS if kept else API_LEVEL_WARNING)
    return kept, "" if kept else SCREENER_EMPTY_TEXT


def _quote_figure(held: Any) -> float:
    """``held`` as a finite figure above zero, else ``NO_VOLUME_FIGURE``."""
    try:
        value = float(held or NO_VOLUME_FIGURE)
    except (TypeError, ValueError):
        return NO_VOLUME_FIGURE
    return (
        value if math.isfinite(value) and value > NO_VOLUME_FIGURE else NO_VOLUME_FIGURE
    )


def screener_listings(
    count: int = SCREENER_COUNT, timeout_s: float = SCREENER_TIMEOUT_S
) -> tuple[list, dict, str]:
    """The most_actives stock rows grouped, their volume figures by symbol, and the screener's refusal."""
    ask = _ScreenAsk(SCREENER_ID, SCREENER_EQUITY, SCREENER_REASON, int(count))
    kept, refusal = _screened_quotes(ask, timeout_s)
    if not kept:
        return [], {}, refusal
    rows = [
        replace(
            stock_row(symbol, SCREENER_ROWS_SOURCE),
            sector=str(quote.get(SCREENER_SECTOR_KEY) or ""),
        )
        for symbol, quote in kept.items()
    ]
    figures = {
        symbol: _quote_figure(quote.get(SCREENER_VOLUME_KEY))
        for symbol, quote in kept.items()
    }
    rows = grouped(rows, kept, timeout_s)
    _READ_ROWS.update({one.symbol: one for one in rows})
    return rows, {k: v for k, v in figures.items() if v > NO_VOLUME_FIGURE}, ""


def stock_row(symbol: Any, source: str) -> AssetListing:
    """One US stock as the ``VENUE_YAHOO`` row it charts on, naming the list it came from."""
    name = str(symbol)
    return AssetListing(
        symbol=name,
        quote=USD,
        venue=VENUE_YAHOO,
        ticker=name,
        form=FORM_EQUITY,
        asset_class=CLASS_STOCKS,
        source=source,
    )


def fund_listings(timeout_s: float = SCREENER_TIMEOUT_S) -> tuple[list, dict, str]:
    """The broad commodity funds Yahoo's Commodity ETFs screener lists, their dollar volumes, and its refusal."""
    kept, refusal = _screened_quotes(
        _ScreenAsk(FUND_SCREENER_ID, FUND_KIND, FUND_REASON), timeout_s
    )
    rows = [
        AssetListing(
            symbol=symbol,
            quote=USD,
            venue=VENUE_YAHOO,
            ticker=symbol,
            form=FORM_ETF,
            asset_class=CLASS_COMMODITIES,
            source=FUND_ROWS_SOURCE,
        )
        for symbol in kept
    ]
    figures = {
        symbol: _quote_figure(quote.get(SCREENER_VOLUME_KEY))
        * _quote_figure(quote.get(SCREENER_PRICE_KEY))
        for symbol, quote in kept.items()
    }
    _READ_ROWS.update({one.symbol: one for one in rows})
    return rows, {k: v for k, v in figures.items() if v > NO_VOLUME_FIGURE}, refusal


#: One listed index no walk scans, in the system log: its name, its source's code, the source, why.
INDEX_UNSCANNED_LOG = "index list: %s, %s from %s, cannot be scanned: %s"


class ClassList:
    """One Sector's press-time rows, their figures, each source's row count, each refusal, and unscanned counts by kind."""

    def __init__(self) -> None:
        self.rows: list = []
        self.figures: dict = {}
        self.counts: dict = {}
        self.refusals: dict = {}
        self.unscanned: dict = {}

    def unscan(self, entry: Any, source: str, kind: str, why: str) -> None:
        """Count ``entry``, which ``source`` lists and no walk scans, under ``kind``, and log ``why``."""
        self.unscanned[kind] = self.unscanned.get(kind, 0) + 1
        logger.info(INDEX_UNSCANNED_LOG, entry.name, entry.code, source, why)

    def add(self, source: str, rows: Any) -> None:
        """Append each row of ``rows`` no held row names, counted under ``source``."""
        held = {str(one.symbol) for one in self.rows}
        added = 0
        for one in rows or ():
            if str(one.symbol) in held:
                continue
            held.add(str(one.symbol))
            self.rows.append(one)
            added += 1
        if added:
            self.counts[source] = self.counts.get(source, 0) + added

    def refuse(self, source: str, refusal: Any) -> None:
        """Hold why ``source`` added no row."""
        self.refusals[source] = str(refusal or NO_NAME_TEXT)

    def hold(self) -> None:
        """Put every row a source read, not a fixed row, where ``listing_of`` finds it."""
        _READ_ROWS.update(
            {one.symbol: one for one in self.rows if one.source != FIXED_ROWS_SOURCE}
        )


def first_answer(asks: Any) -> tuple[str, tuple, dict]:
    """The first ``(source, read)`` of ``asks`` whose read lists names, its names, and each refusal before it."""
    refusals: dict = {}
    for source, read in asks:
        names, refusal = read()
        if names:
            return str(source), tuple(names), refusals
        refusals[str(source)] = str(refusal or NO_NAME_TEXT)
    return "", (), refusals


def class_bases(table: Any, venue: Any, asset_class: str) -> set:
    """The bases of ``table``'s dollar-quoted records ``market_asset_class`` places in ``asset_class``."""
    from ..exchange.market_inspector_fetcher import DEFAULT_QUOTES

    found: set = set()
    for symbol, market in dict(table or {}).items():
        if not isinstance(market, dict) or PAIR_JOIN not in str(symbol):
            continue
        base, quote = str(symbol).split(PAIR_JOIN, 1)
        if quote.upper() not in DEFAULT_QUOTES:
            continue
        if market_asset_class(market, None, str(venue)) == asset_class:
            found.add(base.strip().upper())
    return found


def venue_equities(reads: Any) -> tuple[tuple, str]:
    """The stock symbols the venue in ``reads`` lists in its own product records, and its refusal."""
    from ..exchange.market_inspector_fetcher import asset_infos, market_table
    from ..exchange.market_lists import CHART_CLASS_MARK, CLASS_MARK
    from .stock_groups import SEC_LISTED_TICKER

    venue, source = next(iter(dict(reads).items()))
    try:
        found = class_bases(market_table(source, load=True), venue, CLASS_STOCKS)
        infos = asset_infos(source)
    except Exception as exc:
        return (), venue_refusal(str(venue), exc)
    found |= {
        str(getattr(one, "base", "")).strip().upper()
        for one in infos
        if not getattr(one, "quote", "") and getattr(one, "active", True)
    }
    spelled = {one.replace(CLASS_MARK, CHART_CLASS_MARK) for one in found}
    names = tuple(sorted(one for one in spelled if SEC_LISTED_TICKER.fullmatch(one)))
    if names:
        return names, ""
    held = str(getattr(source, "text", "") or "")
    return (), held or VENUE_NO_EQUITY_FORMAT.format(venue=venue)


def _venue_stock_names(reads: Any, found: ClassList) -> list:
    """Each stock venue in ``reads`` as its product source name and its stock symbols, each refusal held on ``found``."""
    pairs: list = []
    for venue, reader in dict(reads or {}).items():
        source = VENUE_PRODUCTS_FORMAT.format(venue=str(venue))
        names, refusal = venue_equities({venue: reader})
        if not names:
            found.refuse(source, refusal)
        pairs.append((source, names))
    return pairs


def stock_list(reads: Any = None, timeout_s: float = SCREENER_TIMEOUT_S) -> ClassList:
    """The screener's stocks, then each stock venue's, then the first public directory's, grouped and named."""
    from ..exchange.market_lists import NASDAQ_SOURCE, nasdaq_equities
    from .stock_groups import SEC_EXCHANGE_SOURCE, exchange_tickers

    found = ClassList()
    rows, figures, refusal = screener_listings(SCREENER_COUNT, timeout_s)
    found.add(SCREENER_ROWS_SOURCE, rows)
    found.figures.update(figures)
    if refusal:
        found.refuse(SCREENER_ROWS_SOURCE, refusal)
    venue_pairs = _venue_stock_names(reads, found)
    source, names, refusals = first_answer(
        [
            (SEC_EXCHANGE_SOURCE, lambda: exchange_tickers(timeout_s)),
            (NASDAQ_SOURCE, lambda: _names_of(nasdaq_equities())),
        ]
    )
    for named, why in refusals.items():
        found.refuse(named, why)
    held = {str(one.symbol) for one in found.rows}
    fresh: list = []
    for listed, named in (*venue_pairs, (source, names)):
        fresh.extend(stock_row(one, listed) for one in named if one not in held)
        held.update(named)
    filed = grouped(fresh, {}, timeout_s) if fresh else []
    for listed in dict.fromkeys(one.source for one in filed):
        found.add(listed, [one for one in filed if one.source == listed])
    if not found.rows:
        found.add(FIXED_ROWS_SOURCE, portfolio_listings())
    found.hold()
    return found


def _names_of(read: Any) -> tuple[tuple, str]:
    """One ``market_lists.ListRead`` as its names and its refusal."""
    return tuple(read.names), str(read.refusal)


def forex_pairs(currencies: Any, source: str) -> list:
    """Forex rows on ``currencies``: majors, minors, then each major against every other listed currency."""
    held = {str(one).upper() for one in currencies or ()}
    tiered = [
        replace(one, source=source)
        for sector in (SECTOR_MAJOR, SECTOR_MINOR)
        for one in MAPS[CLASS_FOREX][sector]
        if set(one.symbol.split(PAIR_JOIN)) <= held
    ]
    smaller = sorted(held - set(MAJOR_CURRENCIES))
    exotic = [
        replace(
            _yahoo_fx(f"{major}{PAIR_JOIN}{code}"), sector=SECTOR_EXOTIC, source=source
        )
        for major in MAJOR_CURRENCIES
        if major in held
        for code in smaller
    ]
    return tiered + exotic


def forex_list() -> ClassList:
    """The forex rows the ECB's currencies make, else the fixed pairs, each naming its source."""
    from ..exchange.market_lists import ecb_currencies

    found = ClassList()
    for read in ecb_currencies():
        if read.names:
            found.add(read.source, forex_pairs(read.names, read.source))
        else:
            found.refuse(read.source, read.refusal)
    if not found.rows:
        found.add(
            FIXED_ROWS_SOURCE,
            [
                one
                for sector in sectors_for(CLASS_FOREX)
                for one in listings_for(sector, CLASS_FOREX)
            ],
        )
    found.hold()
    return found


def commodity_list(timeout_s: float = SCREENER_TIMEOUT_S) -> ClassList:
    """The fixed commodity rows and the broad funds Yahoo's Commodity ETFs screener lists, each naming its source."""
    found = ClassList()
    found.add(
        FIXED_ROWS_SOURCE,
        [
            one
            for sector in sectors_for(CLASS_COMMODITIES)
            for one in listings_for(sector, CLASS_COMMODITIES)
        ],
    )
    rows, figures, refusal = fund_listings(timeout_s)
    found.add(FUND_ROWS_SOURCE, rows)
    found.figures.update(figures)
    if refusal:
        found.refuse(FUND_ROWS_SOURCE, refusal)
    found.hold()
    return found


#: Each kind of listed index no walk scans, as the order line counts it.
UNSCANNED_NO_TICKER = "no chart ticker"
UNSCANNED_NO_CHART = "no Yahoo chart"
UNSCANNED_NOT_INDEX = "not an index on Yahoo"
UNSCANNED_NO_ANSWER = "no answer from Yahoo"
INDEX_NO_TICKER_TEXT = "{source} pairs it with no chart ticker"
INDEX_NO_CHART_TEXT = "Yahoo serves no chart for {ticker}"
INDEX_NO_CURRENCY_TEXT = "Yahoo names no currency for {ticker}"
INDEX_NOT_INDEX_TEXT = "Yahoo charts {ticker} as {kind}, not an index"
INDEX_NO_ANSWER_TEXT = "Yahoo did not answer for {ticker}: {refusal}"
CHART_INDEX_TYPE = "INDEX"
CHART_TYPE_KEY = "instrumentType"
CHART_CURRENCY_KEY = "currency"
CHART_NO_TYPE_TEXT = "nothing"
#: The five daily bars one chart read asks for to learn a ticker's instrument type and currency.
CHART_CHECK_PARAMS = {"range": "5d", "interval": "1d"}
CHART_CHECK_REASON = (
    "ATA-SPM Scan All: whether Yahoo charts {ticker} as an index, and its currency"
)
CHART_CHECK_USAGE = (
    "Decides whether Scan All lists the index, and the currency its candles carry"
)
NOT_FOUND_HTTP_CODE = 404
_CHARTED: dict[str, tuple[float, tuple]] = {}
_CHARTED_LOCK = threading.Lock()
_INDEX_KEPT: dict[str, tuple[float, ClassList]] = {}
_INDEX_LOCK = threading.Lock()


def fred_api_key() -> str:
    """The FRED API key the User tab saved under ``FRED_API_KEY_SETTING``, empty while none is typed."""
    from ..core.settings import FRED_API_KEY_SETTING, SettingsManager

    return str(SettingsManager().get(FRED_API_KEY_SETTING, "") or "").strip()


def _chart_meta(ticker: str) -> dict:
    """The meta block ``YahooChartAdapter.BASE_URL`` answers for ``ticker`` over ``CHART_CHECK_PARAMS``."""
    query = urllib.parse.urlencode(CHART_CHECK_PARAMS)
    address = f"{YahooChartAdapter.BASE_URL}/{urllib.parse.quote(ticker)}?{query}"
    request = SafeRequest(address)
    request.add_header("User-Agent", USER_AGENT)
    with safe_urlopen(request, timeout=SCREENER_TIMEOUT_S) as response:
        payload = json.loads(response.read().decode("utf-8"))
    results = ((payload or {}).get("chart") or {}).get("result") or []
    return dict((results[0] or {}).get("meta") or {}) if results else {}


def _chart_answer(ticker: str, meta: dict) -> tuple:
    """``(currency, kind, why)`` one chart ``meta`` block answers for ``ticker``; an empty ``kind`` charts an index."""
    shown = str(meta.get(CHART_TYPE_KEY) or "")
    currency = str(meta.get(CHART_CURRENCY_KEY) or "")
    if not meta:
        return "", UNSCANNED_NO_CHART, INDEX_NO_CHART_TEXT.format(ticker=ticker)
    if shown != CHART_INDEX_TYPE:
        kind = shown or CHART_NO_TYPE_TEXT
        return (
            "",
            UNSCANNED_NOT_INDEX,
            INDEX_NOT_INDEX_TEXT.format(ticker=ticker, kind=kind),
        )
    if not currency:
        return "", UNSCANNED_NO_CHART, INDEX_NO_CURRENCY_TEXT.format(ticker=ticker)
    return currency, "", ""


def _chart_check(ticker: str) -> tuple:
    """``(ticker, answer, refusal)`` for one chart read: ``_chart_answer``, ``refusal`` naming a failed read."""
    import http.client
    import urllib.error

    _venue_wait()
    start = time.monotonic()
    meta: dict = {}
    refusal = ""
    try:
        meta = _chart_meta(ticker)
    except urllib.error.HTTPError as exc:
        if exc.code != NOT_FOUND_HTTP_CODE:
            refusal = f"{type(exc).__name__}: {exc}"
    except (OSError, ValueError, http.client.HTTPException) as exc:
        refusal = f"{type(exc).__name__}: {exc}"
    answer = (
        (
            "",
            UNSCANNED_NO_ANSWER,
            INDEX_NO_ANSWER_TEXT.format(ticker=ticker, refusal=refusal),
        )
        if refusal
        else _chart_answer(ticker, meta)
    )
    get_api_log().record(
        exchange=VENUE_YAHOO,
        action=VENUE_ACTION,
        reason=CHART_CHECK_REASON.format(ticker=ticker),
        endpoint=CHART_CHECK_PARAMS["interval"],
        params={"symbol": ticker, **CHART_CHECK_PARAMS},
        result=answer[2] or answer[0],
        elapsed_ms=(time.monotonic() - start) * 1000,
        level=API_LEVEL_WARNING if answer[1] else API_LEVEL_SUCCESS,
        data_usage=CHART_CHECK_USAGE,
    )
    return ticker, answer, refusal


def index_chart(ticker: str, pace: Any = None) -> tuple:
    """``_chart_check``'s ``(currency, kind, why)`` for ``ticker`` through ``pace``; an answer from a read is kept a day."""
    from ..exchange.market_record import REFRESH_S
    from .ata_spm import paced_read

    with _CHARTED_LOCK:
        held = _CHARTED.get(ticker)
    if held is not None and time.monotonic() - held[0] < REFRESH_S:
        return held[1]
    _ticker, answer, refusal = paced_read(
        pace, VENUE_YAHOO, lambda: _chart_check(ticker)
    )
    if not refusal:
        with _CHARTED_LOCK:
            _CHARTED[ticker] = (time.monotonic(), answer)
    return answer


def index_row(entry: Any, currency: str, source: str) -> AssetListing:
    """One index ``entry`` as the ``VENUE_YAHOO`` row its ticker charts on in ``currency``, naming ``source``."""
    return AssetListing(
        symbol=str(entry.ticker),
        quote=str(currency),
        venue=VENUE_YAHOO,
        ticker=str(entry.ticker),
        volumed=False,
        form=FORM_INDEX,
        underlying=str(entry.name),
        asset_class=CLASS_INDICES,
        source=str(source),
    )


def _index_rows(read: Any, found: ClassList, pace: Any) -> list:
    """The rows of one index ``read`` that ``index_chart`` charts as indices; each other entry goes to ``found.unscan``."""
    listed = {str(one.symbol) for one in found.rows}
    named = {str(one.underlying).casefold() for one in found.rows}
    rows: list = []
    for entry in read.names:
        if entry.ticker in listed or (
            not entry.ticker and entry.name.casefold() in named
        ):
            continue
        if not entry.ticker:
            why = INDEX_NO_TICKER_TEXT.format(source=read.source)
            found.unscan(entry, read.source, UNSCANNED_NO_TICKER, why)
            continue
        listed.add(entry.ticker)
        currency, kind, why = index_chart(entry.ticker, pace)
        if kind:
            found.unscan(entry, read.source, kind, why)
            continue
        rows.append(index_row(entry, currency, read.source))
        named.add(entry.name.casefold())
    return rows


def index_list(pace: Any = None) -> ClassList:
    """The indices FRED's category and the Wikipedia list name that Yahoo charts, each naming its source."""
    from ..exchange.market_lists import fred_indices, wikipedia_indices
    from ..exchange.market_record import REFRESH_S

    with _INDEX_LOCK:
        held = _INDEX_KEPT.get(CLASS_INDICES)
    if held is not None and time.monotonic() - held[0] < REFRESH_S:
        return held[1]
    found = ClassList()
    for read in (fred_indices(fred_api_key()), wikipedia_indices()):
        if read.names:
            found.add(read.source, _index_rows(read, found, pace))
        else:
            found.refuse(read.source, read.refusal)
    found.hold()
    if not found.refusals and UNSCANNED_NO_ANSWER not in found.unscanned:
        with _INDEX_LOCK:
            _INDEX_KEPT[CLASS_INDICES] = (time.monotonic(), found)
    return found


def _adapter_for(venue: str) -> Any:
    """The fetcher one venue name is served by, or None for an unknown name.

    The Yahoo adapter retries ``VENUE_RETRY_CODES`` only, so a 429 reaches
    the read as its refusal instead of two more requests seconds apart.
    """
    if venue == VENUE_YAHOO:
        return YahooChartAdapter(retry_codes=VENUE_RETRY_CODES)
    return None


def venue_window_days(timeframe: Any) -> int:
    """The days one timeframe is asked over, from its bar target and bar length.

    ``TIMEFRAME_BARS_ASKED`` bars of ``TIMEFRAME_BAR_DAYS`` each, never under
    ``MIN_WINDOW_DAYS``; a key neither map names reads ``VENUE_WINDOW_DAYS``.
    """
    key = str(timeframe)
    if key not in TIMEFRAME_BARS_ASKED or key not in TIMEFRAME_BAR_DAYS:
        return VENUE_WINDOW_DAYS
    asked = TIMEFRAME_BARS_ASKED[key] * TIMEFRAME_BAR_DAYS[key]
    return max(MIN_WINDOW_DAYS, math.ceil(asked))


def venue_candle_read(
    symbol: Any, timeframe: Any, days: int = 0, end_ms: Optional[int] = None
) -> tuple:
    """The candles and the refusal the venue listing ``symbol`` answers.

    A ``days`` of zero reads ``venue_window_days``, ending at ``end_ms`` or
    now; a symbol no map names, a row carrying ``NO_VENUE``, an unserved
    timeframe and a venue error each answer no candles and name the refusal.
    """
    found = listing_of(symbol)
    if found is None:
        return [], UNMAPPED_TEXT.format(symbol=symbol)
    if not found.listed:
        return [], UNVENUED_TEXT.format(symbol=symbol)
    if not found.serves(timeframe):
        return [], UNSERVED_TEXT.format(venue=found.venue, timeframe=timeframe)
    adapter = _adapter_for(found.venue)
    if adapter is None:
        return [], NO_ADAPTER_TEXT.format(venue=found.venue)
    window = int(days) or venue_window_days(timeframe)
    ends_ms = int(time.time() * 1000) if end_ms is None else int(end_ms)
    _venue_wait()
    start = time.monotonic()
    attempt = asyncio.run(
        adapter.fetch_chunk(
            found.ticker,
            found.quote,
            ends_ms - window * DAY_MS,
            ends_ms,
            timeframe=str(timeframe),
        )
    )
    candles = [] if attempt.error else _candles_of(found.ticker, attempt.candles)
    get_api_log().record(
        exchange=found.venue,
        action=VENUE_ACTION,
        reason=VENUE_REASON_FORMAT.format(timeframe=timeframe, ticker=found.ticker),
        endpoint=str(timeframe),
        params={"symbol": found.ticker, "timeframe": str(timeframe), "days": window},
        result=(
            str(attempt.error)
            if attempt.error
            else (
                VENUE_RESULT_FORMAT.format(count=len(candles))
                if candles
                else VENUE_NO_CANDLES_RESULT
            )
        ),
        elapsed_ms=(time.monotonic() - start) * 1000,
        level=API_LEVEL_SUCCESS if candles else API_LEVEL_WARNING,
        data_usage=API_DATA_USAGE,
    )
    if attempt.error:
        logger.debug(VENUE_FETCH_FAILED_LOG, found.ticker, attempt.error)
        return [], str(attempt.error)
    return candles, ""


def venue_candles(symbol: Any, timeframe: Any, days: int = 0) -> list:
    """The candles ``venue_candle_read`` answers over the last ``days``."""
    return venue_candle_read(symbol, timeframe, days)[0]


def venue_history_read(symbol: Any, timeframe: Any, before_s: Any, count: int) -> tuple:
    """The newest ``count`` candles ``venue_candle_read`` answers opening before ``before_s``, and the refusal."""
    candles, refusal = venue_candle_read(
        symbol, timeframe, end_ms=int(float(before_s) * MS_PER_S)
    )
    earlier = [one for one in candles if float(one.timestamp) < float(before_s)]
    return earlier[-int(count) :], refusal


def complete_bar(candles: Any, now_ms: Any) -> Any:
    """The newest candle stamped before the UTC day holding ``now_ms``.

    A candle's ``timestamp`` is in seconds, as ``_candles_of`` writes it; a
    window holding no such candle answers its newest one, and an empty
    window answers None.
    """
    held = list(candles or [])
    if not held:
        return None
    now_s = int(now_ms) // MS_PER_S
    day_floor_s = now_s - now_s % DAY_S
    closed = [one for one in held if float(one.timestamp) < day_floor_s]
    return closed[-1] if closed else held[-1]


def venue_quote_volume(symbol: Any, now_ms: Any = None) -> tuple:
    """One listed name's quote volume, and the refusal when none was read.

    The figure is ``complete_bar``'s volume times its close over
    ``VOLUME_TIMEFRAME`` candles of the last ``VOLUME_WINDOW_DAYS``; a row
    whose ``volumed`` is False, and a venue that refused, answer
    ``NO_VOLUME_FIGURE`` with the refusal named.
    """
    found = listing_of(symbol)
    if found is None:
        return NO_VOLUME_FIGURE, UNMAPPED_TEXT.format(symbol=symbol)
    if not found.listed:
        return NO_VOLUME_FIGURE, UNVENUED_TEXT.format(symbol=symbol)
    if not found.volumed:
        return NO_VOLUME_FIGURE, UNVOLUMED_TEXT.format(venue=found.venue, symbol=symbol)
    candles, refusal = venue_candle_read(symbol, VOLUME_TIMEFRAME, VOLUME_WINDOW_DAYS)
    if refusal:
        return NO_VOLUME_FIGURE, refusal
    stamp = int(time.time() * 1000) if now_ms is None else int(now_ms)
    bar = complete_bar(candles, stamp)
    if bar is None:
        return NO_VOLUME_FIGURE, NO_COMPLETE_BAR_TEXT.format(
            venue=found.venue, symbol=symbol
        )
    return float(bar.volume) * float(bar.close), ""


def _candles_of(ticker: str, rows: Any) -> list:
    """Every row ``candles_from_raw`` accepts, one row at a time, its
    millisecond stamp written in seconds, the unit the connector's candles carry.

    A venue row whose open or close sits outside its own high and low is not
    a candle, and it is counted into ``VENUE_ROWS_REFUSED_LOG``.
    """
    kept: list = []
    refused: list = []
    for row in list(rows or []):
        try:
            stamped = [float(row[0]) / MS_PER_S, *row[1:]]
            kept.extend(candles_from_raw([stamped]))
        except (CandleDomainError, IndexError, TypeError, ValueError) as exc:
            refused.append(str(exc))
    if refused:
        logger.debug(
            VENUE_ROWS_REFUSED_LOG, ticker, len(kept), len(refused), refused[0]
        )
    return kept


__all__ = [
    "AssetListing",
    "CLASS_DEPLOYABILITY",
    "CONTRACT_FORMS",
    "CROSS_ORDER",
    "ClassList",
    "DELISTED_TICKERS",
    "Deployability",
    "FIXED_ROWS_SOURCE",
    "FUND_ROWS_SOURCE",
    "MAJOR_CURRENCIES",
    "SCREENER_ROWS_SOURCE",
    "VENUE_CONTRACTS_FORMAT",
    "VENUE_PRODUCTS_FORMAT",
    "class_bases",
    "commodity_list",
    "first_answer",
    "forex_list",
    "forex_pairs",
    "fund_listings",
    "stock_list",
    "stock_row",
    "venue_equities",
    "FORM_ETF",
    "FORM_EQUITY",
    "FORM_FUTURE",
    "FORM_LABELS",
    "FORM_PERPETUAL",
    "FORM_SOURCE",
    "FORM_SPOT",
    "FOREX_EXOTIC",
    "FOREX_MAJOR",
    "FOREX_MINOR",
    "FUTURES_NONE_FORMAT",
    "FUTURES_SOURCE_FORMAT",
    "MAPS",
    "MAP_SOURCES",
    "METALS_BASE",
    "METALS_PHYSICAL",
    "METALS_SPOT",
    "MIN_WINDOW_DAYS",
    "NON_CRYPTO_ROOTS",
    "NO_COMPANY_REASON",
    "NO_DOMAIN_REASON",
    "NO_ISSUER_REASON",
    "NO_VENUE",
    "NO_VOLUME_FIGURE",
    "ORGANISATION_ICON_FORMATS",
    "ORGANISATION_SITES",
    "ORGANISATION_URL_FORMAT",
    "SITE_SOURCES",
    "SECTOR_ABSENCE",
    "SECTOR_AGRICULTURE",
    "SECTOR_ENERGY",
    "SECTOR_EXOTIC",
    "SECTOR_INDUSTRIAL_METALS",
    "SECTOR_LIVESTOCK",
    "SECTOR_MAJOR",
    "SECTOR_MINOR",
    "SECTOR_PORTFOLIO",
    "SECTOR_PRECIOUS_METALS",
    "RETIRED_SECTORS",
    "SCREENER_COUNT",
    "SCREENER_SOURCE_TEXT",
    "SCREENER_URL",
    "STOCKS_PORTFOLIO",
    "UNISSUED_SYMBOLS",
    "TIMEFRAME_BARS_ASKED",
    "TIMEFRAME_BAR_DAYS",
    "VENUE_DOMAINS",
    "VENUE_DOMAIN_REASON",
    "VENUE_TIMEFRAMES",
    "VENUE_WINDOW_DAYS",
    "VENUE_YAHOO",
    "VOLUME_TIMEFRAME",
    "VOLUME_WINDOW_DAYS",
    "WEEKLY_TIMEFRAME",
    "asset_logo",
    "complete_bar",
    "deployability",
    "deployability_badge",
    "deployability_line",
    "contract_listing",
    "exchange_listing",
    "futures_listings",
    "futures_of_class",
    "futures_placement",
    "futures_tickers",
    "futures_unplaced",
    "listing_deployability",
    "listing_of",
    "listings_for",
    "logo_absence",
    "logo_candidates",
    "organisation_page",
    "organisation_site",
    "portfolio_listings",
    "scan_all_pace",
    "scan_now_pace",
    "screener_listings",
    "sector_absence",
    "sector_named",
    "sectors_for",
    "unlisted_sectors",
    "venue_candle_read",
    "venue_candles",
    "venue_history_read",
    "venue_quote_volume",
    "venue_window_days",
]
