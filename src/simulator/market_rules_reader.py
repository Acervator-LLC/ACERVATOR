"""The Simulator's own reader of a venue's public product data into the copy's
record of market rules, read only."""

from __future__ import annotations

import http.client
import json
import re
import ssl
import time
from dataclasses import dataclass
from decimal import Decimal, InvalidOperation
from http import HTTPStatus
from pathlib import Path
from typing import Iterable, Optional

from src.simulator.clone.bubble import RunClock, held_clock
from src.simulator.clone.exchange.base import MarketRules
from src.simulator.clone.exchange.market_rules_store import (
    SETTLE_SEPARATOR,
    SYMBOL_SEPARATOR,
    record_venue,
    recorded_rules,
)

TIMEOUT_S = 20.0
HEADERS = {"Accept": "application/json", "User-Agent": "market-rules-reader/1.0"}
PRODUCT_ID = re.compile(r"[A-Z0-9]+-[A-Z0-9]+")

ANSWER_ID_FIELD = "id"
SIZE_STEP_FIELD = "base_increment"
PRICE_STEP_FIELD = "quote_increment"
MINIMUM_FUNDS_FIELD = "min_market_funds"

UNOPENED_FORMAT = "{symbol} on {venue} does not open: {reason}"
NO_SOURCE = "the Simulator reads no public product data for this venue"
NO_PRODUCT = "the symbol names no product the venue's product data holds"
ANSWERED_FORMAT = "the venue answered {status} {reason} for {product}"
UNANSWERED_FORMAT = "the venue did not answer {product}: {error}"
NOT_A_RECORD_FORMAT = "the venue's answer for {product} is no product record"
NO_SIZE_STEP_FORMAT = "the venue's answer for {product} carries no size step"


@dataclass(frozen=True)
class ProductSource:
    """One venue's public product endpoint: ``host``, its product list ``path``
    and its documented ``requests_per_s``."""

    host: str
    path: str
    requests_per_s: float

    @property
    def listing(self) -> str:
        """The product list's address, which each recorded row names."""
        return f"https://{self.host}{self.path}"


PRODUCT_SOURCES = {
    "coinbase": ProductSource("api.exchange.coinbase.com", "/products", 10.0),
}


@dataclass(frozen=True)
class PublicProduct:
    """One ``symbol`` and the ``rules`` its product answer carries, as
    ``record_venue`` reads a market."""

    symbol: str
    rules: MarketRules


def product_id(symbol: str) -> str:
    """The venue's ``BASE-QUOTE`` product id of a spot ``symbol``, empty for a
    contract or a malformed ``symbol``."""
    base, separator, quote = str(symbol or "").partition(SYMBOL_SEPARATOR)
    held = f"{base}-{quote}".upper()
    if not separator or SETTLE_SEPARATOR in quote or not PRODUCT_ID.fullmatch(held):
        return ""
    return held


def venue_figure(value: object) -> Optional[float]:
    """A decimal string ``value`` the venue publishes as a finite float of zero
    or more, else None."""
    if type(value) is not str:
        return None
    try:
        held = Decimal(value)
    except InvalidOperation:
        return None
    if not held.is_finite() or held < 0:
        return None
    return float(held)


def product_rules(answer: dict) -> MarketRules:
    """The ``MarketRules`` of one product ``answer``: ``SIZE_STEP_FIELD``,
    ``PRICE_STEP_FIELD`` and ``MINIMUM_FUNDS_FIELD``, nothing else published."""
    return MarketRules(
        amount_increment=venue_figure(answer.get(SIZE_STEP_FIELD)),
        price_increment=venue_figure(answer.get(PRICE_STEP_FIELD)),
        min_cost=venue_figure(answer.get(MINIMUM_FUNDS_FIELD)),
    )


class ProductReader:
    """GETs one product answer at a time from ``source``, at most
    ``requests_per_s`` a second."""

    def __init__(self, source: ProductSource) -> None:
        """``source`` names the one host every request reaches."""
        self.source = source
        self._last_s: Optional[float] = None

    def _pace(self) -> None:
        """Sleep until one ``requests_per_s`` interval has passed since the last
        request."""
        if self._last_s is not None:
            wait_s = self._last_s + 1.0 / self.source.requests_per_s - time.monotonic()
            if wait_s > 0.0:
                time.sleep(wait_s)
        self._last_s = time.monotonic()

    def answer(self, product: str) -> tuple[int, str, bytes]:
        """The status, reason and body of one GET of ``product``; ``OSError`` or
        ``HTTPException`` where ``host`` does not answer."""
        self._pace()
        connection = http.client.HTTPSConnection(
            self.source.host, timeout=TIMEOUT_S, context=ssl.create_default_context()
        )
        try:
            connection.request("GET", f"{self.source.path}/{product}", headers=HEADERS)
            response = connection.getresponse()
            return response.status, response.reason, response.read()
        finally:
            connection.close()


def read_product(
    reader: ProductReader, product: str
) -> tuple[Optional[MarketRules], str]:
    """The ``product_rules`` of ``product``'s answer with an empty text, else
    None with the refusal text ``reader`` met."""
    try:
        status, reason, body = reader.answer(product)
    except (OSError, http.client.HTTPException) as exc:
        return None, UNANSWERED_FORMAT.format(product=product, error=exc)
    if status != HTTPStatus.OK:
        return None, ANSWERED_FORMAT.format(
            status=status, reason=reason, product=product
        )
    try:
        answer = json.loads(body)
    except ValueError:
        answer = None
    if not isinstance(answer, dict) or answer.get(ANSWER_ID_FIELD) != product:
        return None, NOT_A_RECORD_FORMAT.format(product=product)
    rules = product_rules(answer)
    if not rules.amount_increment:
        return None, NO_SIZE_STEP_FORMAT.format(product=product)
    return rules, ""


def fill_record(
    markets: Iterable[tuple[str, str, str]], record: Optional[Path] = None
) -> dict[tuple[str, str], str]:
    """Write each ``(venue, symbol, asset_class)`` market ``record`` lacks from
    ``PRODUCT_SOURCES``, and answer each unread market's ``UNOPENED_FORMAT`` line."""
    unread: dict[tuple[str, str], str] = {}
    wanted: dict[str, dict[str, str]] = {}
    for venue, symbol, asset_class in markets:
        key = (str(venue), str(symbol))
        if key in unread or recorded_rules(venue, symbol, asset_class, record).read:
            continue
        source = PRODUCT_SOURCES.get(key[0])
        product = product_id(symbol)
        reason = NO_SOURCE if source is None else ("" if product else NO_PRODUCT)
        if reason:
            unread[key] = UNOPENED_FORMAT.format(
                symbol=symbol, venue=venue, reason=reason
            )
            continue
        wanted.setdefault(key[0], {})[key[1]] = product
    for venue, products in wanted.items():
        reader = ProductReader(PRODUCT_SOURCES[venue])
        read: list[PublicProduct] = []
        for symbol, product in products.items():
            rules, reason = read_product(reader, product)
            if rules is None:
                unread[(venue, symbol)] = UNOPENED_FORMAT.format(
                    symbol=symbol, venue=venue, reason=reason
                )
                continue
            read.append(PublicProduct(symbol, rules))
        if not read:
            continue
        with held_clock(RunClock(time.time())):
            record_venue(
                venue,
                read,
                record,
                complete=False,
                product_ids={
                    one.symbol: (reader.source.listing, products[one.symbol])
                    for one in read
                },
            )
    return unread
