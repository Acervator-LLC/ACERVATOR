"""The public market lists ATA-SPM's Scan All reads where no venue lists a Sector."""

from __future__ import annotations

import csv
import io
import json
import logging
import re
import threading
import time
import urllib.error
import urllib.parse
from collections import Counter
from dataclasses import dataclass
from typing import Any, Callable, Iterable

from ..core.safe_url import SafeRequest, safe_urlopen
from .market_inspector_fetcher import FETCH_MARKETS_ACTION, record_api
from .market_record import REFRESH_S

logger = logging.getLogger("acervator.market_lists")

LIST_TIMEOUT_S = 20.0
CLIENT_AGENT = "Acervator"
LIST_REFUSED_LOG = "market list: %s refused: %s"
LIST_RESULT_FORMAT = "{count} names received"
API_LEVEL_SUCCESS = "success"
API_LEVEL_WARNING = "warning"
READ_ERRORS = (OSError, ValueError, csv.Error)

#: The symbol directory files https://www.nasdaqtrader.com/trader.aspx?id=symboldirdefs documents.
NASDAQ_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/nasdaqlisted.txt"
OTHER_LISTED_URL = "https://www.nasdaqtrader.com/dynamic/SymDir/otherlisted.txt"
NASDAQ_SOURCE = "Nasdaq Trader symbol directory"
NASDAQ_HOST = "nasdaqtrader"
NASDAQ_REASON = "ATA-SPM Scan All: every US exchange-listed stock"
FIELD_SEPARATOR = "|"
TRAILER_PREFIX = "File Creation Time"
FLAG_YES = "Y"
NASDAQ_SYMBOL_FIELD = "Symbol"
OTHER_SYMBOL_FIELD = "NASDAQ Symbol"
ETF_FIELD = "ETF"
TEST_FIELD = "Test Issue"
#: A common or class share in Nasdaq symbology; units, warrants and preferreds carry other marks.
EQUITY_SYMBOL = re.compile(r"[A-Z]+(?:\.[A-Z]+)?")
CLASS_MARK = "."
CHART_CLASS_MARK = "-"
NO_COLUMN_TEXT = "the directory file names no {field} column"
NO_EQUITY_TEXT = "the directory names no stock"

#: The EXR dataflow: each currency's daily reference rate against the euro.
ECB_API_URL = (
    "https://data-api.ecb.europa.eu/service/data/EXR/D..EUR.SP00.A"
    "?lastNObservations=1&detail=dataonly&format=csvdata"
)
ECB_API_SOURCE = "ECB data API"
ECB_FILE_URL = "https://www.ecb.europa.eu/stats/eurofxref/eurofxref-daily.xml"
ECB_FILE_SOURCE = "ECB daily reference file"
ECB_HOST = "ecb"
ECB_REASON = "ATA-SPM Scan All: every currency the ECB quotes"
ECB_BASE = "EUR"
CURRENCY_FIELD = "CURRENCY"
DATE_FIELD = "TIME_PERIOD"
CURRENCY_CODE = re.compile(r"[A-Z]{3}")
FILE_CURRENCY = re.compile(r"currency=['\"]([A-Z]{3})['\"]")
NO_CURRENCY_TEXT = "the answer names no currency"

#: The call https://fred.stlouisfed.org/docs/api/fred/category_series.html documents.
FRED_SERIES_URL = "https://api.stlouisfed.org/fred/category/series"
#: The category https://fred.stlouisfed.org/categories/32255, "Stock Market Indexes".
FRED_INDEX_CATEGORY = 32255
#: The most series one call answers, as the call's documentation states.
FRED_PAGE_LIMIT = 1000
FRED_SOURCE = "St. Louis Fed FRED API"
FRED_HOST = "fred"
FRED_REASON = "ATA-SPM Scan All: every series the stock market index category lists"
FRED_NO_KEY_TEXT = "waiting for a FRED API key typed in Settings"
#: The notice https://fred.stlouisfed.org/docs/api/terms_of_use.html asks an application to show.
FRED_NOTICE = (
    "This product uses the FRED® API but is not endorsed or certified by the "
    "Federal Reserve Bank of St. Louis."
)
FRED_FILE_TYPE = "json"
FRED_SERIES_KEY = "seriess"
FRED_COUNT_KEY = "count"
FRED_ID_KEY = "id"
FRED_TITLE_KEY = "title"
FRED_ERROR_KEY = "error_message"
FRED_NASDAQ_PREFIX = "NASDAQ"
NO_SERIES_TEXT = "the category names no series"
#: The mark a Yahoo chart ticker of an index opens with.
INDEX_TICKER_MARK = "^"
#: The FRED series outside the Nasdaq family, each with its index's Yahoo chart ticker.
FRED_TICKERS: dict[str, str] = {
    "SP500": "^GSPC",
    "DJIA": "^DJI",
    "DJTA": "^DJT",
    "DJUA": "^DJU",
    "DJCA": "^DJA",
    "NASDAQCOM": "^IXIC",
    "NASDAQ100": "^NDX",
}

#: The MediaWiki Action API, https://www.mediawiki.org/wiki/API:Etiquette.
WIKI_API_URL = "https://en.wikipedia.org/w/api.php"
WIKI_LIST_PAGE = "List_of_stock_market_indices"
WIKI_SOURCE = "Wikipedia list of stock market indices"
WIKI_HOST = "wikipedia"
WIKI_REASON = (
    "ATA-SPM Scan All: each index the list names, and its article's Yahoo Finance links"
)
#: The User-Agent https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy asks for.
WIKI_AGENT_FORMAT = "AcervatorBot/1.0 ({contact})"
#: The most titles one query takes from a client without bot rights.
WIKI_TITLES_PER_CALL = 50
WIKI_FORMAT = {"format": "json", "formatversion": "2"}
WIKI_LIST_END = "See also"
WIKI_QUOTE_HOST = "finance.yahoo.com"
WIKI_TITLE_JOIN = "|"
WIKI_NAMESPACE_MARK = ":"
WIKI_ERROR_KEY = "error"
WIKI_INFO_KEY = "info"
#: The key a link's address sits under: ``url`` in format version 2, ``*`` in version 1.
WIKI_URL_KEY = "url"
WIKI_CONTENT_KEY = "*"
WIKI_HEADING = re.compile(r"^=+\s*(.*?)\s*=+$")
#: A bullet's first wiki link, after any templates: the article, then the text it shows.
WIKI_BULLET = re.compile(
    r"^\*+\s*(?:\{\{[^}]*\}\}\s*)*\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|([^\]]+))?\]\]"
)
CARET_TICKER = re.compile(r"\^([A-Z0-9][A-Z0-9.\-]*)", re.IGNORECASE)
TICKER_TAIL = ".-"
NO_INDEX_TEXT = "the list names no index"
MAX_TITLE_HOPS = 3


@dataclass(frozen=True)
class ListRead:
    """One source's answer: ``names`` it listed, or ``refusal`` saying why it listed none."""

    source: str
    names: tuple = ()
    refusal: str = ""


@dataclass(frozen=True)
class IndexEntry:
    """One index a list names: its ``name``, its Yahoo chart ``ticker``, empty for none, and the source's ``code``."""

    name: str
    ticker: str = ""
    code: str = ""


_KEPT: dict[str, tuple[float, ListRead]] = {}
_KEPT_LOCK = threading.Lock()


def _text_at(url: str, timeout_s: float, agent: str = CLIENT_AGENT) -> str:
    """The UTF-8 text ``url`` answers under the User-Agent ``agent``."""
    request = SafeRequest(url)
    request.add_header("User-Agent", agent)
    with safe_urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8")


def _mapping(value: Any) -> dict:
    """``value`` while it is a dict, else an empty dict."""
    return value if isinstance(value, dict) else {}


def _json_at(
    url: str, params: dict, timeout_s: float, agent: str = CLIENT_AGENT
) -> dict:
    """The JSON object ``url`` answers for ``params`` under ``agent``, empty for any other JSON value."""
    address = f"{url}?{urllib.parse.urlencode(params)}"
    return _mapping(json.loads(_text_at(address, timeout_s, agent)))


@dataclass(frozen=True)
class _ListAsk:
    """One list read: its source, API log host and reason, address, parser and empty answer."""

    source: str
    host: str
    reason: str
    url: str
    parse: Callable[[float], Iterable[Any]]
    empty_text: str


def _kept_read(ask: _ListAsk) -> ListRead:
    """``ask``'s ``ListRead``: one kept under ``REFRESH_S`` old, else read, logged and kept."""
    with _KEPT_LOCK:
        held = _KEPT.get(ask.source)
    if held is not None and time.monotonic() - held[0] < REFRESH_S:
        return held[1]
    start = time.monotonic()
    try:
        names = tuple(ask.parse(LIST_TIMEOUT_S))
    except READ_ERRORS as exc:
        names, refusal = (), f"{type(exc).__name__}: {exc}"
    else:
        refusal = "" if names else ask.empty_text
    record_api(
        exchange=ask.host,
        action=FETCH_MARKETS_ACTION,
        reason=ask.reason,
        endpoint=ask.url,
        params={},
        result=refusal or LIST_RESULT_FORMAT.format(count=len(names)),
        elapsed_ms=(time.monotonic() - start) * 1000,
        level=API_LEVEL_WARNING if refusal else API_LEVEL_SUCCESS,
    )
    answered = ListRead(source=ask.source, names=names, refusal=refusal)
    if refusal:
        logger.info(LIST_REFUSED_LOG, ask.source, refusal)
        return answered
    with _KEPT_LOCK:
        _KEPT[ask.source] = (time.monotonic(), answered)
    return answered


def directory_symbols(text: str, field: str) -> list:
    """Each stock symbol in ``field`` of one directory file, ETFs and test issues left out, chart-spelled."""
    lines = [one for one in text.splitlines() if one.strip()]
    if not lines:
        return []
    header = [one.strip() for one in lines[0].split(FIELD_SEPARATOR)]
    for wanted in (field, ETF_FIELD, TEST_FIELD):
        if wanted not in header:
            raise ValueError(NO_COLUMN_TEXT.format(field=wanted))
    at_symbol = header.index(field)
    flags = (header.index(ETF_FIELD), header.index(TEST_FIELD))
    found: list = []
    for line in lines[1:]:
        cells = line.split(FIELD_SEPARATOR)
        if line.startswith(TRAILER_PREFIX) or len(cells) < len(header):
            continue
        if any(cells[at].strip() == FLAG_YES for at in flags):
            continue
        symbol = cells[at_symbol].strip().upper()
        if EQUITY_SYMBOL.fullmatch(symbol):
            found.append(symbol.replace(CLASS_MARK, CHART_CLASS_MARK))
    return found


def _nasdaq_parse(timeout_s: float) -> tuple:
    """Every stock symbol both directory files list, sorted, each once."""
    held = set(
        directory_symbols(_text_at(NASDAQ_LISTED_URL, timeout_s), NASDAQ_SYMBOL_FIELD)
    )
    held.update(
        directory_symbols(_text_at(OTHER_LISTED_URL, timeout_s), OTHER_SYMBOL_FIELD)
    )
    return tuple(sorted(held))


def nasdaq_equities() -> ListRead:
    """Every US exchange-listed stock Nasdaq Trader's symbol directory names, ETFs left out."""
    return _kept_read(
        _ListAsk(
            NASDAQ_SOURCE,
            NASDAQ_HOST,
            NASDAQ_REASON,
            NASDAQ_LISTED_URL,
            _nasdaq_parse,
            NO_EQUITY_TEXT,
        )
    )


def api_currencies(text: str) -> list:
    """The currencies one EXR csvdata answer quotes on its newest date, with the euro."""
    dated = [
        (str(one.get(DATE_FIELD) or ""), str(one.get(CURRENCY_FIELD) or "").upper())
        for one in csv.DictReader(io.StringIO(text))
    ]
    held = [(day, code) for day, code in dated if day and CURRENCY_CODE.fullmatch(code)]
    if not held:
        return []
    newest = max(day for day, _code in held)
    return sorted({code for day, code in held if day == newest} | {ECB_BASE})


def file_currencies(text: str) -> list:
    """The currencies the ECB's daily reference file quotes, with the euro."""
    found = set(FILE_CURRENCY.findall(text))
    return sorted(found | {ECB_BASE}) if found else []


def _currency_read(source: str, url: str, parse: Callable[[str], list]) -> ListRead:
    """``source``'s currencies, ``parse`` reading the text ``url`` answers."""
    return _kept_read(
        _ListAsk(
            source,
            ECB_HOST,
            ECB_REASON,
            url,
            lambda timeout_s: parse(_text_at(url, timeout_s)),
            NO_CURRENCY_TEXT,
        )
    )


def ecb_currencies() -> tuple[ListRead, ...]:
    """The ECB data API's currencies, then its daily file's where the API refuses."""
    first = _currency_read(ECB_API_SOURCE, ECB_API_URL, api_currencies)
    if first.names:
        return (first,)
    return (first, _currency_read(ECB_FILE_SOURCE, ECB_FILE_URL, file_currencies))


def fred_ticker(series_id: Any) -> str:
    """The Yahoo chart ticker one FRED series id names: ``FRED_TICKERS``, else a caret and a Nasdaq code."""
    held = str(series_id or "").strip().upper()
    if held in FRED_TICKERS:
        return FRED_TICKERS[held]
    code = (
        held[len(FRED_NASDAQ_PREFIX) :] if held.startswith(FRED_NASDAQ_PREFIX) else ""
    )
    return INDEX_TICKER_MARK + code if code else ""


def _fred_refusal(exc: urllib.error.HTTPError) -> str:
    """The ``FRED_ERROR_KEY`` text one refused FRED call answers, else ``exc`` itself."""
    try:
        held = _mapping(json.loads(exc.read().decode("utf-8")))
    except (OSError, ValueError):
        held = {}
    return str(held.get(FRED_ERROR_KEY) or exc)


def _fred_page(api_key: str, offset: int, timeout_s: float) -> dict:
    """One page of ``FRED_INDEX_CATEGORY`` series from ``offset``; a refusal raises ``_fred_refusal`` as ValueError."""
    params = {
        "category_id": FRED_INDEX_CATEGORY,
        "api_key": api_key,
        "file_type": FRED_FILE_TYPE,
        "limit": FRED_PAGE_LIMIT,
        "offset": int(offset),
    }
    try:
        return _json_at(FRED_SERIES_URL, params, timeout_s)
    except urllib.error.HTTPError as exc:
        raise ValueError(_fred_refusal(exc)) from exc


def fred_series(api_key: str, timeout_s: float) -> list:
    """Each series ``FRED_INDEX_CATEGORY`` lists as an ``IndexEntry`` paired by ``fred_ticker``, every page read."""
    found: list = []
    offset = 0
    while True:
        page = _fred_page(api_key, offset, timeout_s)
        series = [_mapping(one) for one in page.get(FRED_SERIES_KEY) or []]
        offset += len(series)
        for one in series:
            code = str(one.get(FRED_ID_KEY) or "")
            if code:
                name = str(one.get(FRED_TITLE_KEY) or code)
                found.append(IndexEntry(name=name, ticker=fred_ticker(code), code=code))
        total = page.get(FRED_COUNT_KEY)
        if not series or not isinstance(total, int) or offset >= total:
            return found


def fred_indices(api_key: Any) -> ListRead:
    """The series FRED's stock market index category lists, or ``FRED_NO_KEY_TEXT`` while ``api_key`` is empty."""
    key = str(api_key or "").strip()
    if not key:
        logger.info(LIST_REFUSED_LOG, FRED_SOURCE, FRED_NO_KEY_TEXT)
        return ListRead(source=FRED_SOURCE, refusal=FRED_NO_KEY_TEXT)
    logger.info(FRED_NOTICE)
    return _kept_read(
        _ListAsk(
            FRED_SOURCE,
            FRED_HOST,
            FRED_REASON,
            FRED_SERIES_URL,
            lambda timeout_s: fred_series(key, timeout_s),
            NO_SERIES_TEXT,
        )
    )


def wiki_agent() -> str:
    """The ``WIKI_AGENT_FORMAT`` User-Agent naming the project's public address as its contact."""
    from ..trading.ata_spm_push import ORGANIZATION_URL

    return WIKI_AGENT_FORMAT.format(contact=ORGANIZATION_URL)


def _wiki_answer(params: dict, timeout_s: float, agent: str) -> dict:
    """The MediaWiki answer to ``params``; an answer holding ``WIKI_ERROR_KEY`` raises its ``WIKI_INFO_KEY`` as ValueError."""
    answer = _json_at(WIKI_API_URL, {**WIKI_FORMAT, **params}, timeout_s, agent)
    if WIKI_ERROR_KEY in answer:
        held = answer[WIKI_ERROR_KEY]
        raise ValueError(str(_mapping(held).get(WIKI_INFO_KEY) or held))
    return answer


def list_indices(text: Any) -> list:
    """Each ``(article, name)`` a bullet's first link names before the ``WIKI_LIST_END`` heading, each article once."""
    found: dict = {}
    for line in str(text or "").splitlines():
        held = line.strip()
        heading = WIKI_HEADING.match(held)
        if heading and heading.group(1) == WIKI_LIST_END:
            break
        link = WIKI_BULLET.match(held)
        if link is None or WIKI_NAMESPACE_MARK in link.group(1):
            continue
        article = link.group(1).strip()
        if article:
            found.setdefault(article, (link.group(2) or article).strip())
    return list(found.items())


def article_ticker(urls: Iterable[Any]) -> str:
    """The caret ticker the most ``urls`` name, the first one named breaking a tie, empty for none."""
    counts: Counter = Counter()
    for url in urls:
        for code in CARET_TICKER.findall(urllib.parse.unquote(str(url))):
            ticker = code.upper().rstrip(TICKER_TAIL)
            if ticker:
                counts[INDEX_TICKER_MARK + ticker] += 1
    return counts.most_common(1)[0][0] if counts else ""


def _resolved(title: str, moved: dict) -> str:
    """``title`` after the normalisations and redirects ``moved`` names, at most ``MAX_TITLE_HOPS`` of them."""
    held = title
    for _hop in range(MAX_TITLE_HOPS):
        if held not in moved:
            break
        held = moved[held]
    return held


def _batch_links(titles: list, timeout_s: float, agent: str) -> dict:
    """Each of ``titles``' ``WIKI_QUOTE_HOST`` link addresses, every continuation of the answer read."""
    params = {
        "action": "query",
        "prop": "extlinks",
        "ellimit": "max",
        "elquery": WIKI_QUOTE_HOST,
        "redirects": "1",
        "titles": WIKI_TITLE_JOIN.join(titles),
    }
    moved: dict = {}
    links: dict = {}
    more: dict = {}
    while True:
        answer = _wiki_answer({**params, **more}, timeout_s, agent)
        query = _mapping(answer.get("query"))
        hops = list(query.get("normalized") or []) + list(query.get("redirects") or [])
        for hop in (_mapping(one) for one in hops):
            moved[str(hop.get("from"))] = str(hop.get("to"))
        for page in (_mapping(one) for one in query.get("pages") or []):
            urls = [
                _mapping(one).get(WIKI_URL_KEY) or _mapping(one).get(WIKI_CONTENT_KEY)
                for one in page.get("extlinks") or []
            ]
            links.setdefault(str(page.get("title")), []).extend(
                str(url) for url in urls if url
            )
        asked = more
        more = {
            str(key): str(value)
            for key, value in _mapping(answer.get("continue")).items()
        }
        if not more or more == asked:
            break
    return {title: links.get(_resolved(title, moved), []) for title in titles}


def _wiki_parse(timeout_s: float) -> tuple:
    """Each index ``list_indices`` reads off ``WIKI_LIST_PAGE``, paired by ``article_ticker`` with its article's links."""
    agent = wiki_agent()
    page = _wiki_answer(
        {"action": "parse", "prop": "wikitext", "page": WIKI_LIST_PAGE},
        timeout_s,
        agent,
    )
    listed = list_indices(_mapping(page.get("parse")).get("wikitext"))
    articles = [article for article, _name in listed]
    links: dict = {}
    for at in range(0, len(articles), WIKI_TITLES_PER_CALL):
        batch = articles[at : at + WIKI_TITLES_PER_CALL]
        links.update(_batch_links(batch, timeout_s, agent))
    return tuple(
        IndexEntry(
            name=name, ticker=article_ticker(links.get(article, ())), code=article
        )
        for article, name in listed
    )


def wikipedia_indices() -> ListRead:
    """Every index the Wikipedia list of stock market indices names, each with its article's Yahoo chart ticker."""
    return _kept_read(
        _ListAsk(
            WIKI_SOURCE,
            WIKI_HOST,
            WIKI_REASON,
            WIKI_API_URL,
            _wiki_parse,
            NO_INDEX_TEXT,
        )
    )


__all__ = [
    "ECB_API_SOURCE",
    "ECB_FILE_SOURCE",
    "FRED_SOURCE",
    "IndexEntry",
    "ListRead",
    "NASDAQ_SOURCE",
    "WIKI_SOURCE",
    "api_currencies",
    "article_ticker",
    "directory_symbols",
    "ecb_currencies",
    "file_currencies",
    "fred_indices",
    "fred_ticker",
    "list_indices",
    "nasdaq_equities",
    "wikipedia_indices",
]
