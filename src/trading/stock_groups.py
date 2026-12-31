"""The 11 stock groups, each US stock's size, style and dividend, and the SEC
reads behind each group."""

from __future__ import annotations

import gzip
import http.client
import json
import logging
import math
import re
import threading
import time
import urllib.error
import zlib
from dataclasses import dataclass, field, replace
from typing import Any

from ..core.safe_url import SafeRequest, safe_urlopen
from ..exchange.api_logger import get_api_log
from ..exchange.market_record import REFRESH_S

logger = logging.getLogger("acervator.stock_groups")

GROUP_TECHNOLOGY = "Technology"
GROUP_HEALTH = "Health"
GROUP_FINANCE = "Finance"
GROUP_ENERGY = "Energy"
GROUP_MATERIALS = "Materials"
GROUP_INDUSTRY = "Industry"
GROUP_EVERYDAY = "Everyday Goods"
GROUP_LEISURE = "Shopping and Leisure"
GROUP_MEDIA = "Media and Communication"
GROUP_POWER = "Power and Water"
GROUP_PROPERTY = "Property"

#: The 11 groups a listed US stock is filed under, in the order ``grouped`` counts them.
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

#: First and last SEC industry code of each range, with its group; the first
#: range holding a code wins.
INDUSTRY_CODE_GROUPS: tuple[tuple[int, int, str], ...] = (
    (1220, 1229, GROUP_ENERGY),
    (1300, 1399, GROUP_ENERGY),
    (1531, 1531, GROUP_LEISURE),
    (2451, 2451, GROUP_LEISURE),
    (2510, 2519, GROUP_LEISURE),
    (2520, 2599, GROUP_INDUSTRY),
    (2750, 2799, GROUP_INDUSTRY),
    (2830, 2836, GROUP_HEALTH),
    (2840, 2844, GROUP_EVERYDAY),
    (2911, 2911, GROUP_ENERGY),
    (2990, 2999, GROUP_ENERGY),
    (3011, 3011, GROUP_LEISURE),
    (3021, 3021, GROUP_LEISURE),
    (3410, 3412, GROUP_MATERIALS),
    (3570, 3579, GROUP_TECHNOLOGY),
    (3630, 3639, GROUP_LEISURE),
    (3651, 3651, GROUP_LEISURE),
    (3652, 3652, GROUP_MEDIA),
    (3660, 3679, GROUP_TECHNOLOGY),
    (3695, 3695, GROUP_TECHNOLOGY),
    (3711, 3711, GROUP_LEISURE),
    (3714, 3714, GROUP_LEISURE),
    (3716, 3716, GROUP_LEISURE),
    (3751, 3751, GROUP_LEISURE),
    (3790, 3799, GROUP_LEISURE),
    (3812, 3812, GROUP_INDUSTRY),
    (3821, 3821, GROUP_HEALTH),
    (3822, 3822, GROUP_INDUSTRY),
    (3826, 3826, GROUP_HEALTH),
    (3840, 3851, GROUP_HEALTH),
    (3873, 3873, GROUP_LEISURE),
    (3910, 3949, GROUP_LEISURE),
    (3960, 3961, GROUP_LEISURE),
    (4610, 4619, GROUP_ENERGY),
    (4922, 4922, GROUP_ENERGY),
    (4950, 4959, GROUP_INDUSTRY),
    (5045, 5045, GROUP_TECHNOLOGY),
    (5047, 5047, GROUP_HEALTH),
    (5065, 5065, GROUP_TECHNOLOGY),
    (5122, 5122, GROUP_HEALTH),
    (5140, 5159, GROUP_EVERYDAY),
    (5160, 5169, GROUP_MATERIALS),
    (5170, 5179, GROUP_ENERGY),
    (5180, 5189, GROUP_EVERYDAY),
    (5331, 5331, GROUP_EVERYDAY),
    (5399, 5399, GROUP_EVERYDAY),
    (5400, 5499, GROUP_EVERYDAY),
    (5912, 5912, GROUP_EVERYDAY),
    (6792, 6792, GROUP_ENERGY),
    (6795, 6795, GROUP_MATERIALS),
    (6798, 6798, GROUP_PROPERTY),
    (7310, 7319, GROUP_MEDIA),
    (7370, 7379, GROUP_TECHNOLOGY),
    (7384, 7384, GROUP_LEISURE),
    (7385, 7385, GROUP_MEDIA),
    (7510, 7519, GROUP_INDUSTRY),
    (8351, 8351, GROUP_LEISURE),
    (8731, 8731, GROUP_HEALTH),
    (9995, 9995, GROUP_FINANCE),
    (100, 799, GROUP_EVERYDAY),
    (800, 899, GROUP_MATERIALS),
    (900, 999, GROUP_EVERYDAY),
    (1000, 1499, GROUP_MATERIALS),
    (1500, 1799, GROUP_INDUSTRY),
    (2000, 2199, GROUP_EVERYDAY),
    (2200, 2399, GROUP_LEISURE),
    (2400, 2499, GROUP_MATERIALS),
    (2500, 2599, GROUP_LEISURE),
    (2600, 2699, GROUP_MATERIALS),
    (2700, 2799, GROUP_MEDIA),
    (2800, 3099, GROUP_MATERIALS),
    (3100, 3199, GROUP_LEISURE),
    (3200, 3399, GROUP_MATERIALS),
    (3400, 3799, GROUP_INDUSTRY),
    (3800, 3899, GROUP_TECHNOLOGY),
    (3900, 4799, GROUP_INDUSTRY),
    (4800, 4899, GROUP_MEDIA),
    (4900, 4999, GROUP_POWER),
    (5000, 5199, GROUP_INDUSTRY),
    (5200, 5999, GROUP_LEISURE),
    (6000, 6499, GROUP_FINANCE),
    (6500, 6599, GROUP_PROPERTY),
    (6600, 6799, GROUP_FINANCE),
    (7000, 7299, GROUP_LEISURE),
    (7300, 7399, GROUP_INDUSTRY),
    (7500, 7599, GROUP_LEISURE),
    (7600, 7699, GROUP_INDUSTRY),
    (7800, 7899, GROUP_MEDIA),
    (7900, 7999, GROUP_LEISURE),
    (8000, 8099, GROUP_HEALTH),
    (8100, 8199, GROUP_INDUSTRY),
    (8200, 8299, GROUP_LEISURE),
    (8300, 8399, GROUP_HEALTH),
    (8600, 8799, GROUP_INDUSTRY),
    (8900, 8999, GROUP_INDUSTRY),
)

#: Yahoo's sector words, from https://finance.yahoo.com/sectors/, each with the
#: group it falls under.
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

QUOTE_SECTOR_KEY = "sector"
QUOTE_MARKET_CAP_KEY = "marketCap"
QUOTE_PRICE_TO_BOOK_KEY = "priceToBook"
#: Dollars a share paid over the last year, then dollars a share is set to pay.
QUOTE_DIVIDEND_KEYS: tuple[str, ...] = ("trailingAnnualDividendRate", "dividendRate")

SIZE_MEGA = "mega"
SIZE_LARGE = "large"
SIZE_MID = "mid"
SIZE_SMALL = "small"
SIZE_MICRO = "micro"
#: FINRA's market value floors in dollars, largest first, from
#: https://www.finra.org/investors/insights/market-cap.
SIZE_FLOOR_DOLLARS: tuple[tuple[float, str], ...] = (
    (200e9, SIZE_MEGA),
    (10e9, SIZE_LARGE),
    (2e9, SIZE_MID),
    (250e6, SIZE_SMALL),
    (0.0, SIZE_MICRO),
)

STYLE_GROWTH = "growth"
STYLE_BLEND = "blend"
STYLE_VALUE = "value"
#: Kenneth French's book-to-market cut shares; the list's own stocks stand in
#: for the NYSE.
STYLE_CUT_SHARES: tuple[float, float] = (0.30, 0.70)
#: The fewest book-to-price ratios that place two cut points apart.
MIN_STYLE_RATIOS = 2

DIVIDEND_PAYS = "pays"
DIVIDEND_NONE = "pays none"

SEC_SOURCE = "sec"
SEC_TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SEC_SUBMISSIONS_FORMAT = "https://data.sec.gov/submissions/CIK{cik:010d}.json"
SEC_TICKER_KEY = "ticker"
SEC_CIK_KEY = "cik_str"
SEC_CODE_KEY = "sic"
SEC_TITLE_KEY = "sicDescription"
#: The ceiling https://www.sec.gov/os/accessing-edgar-data publishes, in
#: requests a second.
SEC_MAX_REQUESTS_PER_S = 10
#: Reads one second may hold, one under ``SEC_MAX_REQUESTS_PER_S``.
SEC_READS_PER_S = SEC_MAX_REQUESTS_PER_S - 1
#: Seconds between two SEC reads, so ``SEC_READS_PER_S`` reads span one second.
SEC_READ_GAP_S = 1.0 / (SEC_READS_PER_S - 1)
#: Seconds a ticker file or an industry code is kept before the SEC is read again.
SEC_REFRESH_S = REFRESH_S
SEC_NOT_FOUND = 404
#: The faults one SEC read raises: network, HTTP answer, gzip body and JSON.
SEC_READ_ERRORS = (OSError, EOFError, ValueError, zlib.error, http.client.HTTPException)
#: The content coding ``_sec_read`` asks the SEC for and undoes.
SEC_COMPRESSION = "gzip"
SEC_TICKERS_ACTION = "FETCH_TICKER_MAP"
SEC_CODE_ACTION = "FETCH_INDUSTRY_CODE"
SEC_TICKERS_REASON = "Stock groups: the SEC file naming each ticker's company number"
SEC_CODE_REASON_FORMAT = "Stock groups: the SEC industry code of {symbol}"
SEC_DATA_USAGE = "Files each listed US stock under one of the 11 stock groups"
SEC_TICKERS_RESULT_FORMAT = "{count} tickers received"
SEC_CODE_RESULT_FORMAT = "industry code {code}"
API_LEVEL_SUCCESS = "success"
API_LEVEL_WARNING = "warning"

#: The ticker and exchange file the SEC's accessing-EDGAR-data page names.
SEC_EXCHANGE_TICKERS_URL = "https://www.sec.gov/files/company_tickers_exchange.json"
SEC_EXCHANGE_SOURCE = "SEC ticker and exchange file"
SEC_EXCHANGE_ACTION = "FETCH_MARKETS"
SEC_EXCHANGE_REASON = "ATA-SPM Scan All: every ticker the SEC names on an exchange"
SEC_EXCHANGE_USAGE = "The stocks list ATA-SPM's Scan All walks"
SEC_FIELDS_KEY = "fields"
SEC_ROWS_KEY = "data"
SEC_CIK_FIELD = "cik"
SEC_TICKER_FIELD = "ticker"
SEC_EXCHANGE_FIELD = "exchange"
#: A ticker spelled as the SEC and the chart venue spell it: letters, dash-joined parts.
SEC_LISTED_TICKER = re.compile(r"[A-Z]+(?:-[A-Z]+)*")
NO_LISTED_TICKER_TEXT = (
    "the SEC ticker and exchange file names no ticker on an exchange"
)
SEC_READING_LOG = (
    "stock groups: reading the SEC industry code of %d company(ies), %.0f s at least"
)

NO_CONTACT_TEXT = "no SEC contact is set in Settings, so no SEC request was sent"
UNUSABLE_CONTACT_TEXT = (
    "the SEC contact in Settings holds no name and email address, "
    "so no SEC request was sent"
)
NO_TICKERS_TEXT = "the SEC ticker file named no ticker"
NO_COMPANY_FORMAT = "the SEC ticker file names no company for {symbol}"
NO_RECORD_FORMAT = "the SEC holds no company record for {symbol}"
NO_CODE_TEXT = "the SEC record holds no industry code"
UNGROUPED_CODE_FORMAT = "SEC code {code} ({title}) names no industry"
GROUP_BY_CODE = "SEC industry code"
GROUP_BY_QUOTE = "quote sector"
DIFFERS_FORMAT = (
    "SEC code {code} ({title}) files it under {group}; its quote names {sector}, "
    "{quote_side}"
)
QUOTE_SIDE_FORMAT = "which falls under {group}"
QUOTE_SIDE_UNHELD = "which no group holds"
QUOTE_DECIDES_FORMAT = "{why}; its quote names {sector}, which falls under {group}"
NO_GROUP_FORMAT = "{why}; its quote names no sector a group holds"
GROUP_COUNT_FORMAT = "{group} {count}"
GROUP_COUNT_JOIN = ", "
SUMMARY_LOG = (
    "stock groups: %d of %d stock(s) grouped, %d by SEC code, %d by quote sector, "
    "%d differ from their quote: %s"
)
DIFFERS_LOG = "stock groups: %s: %s"
UNGROUPED_LOG = "stock groups: %d stock(s) carry no group; the first: %s"


@dataclass(frozen=True)
class IndustryRead:
    """One company's SEC industry code and its title, or ``why`` none was read."""

    code: int = 0
    title: str = ""
    why: str = ""


@dataclass(frozen=True)
class StockProfile:
    """One stock's group and its source, the quote's sector, its size, style and
    dividend, and why groups differ."""

    group: str = ""
    group_source: str = ""
    industry_code: int = 0
    industry_title: str = ""
    quote_sector: str = ""
    reason: str = ""
    size: str = ""
    style: str = ""
    dividend: str = ""


@dataclass
class _SecReads:
    """The SEC reads this process holds, and when the last SEC read started."""

    last_call_mono: float = -math.inf
    ciks: dict = field(default_factory=dict)
    ciks_read_mono: float = -math.inf
    codes: dict = field(default_factory=dict)
    listed: tuple = ()
    listed_read_mono: float = -math.inf


_SEC = _SecReads()
_SEC_LOCK = threading.Lock()

_FILED: dict = {}
_FILED_LOCK = threading.Lock()


def sec_contact() -> str:
    """The SEC contact the User tab saved, the one place ``SEC_CONTACT_SETTING``
    is read."""
    from ..core.settings import SEC_CONTACT_SETTING, SettingsManager

    return str(SettingsManager().get(SEC_CONTACT_SETTING, "") or "").strip()


def contact_usable(contact: Any) -> bool:
    """True where ``contact`` is printable ASCII holding text before an at sign
    and after it."""
    text = str(contact or "").strip()
    name, at, rest = text.partition("@")
    printable = text.isascii() and text.isprintable()
    return printable and bool(at) and bool(name.strip()) and bool(rest.strip())


def _whole_number(held: Any) -> int:
    """``held`` as a whole number above zero, from an int or a digit string,
    else zero."""
    if type(held) is int:
        return held if held > 0 else 0
    text = str(held if type(held) is str else "").strip()
    return int(text) if text.isdigit() else 0


def _positive(held: Any) -> float:
    """``held`` where it is a finite number above zero, else zero."""
    if type(held) not in (int, float):
        return 0.0
    value = float(held)
    return value if math.isfinite(value) and value > 0 else 0.0


def group_of_code(code: Any) -> str:
    """The group ``INDUSTRY_CODE_GROUPS`` files one SEC industry code under,
    empty where no range holds it."""
    held = _whole_number(code)
    for first, last, group in INDUSTRY_CODE_GROUPS:
        if first <= held <= last:
            return group
    return ""


def group_of_sector(sector: Any) -> str:
    """The group one quote's sector word falls under, empty for a word
    ``QUOTE_SECTOR_GROUPS`` lacks."""
    return QUOTE_SECTOR_GROUPS.get(str(sector or "").strip().lower(), "")


def size_of(market_value_dollars: Any) -> str:
    """The ``SIZE_FLOOR_DOLLARS`` band one market value in dollars falls in, empty
    with no usable value."""
    value = _positive(market_value_dollars)
    if not value:
        return ""
    for floor_dollars, size in SIZE_FLOOR_DOLLARS:
        if value >= floor_dollars:
            return size
    return ""


def book_to_price(price_to_book: Any) -> float:
    """Book value over price, the inverse of a quote's ``priceToBook``, zero
    where that is unusable."""
    value = _positive(price_to_book)
    return 1.0 / value if value else 0.0


def _share_point(held: list[float], share: float) -> float:
    """The value ``share`` of the way through sorted ``held``, between its two
    nearest members."""
    at = share * (len(held) - 1)
    low = math.floor(at)
    high = math.ceil(at)
    return held[low] + (held[high] - held[low]) * (at - low)


def style_cuts(ratios: Any) -> tuple:
    """The book-to-price values at ``STYLE_CUT_SHARES`` of the usable ratios,
    empty under ``MIN_STYLE_RATIOS``."""
    held = sorted(value for value in map(_positive, ratios or ()) if value)
    if len(held) < MIN_STYLE_RATIOS:
        return ()
    return tuple(_share_point(held, share) for share in STYLE_CUT_SHARES)


def style_of(ratio: Any, cuts: Any) -> str:
    """Growth at or under the low cut, value at or over the high cut, else
    blend; empty without cuts."""
    value = _positive(ratio)
    if not value or len(cuts) != len(STYLE_CUT_SHARES):
        return ""
    low, high = cuts
    if high <= low:
        return STYLE_BLEND
    if value <= low:
        return STYLE_GROWTH
    if value >= high:
        return STYLE_VALUE
    return STYLE_BLEND


def _rate(held: Any) -> float:
    """One dividend rate as a finite figure at or above zero, or minus one
    where it is unusable."""
    if type(held) not in (int, float) or not math.isfinite(float(held)) or held < 0:
        return -1.0
    return float(held)


def dividend_of(quote: Any) -> str:
    """``DIVIDEND_PAYS`` where a rate is above zero, ``DIVIDEND_NONE`` where
    every usable rate is zero."""
    held = quote if isinstance(quote, dict) else {}
    rates = [_rate(held.get(key)) for key in QUOTE_DIVIDEND_KEYS]
    usable = [one for one in rates if one >= 0]
    if not usable:
        return ""
    return DIVIDEND_PAYS if any(one > 0 for one in usable) else DIVIDEND_NONE


def _refusal(exc: BaseException) -> str:
    """One failed SEC read as its exception type and message."""
    return f"{type(exc).__name__}: {exc}"


@dataclass(frozen=True)
class _SecAsk:
    """One SEC read's API log action, reason, address, parameters and data usage."""

    action: str
    reason: str
    url: str
    params: tuple = ()
    usage: str = SEC_DATA_USAGE


def _record(ask: _SecAsk, result: str, start: float, level: str) -> None:
    """One ``ask`` in the API log, with its result, its elapsed time since
    ``start`` and ``level``."""
    get_api_log().record(
        exchange=SEC_SOURCE,
        action=ask.action,
        reason=ask.reason,
        endpoint=ask.url,
        params=dict(ask.params),
        result=result,
        elapsed_ms=(time.monotonic() - start) * 1000,
        level=level,
        data_usage=ask.usage,
    )


#: The one ticker file read ``_refresh_ciks`` asks for.
_TICKERS_ASK = _SecAsk(SEC_TICKERS_ACTION, SEC_TICKERS_REASON, SEC_TICKERS_URL)

#: The one ticker and exchange file read ``exchange_tickers`` asks for.
_EXCHANGE_ASK = _SecAsk(
    SEC_EXCHANGE_ACTION,
    SEC_EXCHANGE_REASON,
    SEC_EXCHANGE_TICKERS_URL,
    usage=SEC_EXCHANGE_USAGE,
)


def _sec_read(url: str, contact: str, timeout_s: float) -> Any:
    """The JSON ``url`` answers, asked gzipped under ``contact``, ``SEC_READ_GAP_S`` after the last read."""
    gap_s = SEC_READ_GAP_S - (time.monotonic() - _SEC.last_call_mono)
    if gap_s > 0:
        time.sleep(gap_s)
    _SEC.last_call_mono = time.monotonic()
    request = SafeRequest(url)
    request.add_header("User-Agent", contact)
    request.add_header("Accept-Encoding", SEC_COMPRESSION)
    with safe_urlopen(request, timeout=timeout_s) as response:
        body = response.read()
        if response.headers.get("Content-Encoding", "") == SEC_COMPRESSION:
            body = gzip.decompress(body)
    return json.loads(body.decode("utf-8"))


def _ticker_ciks(payload: Any) -> dict:
    """Each upper-case ticker the SEC ticker file names, with its company number."""
    entries = payload.values() if isinstance(payload, dict) else ()
    found: dict = {}
    for one in entries:
        if not isinstance(one, dict):
            continue
        ticker = str(one.get(SEC_TICKER_KEY) or "").strip().upper()
        cik = _whole_number(one.get(SEC_CIK_KEY))
        if ticker and cik:
            found.setdefault(ticker, cik)
    return found


def _refresh_ciks(contact: str, timeout_s: float) -> str:
    """Read the SEC ticker file once ``SEC_REFRESH_S`` old, answering why no
    ticker is held."""
    age_s = time.monotonic() - _SEC.ciks_read_mono
    if _SEC.ciks and age_s < SEC_REFRESH_S:
        return ""
    start = time.monotonic()
    try:
        payload = _sec_read(SEC_TICKERS_URL, contact, timeout_s)
    except SEC_READ_ERRORS as exc:
        refusal = _refusal(exc)
        _record(_TICKERS_ASK, refusal, start, API_LEVEL_WARNING)
        return "" if _SEC.ciks else refusal
    ciks = _ticker_ciks(payload)
    level = API_LEVEL_SUCCESS if ciks else API_LEVEL_WARNING
    _record(
        _TICKERS_ASK, SEC_TICKERS_RESULT_FORMAT.format(count=len(ciks)), start, level
    )
    if ciks:
        _SEC.ciks = ciks
        _SEC.ciks_read_mono = time.monotonic()
    return "" if _SEC.ciks else NO_TICKERS_TEXT


def listed_tickers(payload: Any) -> tuple[set, dict]:
    """The tickers one SEC exchange file names on an exchange, and each ticker's company number."""
    held = payload if isinstance(payload, dict) else {}
    fields = [str(one) for one in held.get(SEC_FIELDS_KEY) or ()]
    wanted = (SEC_CIK_FIELD, SEC_TICKER_FIELD, SEC_EXCHANGE_FIELD)
    if not all(one in fields for one in wanted):
        return set(), {}
    at_cik, at_ticker, at_exchange = (fields.index(one) for one in wanted)
    listed: set = set()
    ciks: dict = {}
    for row in held.get(SEC_ROWS_KEY) or ():
        if not isinstance(row, list) or len(row) < len(fields):
            continue
        ticker = str(row[at_ticker] or "").strip().upper()
        cik = _whole_number(row[at_cik])
        if not ticker or not cik:
            continue
        ciks.setdefault(ticker, cik)
        if row[at_exchange] and SEC_LISTED_TICKER.fullmatch(ticker):
            listed.add(ticker)
    return listed, ciks


def exchange_tickers(timeout_s: float) -> tuple:
    """Each ticker the SEC names on an exchange, sorted, and the refusal where it answered none."""
    contact = sec_contact()
    if not contact_usable(contact):
        return (), UNUSABLE_CONTACT_TEXT if contact else NO_CONTACT_TEXT
    with _SEC_LOCK:
        if _SEC.listed and time.monotonic() - _SEC.listed_read_mono < SEC_REFRESH_S:
            return _SEC.listed, ""
        start = time.monotonic()
        try:
            payload = _sec_read(SEC_EXCHANGE_TICKERS_URL, contact, timeout_s)
        except SEC_READ_ERRORS as exc:
            refusal = _refusal(exc)
            _record(_EXCHANGE_ASK, refusal, start, API_LEVEL_WARNING)
            return (), refusal
        listed, ciks = listed_tickers(payload)
        level = API_LEVEL_SUCCESS if listed else API_LEVEL_WARNING
        result = SEC_TICKERS_RESULT_FORMAT.format(count=len(listed))
        _record(_EXCHANGE_ASK, result, start, level)
        if ciks:
            _SEC.ciks = ciks
            _SEC.ciks_read_mono = time.monotonic()
        if not listed:
            return (), NO_LISTED_TICKER_TEXT
        _SEC.listed = tuple(sorted(listed))
        _SEC.listed_read_mono = time.monotonic()
        return _SEC.listed, ""


def _industry_read(payload: Any) -> IndustryRead:
    """The ``IndustryRead`` one SEC company record carries."""
    held = payload if isinstance(payload, dict) else {}
    code = _whole_number(held.get(SEC_CODE_KEY))
    title = str(held.get(SEC_TITLE_KEY) or "").strip()
    return IndustryRead(code=code, title=title, why="" if code else NO_CODE_TEXT)


def _company_read(symbol: str, contact: str, timeout_s: float) -> tuple:
    """One symbol's ``IndustryRead``, and the refusal that stops every later SEC
    read, empty for none."""
    cik = _SEC.ciks.get(symbol, 0)
    if not cik:
        return IndustryRead(why=NO_COMPANY_FORMAT.format(symbol=symbol)), ""
    held = _SEC.codes.get(cik)
    if held is not None and time.monotonic() - held[0] < SEC_REFRESH_S:
        return held[1], ""
    ask = _SecAsk(
        SEC_CODE_ACTION,
        SEC_CODE_REASON_FORMAT.format(symbol=symbol),
        SEC_SUBMISSIONS_FORMAT.format(cik=cik),
        (("symbol", symbol), ("cik", cik)),
    )
    start = time.monotonic()
    try:
        payload = _sec_read(ask.url, contact, timeout_s)
    except SEC_READ_ERRORS as exc:
        refusal = _refusal(exc)
        _record(ask, refusal, start, API_LEVEL_WARNING)
        if isinstance(exc, urllib.error.HTTPError) and exc.code == SEC_NOT_FOUND:
            return IndustryRead(why=NO_RECORD_FORMAT.format(symbol=symbol)), ""
        return IndustryRead(why=refusal), refusal
    read = _industry_read(payload)
    level = API_LEVEL_SUCCESS if read.code else API_LEVEL_WARNING
    result = SEC_CODE_RESULT_FORMAT.format(code=read.code) if read.code else read.why
    _record(ask, result, start, level)
    _SEC.codes[cik] = (time.monotonic(), read)
    return read, ""


def unread_companies(symbols: Any) -> int:
    """The companies behind ``symbols`` whose industry code is not held under ``SEC_REFRESH_S`` old."""
    now = time.monotonic()
    ciks = {_SEC.ciks.get(str(one), 0) for one in symbols or ()} - {0}
    return sum(
        1 for cik in ciks if now - _SEC.codes.get(cik, (-math.inf,))[0] >= SEC_REFRESH_S
    )


def industry_reads(symbols: Any, timeout_s: float) -> dict:
    """Each upper-case symbol's ``IndustryRead``, asked of the SEC only while
    ``sec_contact`` is usable."""
    asked = [str(one).strip().upper() for one in symbols or ()]
    contact = sec_contact()
    if not contact_usable(contact):
        why = UNUSABLE_CONTACT_TEXT if contact else NO_CONTACT_TEXT
        return {one: IndustryRead(why=why) for one in asked}
    found: dict = {}
    with _SEC_LOCK:
        stopped = _refresh_ciks(contact, timeout_s)
        unread = 0 if stopped else unread_companies(asked)
        if unread:
            logger.info(SEC_READING_LOG, unread, unread * SEC_READ_GAP_S)
        for symbol in asked:
            if stopped:
                found[symbol] = IndustryRead(why=stopped)
                continue
            found[symbol], stopped = _company_read(symbol, contact, timeout_s)
    return found


def _differs(read: IndustryRead, group: str, sector: str, quote_group: str) -> str:
    """Why the code's ``group`` stands against a quote naming ``sector``, empty
    where they agree."""
    if not sector or quote_group == group:
        return ""
    side = (
        QUOTE_SIDE_FORMAT.format(group=quote_group)
        if quote_group
        else QUOTE_SIDE_UNHELD
    )
    return DIFFERS_FORMAT.format(
        code=read.code, title=read.title, group=group, sector=sector, quote_side=side
    )


def profile_of(quote: Any, read: IndustryRead, cuts: Any) -> StockProfile:
    """One stock's ``StockProfile`` from its quote, its ``IndustryRead`` and the
    list's style cuts."""
    held = quote if isinstance(quote, dict) else {}
    sector = str(held.get(QUOTE_SECTOR_KEY) or "").strip()
    code_group = group_of_code(read.code)
    quote_group = group_of_sector(sector)
    unread = UNGROUPED_CODE_FORMAT.format(code=read.code, title=read.title)
    why = read.why or (unread if read.code else NO_CODE_TEXT)
    if code_group:
        group, source = code_group, GROUP_BY_CODE
        reason = _differs(read, code_group, sector, quote_group)
    elif quote_group:
        group, source = quote_group, GROUP_BY_QUOTE
        reason = QUOTE_DECIDES_FORMAT.format(why=why, sector=sector, group=quote_group)
    else:
        group, source = "", ""
        reason = NO_GROUP_FORMAT.format(why=why)
    return StockProfile(
        group=group,
        group_source=source,
        industry_code=read.code,
        industry_title=read.title,
        quote_sector=sector,
        reason=reason,
        size=size_of(held.get(QUOTE_MARKET_CAP_KEY)),
        style=style_of(book_to_price(held.get(QUOTE_PRICE_TO_BOOK_KEY)), cuts),
        dividend=dividend_of(held),
    )


def _quote_of(quotes: Any, symbol: Any) -> dict:
    """The quote dict ``quotes`` holds for ``symbol``, empty for none."""
    held = quotes.get(symbol) if isinstance(quotes, dict) else None
    return held if isinstance(held, dict) else {}


def _log_summary(profiles: list) -> None:
    """Log how many profiles each source grouped, each group's count, and the
    first ungrouped reason."""
    by_code = sum(1 for one in profiles if one.group_source == GROUP_BY_CODE)
    by_quote = sum(1 for one in profiles if one.group_source == GROUP_BY_QUOTE)
    differ = sum(
        1 for one in profiles if one.group_source == GROUP_BY_CODE and one.reason
    )
    counts = GROUP_COUNT_JOIN.join(
        GROUP_COUNT_FORMAT.format(
            group=group, count=sum(1 for one in profiles if one.group == group)
        )
        for group in STOCK_GROUPS
    )
    logger.info(
        SUMMARY_LOG,
        by_code + by_quote,
        len(profiles),
        by_code,
        by_quote,
        differ,
        counts,
    )
    ungrouped = [one.reason for one in profiles if not one.group]
    if ungrouped:
        logger.info(UNGROUPED_LOG, len(ungrouped), ungrouped[0])


def grouped(rows: Any, quotes: Any, timeout_s: float) -> list:
    """``rows`` each carrying its ``StockProfile``, with ``sector`` set to its
    group where it has one."""
    held = list(rows or ())
    reads = industry_reads([one.symbol for one in held], timeout_s)
    cuts = style_cuts(
        book_to_price(_quote_of(quotes, one.symbol).get(QUOTE_PRICE_TO_BOOK_KEY))
        for one in held
    )
    out: list = []
    for one in held:
        read = reads.get(str(one.symbol).strip().upper(), IndustryRead())
        profile = profile_of(_quote_of(quotes, one.symbol), read, cuts)
        if profile.group_source == GROUP_BY_CODE and profile.reason:
            logger.info(DIFFERS_LOG, one.symbol, profile.reason)
        out.append(replace(one, sector=profile.group or one.sector, profile=profile))
    _log_summary([one.profile for one in out])
    with _FILED_LOCK:
        _FILED.update({str(one.symbol).strip().upper(): one for one in out})
    return out


def filed_rows() -> tuple:
    """Every row ``grouped`` returned, the newest one for each upper-case symbol."""
    with _FILED_LOCK:
        return tuple(_FILED.values())


def stocks_matching(
    rows: Any, group: Any = "", size: Any = "", style: Any = "", dividend: Any = ""
) -> list:
    """The ``rows`` whose ``StockProfile`` matches each filter given, in order;
    an empty filter matches all."""
    asked = {"group": group, "size": size, "style": style, "dividend": dividend}
    wanted = {
        name: str(value).strip().casefold()
        for name, value in asked.items()
        if str(value or "").strip()
    }
    kept: list = []
    for one in rows or ():
        profile = getattr(one, "profile", None) or StockProfile()
        held = {name: str(getattr(profile, name)).casefold() for name in wanted}
        if held == wanted:
            kept.append(one)
    return kept


def members_of(group: Any) -> frozenset:
    """The upper-case symbols of the ``filed_rows`` that ``stocks_matching`` keeps
    for ``group``."""
    return frozenset(
        str(one.symbol).strip().upper()
        for one in stocks_matching(filed_rows(), group=group)
    )
