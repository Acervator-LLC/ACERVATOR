"""Each venue's documented candle sizes: ``available_timeframes`` and each venue connector read this one record."""

from __future__ import annotations

from typing import Iterable

# Master ordered list — matches phantom_balance.TIMEFRAME_ORDER
ALL_TIMEFRAMES: tuple[str, ...] = (
    "1m",
    "5m",
    "15m",
    "30m",
    "1h",
    "2h",
    "4h",
    "6h",
    "12h",
    "1d",
    "1w",
)

#: The ``ALL_TIMEFRAMES`` sizes up to 1d, each dividing a UTC day, that ``PriceMinutes.candles`` builds.
RECORDED_TIMEFRAMES: tuple[str, ...] = ALL_TIMEFRAMES[: ALL_TIMEFRAMES.index("1d") + 1]

#: The sizes the Charts tab's timeframe picker offers, which the SMS page also offers as batch intervals.
CHART_TIMEFRAMES: tuple[str, ...] = ("1m", "5m", "15m", "1h", "4h", "1d", "1w")

#: Each size and the word one venue's own candle route takes for it.
VENUE_CANDLE_WORDS: dict[str, dict[str, str]] = {
    # Coinbase's Get Public Product Candles page, its granularity enum.
    "coinbase": {
        "1m": "ONE_MINUTE",
        "5m": "FIVE_MINUTE",
        "15m": "FIFTEEN_MINUTE",
        "30m": "THIRTY_MINUTE",
        "1h": "ONE_HOUR",
        "2h": "TWO_HOUR",
        "4h": "FOUR_HOUR",
        "6h": "SIX_HOUR",
        "1d": "ONE_DAY",
    },
    # Alpaca's Historical bars page, its timeframe parameter.
    "alpaca": {
        "1m": "1Min",
        "5m": "5Min",
        "15m": "15Min",
        "30m": "30Min",
        "1h": "1Hour",
        "2h": "2Hour",
        "4h": "4Hour",
        "6h": "6Hour",
        "12h": "12Hour",
        "1d": "1Day",
        "1w": "1Week",
    },
    # Interactive Brokers' Historical Market Data pages, their bar sizes.
    "ibkr": {
        "1m": "1min",
        "5m": "5min",
        "15m": "15min",
        "30m": "30min",
        "1h": "1h",
        "2h": "2h",
        "4h": "4h",
        "1d": "1d",
        "1w": "1w",
    },
    # Webull's three Historical Bars pages, their timespan enum.
    "webull": {
        "1m": "M1",
        "5m": "M5",
        "15m": "M15",
        "30m": "M30",
        "1h": "M60",
        "2h": "M120",
        "4h": "M240",
        "1d": "D",
        "1w": "W",
    },
    # Each of these connectors answers no bar.
    "etrade": {},
    "schwab": {},
    "tastytrade": {},
}

# Per-exchange explicit allow-lists. Keys are normalized to lowercase
# (use ``available_timeframes`` rather than reading this directly).
_AVAILABILITY: dict[str, frozenset[str]] = {
    # Binance — supports 1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h,
    # 6h, 8h, 12h, 1d, 3d, 1w, 1M. Acervator only uses the standard set.
    "binance": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # Kraken — supports 1m, 5m, 15m, 30m, 1h, 4h, 1d, 1w (no 2h/6h/12h).
    "kraken": frozenset({"1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"}),
    # Read from ccxt 4.5.85 `exchange.timeframes` after a public
    # `load_markets()`: kucoin publishes fourteen granularities and
    # ALL_TIMEFRAMES draws eleven of them, which is this row. The three it
    # leaves are 3m, 8h and 1M.
    "kucoin": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # Bybit, OKX — comprehensive coverage. Use full standard set.
    "bybit": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    "okx": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # OKX US subclasses OKX in ccxt and publishes the same fourteen
    # granularities, eleven of which ALL_TIMEFRAMES draws.
    "okxus": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # Read from ccxt 4.5.76 `exchange.timeframes` after a public
    # `load_markets()`.
    "bitfinex": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "4h", "6h", "12h", "1d", "1w"}
    ),
    "bitget": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # Bitstamp's ohlc step stops at 259200 seconds, three days, so it serves no weekly candle.
    "bitstamp": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d"}
    ),
    # Read from ccxt 4.5.85 `exchange.timeframes` after a public
    # `load_markets()`: cryptocom publishes twelve granularities and
    # ALL_TIMEFRAMES draws ten of them, which is this row. The two it leaves are
    # 2w and 1M, and 2h is the one ALL_TIMEFRAMES holds that cryptocom does not
    # publish.
    "cryptocom": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "4h", "6h", "12h", "1d", "1w"}
    ),
    "gateio": frozenset({"1m", "5m", "15m", "30m", "1h", "2h", "4h", "1d", "1w"}),
    "gemini": frozenset({"1m", "5m", "15m", "30m", "1h", "6h", "1d"}),
    "huobi": frozenset({"1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"}),
    # Read from ccxt 4.5.85 ``options['timeframes']``, which mexc keys by market
    # kind. Its spot map publishes nine granularities and its swap map ten, the
    # swap's extra one being 8h. ALL_TIMEFRAMES draws eight of the nine both
    # maps share, which is this row, so one row serves a spot pair and a
    # perpetual alike. The one both publish and ALL_TIMEFRAMES leaves is 1M, and
    # 2h, 6h and 12h are the three ALL_TIMEFRAMES holds that mexc publishes on
    # neither map.
    "mexc": frozenset({"1m", "5m", "15m", "30m", "1h", "4h", "1d", "1w"}),
    "poloniex": frozenset(
        {"1m", "5m", "15m", "30m", "1h", "2h", "4h", "6h", "12h", "1d", "1w"}
    ),
    # Robinhood publishes no candle path, so PriceMinutes builds its candles from its best price.
    "robinhood": frozenset(RECORDED_TIMEFRAMES),
    **{venue: frozenset(words) for venue, words in VENUE_CANDLE_WORDS.items()},
}


def available_timeframes(exchange_id: str | None) -> tuple[str, ...]:
    """Return the ordered tuple of timeframes the given exchange supports.

    Unknown exchange → the full ``ALL_TIMEFRAMES`` tuple (permissive
    fallback so we never wrongly hide a TF an exchange actually
    supports). Empty/None exchange → same fallback.
    """
    if not exchange_id:
        return ALL_TIMEFRAMES
    key = exchange_id.strip().lower()
    allow = _AVAILABILITY.get(key)
    if allow is None:
        return ALL_TIMEFRAMES
    return tuple(tf for tf in ALL_TIMEFRAMES if tf in allow)


def is_supported(exchange_id: str | None, timeframe: str) -> bool:
    """Quick check: is a single timeframe supported on this exchange?"""
    return timeframe in available_timeframes(exchange_id)


UNSERVED_CANDLE_FORMAT = (
    "{exchange} serves no {timeframe} candle; the sizes it serves are {served}"
)
"""The wording ``refuse_unserved`` raises."""

NO_SIZES_TEXT = "none"


class UnservedCandle(ValueError):
    """A candle read ``refuse_unserved`` stopped before any venue request."""


def refuse_unserved(
    exchange_id: str | None, timeframe: str, served: Iterable[str]
) -> None:
    """Raise ``UnservedCandle`` naming ``served`` where ``timeframe`` is not one of them."""
    held = [str(one) for one in served]
    if timeframe in held:
        return
    raise UnservedCandle(
        UNSERVED_CANDLE_FORMAT.format(
            exchange=exchange_id,
            timeframe=timeframe,
            served=", ".join(held) or NO_SIZES_TEXT,
        )
    )


def candle_word(exchange_id: str | None, timeframe: str) -> str:
    """The word ``VENUE_CANDLE_WORDS`` holds for ``timeframe`` on ``exchange_id``, after ``refuse_unserved``."""
    words = VENUE_CANDLE_WORDS.get((exchange_id or "").strip().lower(), {})
    refuse_unserved(exchange_id, timeframe, words)
    return words[timeframe]


UNSERVED_TIMEFRAME_FORMAT = (
    "{exchange} does not serve the {chosen} candle. This picker now shows {used}."
)
"""The wording ``unserved_timeframe_notice`` fills in."""

NO_CANDLE_FORMAT = "{exchange} serves no candle, so this bot reads none."
"""The wording ``unserved_timeframe_notice`` gives a venue whose record holds no size."""


def unserved_timeframe_notice(exchange_id: str | None, chosen: str, used: str) -> str:
    """``NO_CANDLE_FORMAT`` for a venue serving none, else ``UNSERVED_TIMEFRAME_FORMAT`` where ``used`` replaced unserved ``chosen``."""
    name = (exchange_id or "").strip()
    if not name or not chosen:
        return ""
    if not available_timeframes(name):
        return NO_CANDLE_FORMAT.format(exchange=name)
    if not used or chosen == used:
        return ""
    if is_supported(name, chosen):
        return ""
    return UNSERVED_TIMEFRAME_FORMAT.format(exchange=name, chosen=chosen, used=used)


def snapped_timeframe(exchange_id: str | None, chosen: str) -> str:
    """The longest ``ALL_TIMEFRAMES`` entry below ``chosen`` that
    ``exchange_id`` serves, which ``BotConfig.__post_init__`` stores as the
    bot's operating timeframe.

    Empty where ``exchange_id`` already serves ``chosen``, where ``chosen`` is
    outside ``ALL_TIMEFRAMES``, and where the venue serves no shorter entry.
    """
    if not chosen or chosen not in ALL_TIMEFRAMES:
        return ""
    served = available_timeframes(exchange_id)
    if chosen in served:
        return ""
    below = ALL_TIMEFRAMES[: ALL_TIMEFRAMES.index(chosen)]
    for shorter in reversed(below):
        if shorter in served:
            return shorter
    return ""


SNAPPED_TIMEFRAME_FORMAT = (
    "{exchange} does not serve the {chosen} candle. This bot operates on "
    "{used} instead, as a forced condition."
)
"""The wording ``snapped_timeframe_notice`` fills in."""


def snapped_timeframe_notice(exchange_id: str | None, chosen: str, used: str) -> str:
    """The ``SNAPPED_TIMEFRAME_FORMAT`` sentence naming ``chosen``, the length
    ``exchange_id`` does not serve, and ``used``, the length the bot was
    snapped to.

    Empty where ``exchange_id`` is unnamed, where either length is missing,
    where ``used`` equals ``chosen``, and where ``is_supported`` holds for
    ``chosen``.
    """
    name = (exchange_id or "").strip()
    if not name or not chosen or not used or chosen == used:
        return ""
    if is_supported(name, chosen):
        return ""
    return SNAPPED_TIMEFRAME_FORMAT.format(exchange=name, chosen=chosen, used=used)


def filter_timeframes(exchange_id: str | None, requested: Iterable[str]) -> list[str]:
    """Filter a list of requested timeframes down to the ones the
    exchange supports. Order-preserving."""
    allow = set(available_timeframes(exchange_id))
    return [tf for tf in requested if tf in allow]


REFRESH_BELOW: dict[str, str] = {"5m": "1m", "30m": "5m", "1h": "30m", "1d": "1h"}
"""The size a bot's TA-IVP refreshes on outside the zone, for each candle size the operator named."""


def refresh_timeframe(exchange_id: str | None, ta_timeframe: str) -> str:
    """The size whose UTC boundaries a bot's TA-IVP refreshes on outside the zone: ``REFRESH_BELOW``'s size where
    the venue serves it, else the longest size the venue serves below ``ta_timeframe``, else ``ta_timeframe``.
    """
    served = available_timeframes(exchange_id)
    if ta_timeframe not in ALL_TIMEFRAMES:
        return served[0] if served else ta_timeframe
    named = REFRESH_BELOW.get(ta_timeframe)
    if named in served:
        return named
    cut = ALL_TIMEFRAMES.index(ta_timeframe)
    below = [tf for tf in served if ALL_TIMEFRAMES.index(tf) < cut]
    return below[-1] if below else ta_timeframe


def read_timeframes(exchange_id: str | None, ta_timeframe: str) -> tuple[str, ...]:
    """The Read Rate ``exchange_id`` offers, ``refresh_timeframe``, or none where it serves no size."""
    if not available_timeframes(exchange_id):
        return ()
    return (refresh_timeframe(exchange_id, ta_timeframe),)


def read_timeframe(exchange_id: str | None, ta_timeframe: str, chosen: str) -> str:
    """``chosen`` where ``read_timeframes`` offers it, else ``refresh_timeframe``."""
    if chosen in read_timeframes(exchange_id, ta_timeframe):
        return chosen
    return refresh_timeframe(exchange_id, ta_timeframe)


def read_rate_notice(exchange_id: str | None, ta_timeframe: str, unserved: str) -> str:
    """``unserved_timeframe_notice`` of ``unserved``, a saved Read Rate, against the size ``read_timeframes`` offers."""
    offered = read_timeframes(exchange_id, ta_timeframe)
    return unserved_timeframe_notice(
        exchange_id, unserved, offered[0] if offered else ""
    )


def ta_timeframe_notice(
    exchange_id: str | None, unserved: str, chosen: str, shown: str
) -> str:
    """``snapped_timeframe_notice`` of ``unserved`` and ``chosen``, else ``unserved_timeframe_notice`` of ``chosen`` and ``shown``."""
    return snapped_timeframe_notice(
        exchange_id, unserved, chosen
    ) or unserved_timeframe_notice(exchange_id, chosen, shown)
