"""The public market lists ATA-SPM's Scan All reads where no venue lists a Sector."""

from __future__ import annotations

import csv
import io
import logging
import re
import threading
import time
from dataclasses import dataclass
from typing import Callable, Iterable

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


@dataclass(frozen=True)
class ListRead:
    """One source's answer: ``names`` it listed, or ``refusal`` saying why it listed none."""

    source: str
    names: tuple = ()
    refusal: str = ""


_KEPT: dict[str, tuple[float, ListRead]] = {}
_KEPT_LOCK = threading.Lock()


def _text_at(url: str, timeout_s: float) -> str:
    """The UTF-8 text ``url`` answers under ``CLIENT_AGENT``."""
    request = SafeRequest(url)
    request.add_header("User-Agent", CLIENT_AGENT)
    with safe_urlopen(request, timeout=timeout_s) as response:
        return response.read().decode("utf-8")


@dataclass(frozen=True)
class _ListAsk:
    """One list read: its source, API log host and reason, address, parser and empty answer."""

    source: str
    host: str
    reason: str
    url: str
    parse: Callable[[float], Iterable[str]]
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


__all__ = [
    "ECB_API_SOURCE",
    "ECB_FILE_SOURCE",
    "ListRead",
    "NASDAQ_SOURCE",
    "api_currencies",
    "directory_symbols",
    "ecb_currencies",
    "file_currencies",
    "nasdaq_equities",
]
