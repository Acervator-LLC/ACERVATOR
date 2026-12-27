"""The header's six P/L figures from each exchange's ``ValueRecord``, with its fiat rates and Unrealised P/L from each portfolio breakdown."""

from __future__ import annotations

import asyncio
import logging
import math
from src.simulator.clone.bubble import clock_time as time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from src.simulator.clone.bubble import ClockDatetime as datetime
from pathlib import Path
from typing import Any, Optional

from ..exchange.history_store import DUST_UNITS
from .ata_spm import MINUTES_PER_HOUR, SECONDS_PER_MINUTE
from .container.config import as_finite_float
from .value_record import RECORD_INTERVAL_S, ValueRecord, record_path, value_at

logger = logging.getLogger("acervator.pnl_periods")

HOUR_S = float(MINUTES_PER_HOUR * SECONDS_PER_MINUTE)
DAY_S = 24 * HOUR_S
WEEK_S = 7 * DAY_S
MONTH_S = 30 * DAY_S
YEAR_S = 365 * DAY_S

#: Each window the header reads P/L over, by name and length back from the newest saved value, in drawing order.
WINDOWS: tuple[tuple[str, float], ...] = (
    ("hour", HOUR_S),
    ("day", DAY_S),
    ("week", WEEK_S),
    ("month", MONTH_S),
    ("year", YEAR_S),
)

#: The window from ``ytd_start_s`` to the newest saved value, drawn after ``WINDOWS``.
YTD_WINDOW = "ytd"

#: The aggregate key each window's dollar figure is published under, in drawing order.
WINDOW_KEYS = {
    name: f"pnl_{name}" for name in (*(one for one, _length in WINDOWS), YTD_WINDOW)
}

#: The aggregate key holding each figure's note, by ``WINDOW_KEYS`` value.
NOTES_KEY = "pnl_notes"

#: The aggregate key the breakdowns' fiat cash rows publish ``fleet_fiat`` under.
FIAT_RATES_KEY = "fiat_rates"

#: The note keys for a figure's start, a window waiting for saved values, and exchanges with no total.
SINCE_NOTE = "since_s"
WAITS_NOTE = "waits"
NO_TOTAL_NOTE = "no_total"

#: The ``WAITS_NOTE`` keys for the window's start, the oldest saved value, and when the window fills.
START_KEY = "start_s"
OLDEST_KEY = "oldest_s"
FILLS_KEY = "fills_s"

#: Seconds past which an exchange's newest saved value no longer counts as its total now.
STALE_S = 3 * RECORD_INTERVAL_S

#: A bot's ``unrealised_pnl`` while its exchange gave no breakdown; the Status tab hides its row at this figure.
UNREALISED_NO_READING = 0.0

#: The ``strftime`` format the log names a saved value's time in.
LOG_TIME_FORMAT = "%Y-%m-%d %H:%M"


@dataclass(frozen=True)
class VenuePnl:
    """One exchange's breakdown at ``at_s`` as ``unrealised`` and ``fiat``, and its saved ``values`` at ``read_s``; ``unread`` with no breakdown."""

    exchange_id: str
    at_s: float = 0.0
    unread: bool = False
    unrealised: dict = field(default_factory=dict)
    fiat: dict = field(default_factory=dict)
    values: tuple = ()
    read_s: float = 0.0


def ytd_start_s(at_s: float, years_later: int = 0) -> float:
    """Local midnight on 1 January of the year holding ``at_s``, or ``years_later`` years on, where ``YTD_WINDOW`` starts."""
    return datetime(datetime.fromtimestamp(at_s).year + years_later, 1, 1).timestamp()


def window_starts(at_s: float) -> dict:
    """Each ``WINDOW_KEYS`` window's start for values up to ``at_s``: its ``WINDOWS`` length back, ``ytd_start_s`` for ``YTD_WINDOW``."""
    starts = {name: at_s - length for name, length in WINDOWS}
    starts[YTD_WINDOW] = ytd_start_s(at_s)
    return starts


def current(reading: VenuePnl) -> bool:
    """Whether ``reading`` holds a saved value within ``STALE_S`` of its ``read_s``."""
    return bool(reading.values) and reading.read_s - reading.values[-1][0] <= STALE_S


def waits_note(name: str, start_s: float, oldest_s: float) -> dict:
    """A ``WAITS_NOTE`` naming ``start_s`` and ``oldest_s``, and when the window fills where ``oldest_s`` is after ``start_s``."""
    note = {START_KEY: start_s, OLDEST_KEY: oldest_s}
    if oldest_s > start_s:
        lengths = dict(WINDOWS)
        note[FILLS_KEY] = (
            ytd_start_s(oldest_s, 1) if name == YTD_WINDOW else oldest_s + lengths[name]
        )
    return note


def window_sum(name: str, held: Iterable[VenuePnl]) -> tuple[Optional[float], dict]:
    """Window ``name``'s change in saved value added over ``held``, with its note, and None until each record covers its start."""
    readings = list(held)
    silent = sorted(one.exchange_id for one in readings if not current(one))
    changes: list = []
    starts: list = []
    waits: dict = {}
    for one in readings:
        if one.exchange_id in silent:
            continue
        newest_s, newest_usd = one.values[-1]
        start_s = window_starts(newest_s)[name]
        then = value_at(one.values, start_s, newest_s)
        if then is None:
            waits = waits or waits_note(name, start_s, one.values[0][0])
            continue
        changes.append(newest_usd - then[1])
        starts.append(then[0])
    note: dict = {NO_TOTAL_NOTE: silent} if silent else {}
    if waits:
        return None, {**note, WAITS_NOTE: waits}
    if not changes:
        return None, note
    return round(math.fsum(changes), 4), {**note, SINCE_NOTE: min(starts)}


def fiat_rates(cash: dict) -> dict:
    """Each fiat cash row's dollar rate, its ``value_usd`` over its ``balance`` as ``SpotPosition`` reads them; None where either is not above zero."""
    rates: dict = {}
    for code, held in cash.items():
        units = as_finite_float(getattr(held, "balance", None))
        value = as_finite_float(getattr(held, "value_usd", None))
        readable = units is not None and value is not None
        if readable and units > DUST_UNITS and value > 0:
            rates[str(code).upper()] = value / units
        else:
            rates[str(code).upper()] = None
    return rates


def venue_reading(
    exchange_id: str,
    positions: Optional[dict],
    markets: dict,
    values: Iterable[tuple],
    read_s: float,
) -> VenuePnl:
    """The ``VenuePnl`` of ``exchange_id`` from each asset's ``unrealized_pnl_usd`` in ``positions``, its ``fiat_rates`` and ``values``."""
    saved = tuple(values)
    if positions is None:
        return VenuePnl(exchange_id, unread=True, values=saved, read_s=read_s)
    unrealised = {}
    for asset in markets:
        held = positions.get(asset)
        figure = as_finite_float(getattr(held, "unrealized_pnl_usd", 0.0)) or 0.0
        unrealised[asset] = figure
    cash = getattr(positions, "cash", None)
    fiat = fiat_rates(cash if isinstance(cash, dict) else {})
    at_s = float(getattr(positions, "read_s", 0.0) or read_s)
    return VenuePnl(exchange_id, at_s, False, unrealised, fiat, saved, read_s)


def write_bot_unrealised(bots: Iterable[Any], reading: VenuePnl) -> None:
    """Set each bot on ``reading``'s exchange's ``stats.unrealised_pnl`` to its asset's figure, ``UNREALISED_NO_READING`` while unread."""
    for bot in bots:
        config = getattr(bot, "config", None)
        if str(getattr(config, "exchange_id", "") or "") != reading.exchange_id:
            continue
        asset = str(getattr(config, "symbol", "") or "").partition("/")[0].upper()
        figure = reading.unrealised.get(asset, UNREALISED_NO_READING)
        bot.stats.unrealised_pnl = float(figure)


def fleet_fiat(readings: list, unread: list) -> dict:
    """The ``FIAT_RATES_KEY`` figure: each fiat code the read exchanges' scans hold, with the first dollar rate one reads, and ``unread``."""
    rates: dict = {}
    for one in readings:
        for code, rate in sorted(one.fiat.items()):
            if rates.get(code) is None:
                rates[code] = rate
    return {"rates": rates, "unread": list(unread)}


def fleet_figures(readings: dict, venues: Iterable[str]) -> dict:
    """Each ``WINDOW_KEYS`` figure from ``window_sum``, its note under ``NOTES_KEY``, and ``FIAT_RATES_KEY``, over ``venues``."""
    held = [
        readings.get(one) or VenuePnl(one, unread=True) for one in sorted(set(venues))
    ]
    unread = sorted(one.exchange_id for one in held if one.unread)
    figures: dict = {FIAT_RATES_KEY: fleet_fiat(held, unread)}
    notes: dict = {}
    for name, key in WINDOW_KEYS.items():
        figures[key], notes[key] = window_sum(name, held) if held else (None, {})
    figures[NOTES_KEY] = notes
    return figures


def fleet_markets(bots: Iterable[Any], exchange_id: str) -> dict:
    """Each asset the bots on ``exchange_id`` trade, upper-cased, with the symbols they trade it on."""
    markets: dict = {}
    for bot in bots:
        config = getattr(bot, "config", None)
        if str(getattr(config, "exchange_id", "") or "") != exchange_id:
            continue
        symbol = str(getattr(config, "symbol", "") or "")
        base = symbol.partition("/")[0]
        if base:
            markets.setdefault(base.upper(), set()).add(symbol)
    return {asset: tuple(sorted(held)) for asset, held in markets.items()}


class PnlReader:
    """Each exchange's breakdown, asked once each ``SPOT_POSITIONS_CACHE_SEC``, and total value, saved each ``RECORD_INTERVAL_S``."""

    def __init__(
        self, folder: Optional[Path] = None, clock: Callable[[], float] = time.time
    ) -> None:
        self._folder = folder
        self._clock = clock
        self._asked_s: dict[str, float] = {}
        self._answers: dict[str, Optional[dict]] = {}
        self._saved_s: dict[str, float] = {}
        self._records: dict[str, ValueRecord] = {}
        self._logged_totals: dict[str, tuple] = {}
        self._logged_windows: dict[str, tuple] = {}

    async def _answer(
        self, connector: Any, exchange_id: str, now_s: float
    ) -> Optional[dict]:
        """``connector.get_spot_positions``, asked again once ``SPOT_POSITIONS_CACHE_SEC`` passed since the last ask."""
        from ..exchange.ccxt_connector import SPOT_POSITIONS_CACHE_SEC

        if now_s - self._asked_s.get(exchange_id, -math.inf) < SPOT_POSITIONS_CACHE_SEC:
            return self._answers.get(exchange_id)
        self._asked_s[exchange_id] = now_s
        reader = getattr(connector, "get_spot_positions", None)
        answer = await reader() if callable(reader) else None
        self._answers[exchange_id] = answer
        return answer

    def _record(self, exchange_id: str) -> ValueRecord:
        """``exchange_id``'s ``ValueRecord``, read from ``record_path`` on first use."""
        held = self._records.get(exchange_id)
        if held is None:
            held = ValueRecord(record_path(exchange_id, self._folder))
            self._records[exchange_id] = held
        return held

    async def _save_total(self, connector: Any, exchange_id: str, now_s: float) -> None:
        """Add ``connector.get_total_value`` to ``exchange_id``'s record at ``now_s``, once each ``RECORD_INTERVAL_S``."""
        if now_s - self._saved_s.get(exchange_id, -math.inf) < RECORD_INTERVAL_S:
            return
        self._saved_s[exchange_id] = now_s
        reader = getattr(connector, "get_total_value", None)
        total = await reader() if callable(reader) else None
        self._log_total(exchange_id, total)
        usd = as_finite_float(getattr(total, "usd", None))
        if usd is None:
            return
        record = await asyncio.to_thread(self._record, exchange_id)
        await asyncio.to_thread(record.add, now_s, usd, now_s)

    async def read(
        self, connector: Any, exchange_id: str, bots: Iterable[Any]
    ) -> VenuePnl:
        """``venue_reading`` of ``exchange_id``'s breakdown and saved values, after ``_save_total`` where a total is due."""
        now_s = self._clock()
        markets = fleet_markets(bots, exchange_id)
        answer = await self._answer(connector, exchange_id, now_s)
        await self._save_total(connector, exchange_id, now_s)
        record = await asyncio.to_thread(self._record, exchange_id)
        reading = venue_reading(exchange_id, answer, markets, record.values, now_s)
        self._log_windows(reading)
        return reading

    def _log_total(self, exchange_id: str, total: Any) -> None:
        """Log whether ``exchange_id`` gave a total value, and from which source, once per change."""
        usd = as_finite_float(getattr(total, "usd", None))
        unpriced = len(getattr(total, "unpriced", ()) or ())
        said = (usd is None, getattr(total, "source", "no reader"), unpriced)
        if said == self._logged_totals.get(exchange_id):
            return
        self._logged_totals[exchange_id] = said
        if usd is not None:
            logger.info(
                "P/L figures of %s: its total value comes from its %s.",
                exchange_id,
                said[1],
            )
            return
        logger.warning(
            "P/L figures of %s: the exchange gave no total value (%s; %d held "
            "currencies without a dollar price), so it adds nothing to the six P/L "
            "figures and each names it.",
            exchange_id,
            said[1],
            unpriced,
        )

    def _log_windows(self, reading: VenuePnl) -> None:
        """Log which of ``reading``'s windows wait for saved values back to their start, once per change."""
        waiting = tuple(
            name for name in WINDOW_KEYS if window_sum(name, [reading])[0] is None
        )
        if waiting == self._logged_windows.get(reading.exchange_id):
            return
        self._logged_windows[reading.exchange_id] = waiting
        oldest = (
            datetime.fromtimestamp(reading.values[0][0]).strftime(LOG_TIME_FORMAT)
            if reading.values
            else "no saved value yet"
        )
        if waiting:
            logger.info(
                "P/L figures of %s: %s wait for saved values back to their start; "
                "the saved values start %s.",
                reading.exchange_id,
                ", ".join(waiting),
                oldest,
            )
            return
        logger.info(
            "P/L figures of %s: every window reads from the saved values since %s.",
            reading.exchange_id,
            oldest,
        )
