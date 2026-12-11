"""The header's six P/L figures and its fiat rates from each exchange's portfolio breakdown, the stored trade record and ``PriceHistory``."""

from __future__ import annotations

import asyncio
import bisect
import json
import logging
import math
import threading
import time
from array import array
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from ..exchange.history_store import DUST_UNITS, get_store, year_start_s
from .ata_spm import MINUTES_PER_HOUR, SECONDS_PER_MINUTE
from .container.config import DOLLAR_PEGGED_CURRENCIES, as_finite_float
from .market_cycles import MS_PER_S, tablet_marks, tablet_paths
from .stone_tablets.fetcher import STEP_5M_MS
from .stone_tablets.registry import root_lock
from .stone_tablets.storage import read_tablet_file, row_stamp

logger = logging.getLogger("acervator.pnl_periods")

HOUR_S = float(MINUTES_PER_HOUR * SECONDS_PER_MINUTE)
DAY_S = 24 * HOUR_S
WEEK_S = 7 * DAY_S
MONTH_S = 30 * DAY_S
YEAR_S = 365 * DAY_S

#: Each window the header reads P/L over, by name and length back from the answer, in drawing order.
WINDOWS: tuple[tuple[str, float], ...] = (
    ("hour", HOUR_S),
    ("day", DAY_S),
    ("week", WEEK_S),
    ("month", MONTH_S),
    ("year", YEAR_S),
)

#: The window from ``year_start_s`` to the answer, drawn after ``WINDOWS``.
YTD_WINDOW = "ytd"

#: The aggregate key each window's dollar figure is published under, in drawing order.
WINDOW_KEYS = {
    name: f"pnl_{name}" for name in (*(one for one, _length in WINDOWS), YTD_WINDOW)
}

#: The aggregate key holding each figure's note, by ``WINDOW_KEYS`` value.
NOTES_KEY = "pnl_notes"

#: The aggregate key the breakdowns' fiat cash rows publish ``fleet_fiat`` under.
FIAT_RATES_KEY = "fiat_rates"

#: The note keys: a window's start, an exchange that gave no breakdown, and the gaps by reason.
SINCE_NOTE = "since_s"
UNREAD_NOTE = "unread"
MISSING_NOTE = "missing"

#: Why one asset leaves a window without a figure.
MISSING_FILLS = "fills not read whole"
MISSING_PRICE = "no price at the window's start"
MISSING_DOLLARS = "fills priced in no dollar currency"
MISSING_UNITS = "fills sold more than the exchange holds"

#: Seconds between two Stone Tablet closes.
STEP_S = STEP_5M_MS / MS_PER_S

#: The most a window's start mark sits before its nominal start.
MARK_LEAD_S = 2 * STEP_S

#: How far back ``PriceSeries`` keeps every answer before keeping one per ``STEP_S``.
FULL_GRAIN_S = HOUR_S + MARK_LEAD_S

#: The oldest mark ``PriceHistory`` keeps whole: the month window, its lead and one step.
KEPT_S = MONTH_S + MARK_LEAD_S + STEP_S

#: A bot's ``unrealised_pnl`` while its exchange gave no breakdown; the Status tab hides its row at this figure.
UNREALISED_NO_READING = 0.0


@dataclass(frozen=True)
class WindowFigure:
    """One window's dollar P/L from ``since_s`` to ``until_s``, or None with ``missing`` reason and asset pairs."""

    usd: Optional[float]
    since_s: float
    until_s: float
    missing: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class VenuePnl:
    """One exchange's ``windows`` at its answer ``at_s``, each asset's ``unrealised`` figure and each fiat cash row's dollar rate in ``fiat``, none while ``unread``."""

    exchange_id: str
    at_s: float = 0.0
    windows: dict = field(default_factory=dict)
    unread: bool = False
    unrealised: dict = field(default_factory=dict)
    fiat: dict = field(default_factory=dict)


class PriceSeries:
    """One asset's dollar price at each moment held, oldest first, in ``times`` and ``prices``."""

    def __init__(self) -> None:
        self.times = array("d")
        self.prices = array("d")

    def add(self, at_s: float, usd: float) -> None:
        """Hold ``usd`` at ``at_s``, keeping one mark per ``STEP_S`` past ``FULL_GRAIN_S`` and none past ``KEPT_S``."""
        if self.times and at_s <= self.times[-1]:
            return
        self.times.append(at_s)
        self.prices.append(usd)
        kept_t = array("d")
        kept_p = array("d")
        for at, price in zip(self.times, self.prices):
            if at < at_s - KEPT_S:
                continue
            if (
                at < at_s - FULL_GRAIN_S
                and kept_t
                and math.floor(at / STEP_S) == math.floor(kept_t[-1] / STEP_S)
            ):
                continue
            kept_t.append(at)
            kept_p.append(price)
        self.times, self.prices = kept_t, kept_p

    def at_or_before(self, at_s: float) -> Optional[tuple[float, float]]:
        """The newest (time, price) held at or before ``at_s``, or None."""
        index = bisect.bisect_right(self.times, at_s)
        if index == 0:
            return None
        return self.times[index - 1], self.prices[index - 1]


@dataclass(frozen=True)
class TabletPrices:
    """One asset's tablet closes by candle open: each ``anchor_opens`` candle, then every candle inside ``KEPT_S``, and when its newest candle closes."""

    file_marks: tuple = ()
    opens_s: tuple = ()
    closes: tuple = ()
    covered_until_s: float = 0.0
    anchor_opens: tuple = ()


def anchor_opens(starts: Iterable[float], now_s: float) -> tuple:
    """The open in milliseconds of the candle each of ``starts`` older than ``KEPT_S`` takes its close from, in time order."""
    oldest_s = now_s - KEPT_S
    opens = {
        int((math.floor(start / STEP_S) * STEP_S - STEP_S) * MS_PER_S)
        for start in starts
        if start < oldest_s
    }
    return tuple(sorted(opens))


def tablet_prices(
    root: Path,
    market: tuple[str, str],
    now_s: float,
    held: TabletPrices,
    anchors_ms: tuple = (),
) -> TabletPrices:
    """``market``'s ``TabletPrices`` from its tablet files under ``root``, each of ``anchors_ms`` met by a row within ``MARK_LEAD_S`` before it.

    ``held`` stands while ``tablet_marks`` and ``anchors_ms`` are both unchanged.
    """
    paths = tablet_paths(root, market, now_s)
    marks = tablet_marks(paths)
    if marks == held.file_marks and tuple(anchors_ms) == held.anchor_opens:
        return held
    with root_lock(root):
        files = [read_tablet_file(path) for path in paths if path.exists()]
    stored = [row for one in files if one is not None for row in one.rows]
    stamps = [row_stamp(row) for row in stored]
    oldest_ms = (now_s - KEPT_S - STEP_S) * MS_PER_S
    kept = [row for row, stamp in zip(stored, stamps) if stamp >= oldest_ms]
    lead_ms = MARK_LEAD_S * MS_PER_S
    anchored: dict = {}
    for open_ms in anchors_ms:
        index = bisect.bisect_right(stamps, open_ms)
        if index and open_ms - stamps[index - 1] <= lead_ms:
            if stamps[index - 1] < oldest_ms:
                anchored[stamps[index - 1]] = stored[index - 1]
    picked = [anchored[stamp] for stamp in sorted(anchored)] + kept
    rows = json.loads(b"[" + b",".join(picked) + b"]") if picked else []
    opens = tuple(float(row[0]) / MS_PER_S for row in rows)
    closes = tuple(float(row[4]) for row in rows)
    covered = 0.0 if not stamps else (stamps[-1] + STEP_5M_MS) / MS_PER_S
    return TabletPrices(marks, opens, closes, covered, tuple(anchors_ms))


class PriceHistory:
    """Each (exchange id, asset)'s dollar price from its Stone Tablet closes and each breakdown answer."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._tablets: dict[tuple[str, str], TabletPrices] = {}
        self._answers: dict[tuple[str, str], PriceSeries] = {}

    def note_answer(self, exchange_id: str, positions: dict, at_s: float) -> None:
        """Hold each position's ``value_usd`` over its ``balance`` at ``at_s``, where both are above zero."""
        with self._lock:
            for asset, held in positions.items():
                units = as_finite_float(getattr(held, "balance", None))
                value = as_finite_float(getattr(held, "value_usd", None))
                if units is None or value is None or units <= DUST_UNITS or value <= 0:
                    continue
                key = (str(exchange_id), str(asset).upper())
                self._answers.setdefault(key, PriceSeries()).add(at_s, value / units)

    def read_tablets(
        self,
        root: Path,
        markets: Iterable[tuple[str, str]],
        now_s: float,
        anchors_ms: tuple = (),
    ) -> None:
        """Hold ``tablet_prices`` of each (exchange id, asset) in ``markets``, with ``anchors_ms``, for ``mark_at``."""
        for market in markets:
            with self._lock:
                held = self._tablets.get(market, TabletPrices())
            read = tablet_prices(root, market, now_s, held, anchors_ms)
            with self._lock:
                self._tablets[market] = read

    def file_marks(self, exchange_id: str) -> tuple:
        """Each held tablet's ``file_marks`` on ``exchange_id``, by asset, which move when its closes do."""
        with self._lock:
            return tuple(
                sorted(
                    (key[1], held.file_marks)
                    for key, held in self._tablets.items()
                    if key[0] == exchange_id
                )
            )

    def mark_at(
        self, exchange_id: str, asset: str, at_s: float
    ) -> Optional[tuple[float, float]]:
        """The newest (time, dollar price) at or before ``at_s`` within ``MARK_LEAD_S``: an answer, or a tablet close at its candle's end."""
        key = (str(exchange_id), str(asset).upper())
        with self._lock:
            tablet = self._tablets.get(key)
            series = self._answers.get(key)
            answered = series.at_or_before(at_s) if series is not None else None
        found = [answered] if answered is not None else []
        if tablet is not None and tablet.covered_until_s >= at_s:
            boundary = math.floor(at_s / STEP_S) * STEP_S
            index = bisect.bisect_right(tablet.opens_s, boundary - STEP_S)
            if index > 0:
                found.append(
                    (tablet.opens_s[index - 1] + STEP_S, tablet.closes[index - 1])
                )
        if not found:
            return None
        newest = max(found)
        return newest if at_s - newest[0] <= MARK_LEAD_S else None


def dollar_quote(symbol: str) -> bool:
    """Whether ``symbol``'s quote is one ``DOLLAR_PEGGED_CURRENCIES`` names."""
    return str(symbol).partition("/")[2].upper() in DOLLAR_PEGGED_CURRENCIES


def inside(row: dict, since_s: float, until_s: float) -> bool:
    """Whether ``row``'s timestamp falls after ``since_s`` and at or before ``until_s``."""
    return since_s < float(row["timestamp"]) <= until_s


def window_flows(
    rows: Iterable[dict], since_s: float, until_s: float
) -> tuple[float, float]:
    """Units bought less sold ``inside`` the window, and dollars sales brought in less purchases and fees."""
    units = 0.0
    dollars = 0.0
    for row in rows:
        if not inside(row, since_s, until_s):
            continue
        amount = float(row["amount"])
        cost = amount * float(row["price"])
        fee = float(row.get("fee") or 0.0)
        if row["side"] == "BUY":
            units += amount
            dollars -= cost + fee
        else:
            units -= amount
            dollars += cost - fee
    return units, dollars


def asset_window(
    held: Any,
    rows: list,
    mark: Optional[tuple[float, float]],
    since_s: float,
    until_s: float,
) -> tuple[Optional[float], str]:
    """``held``'s value, less its units at ``since_s`` times ``mark``'s price, plus ``window_flows``; else None and a ``MISSING_PRICE`` or ``MISSING_UNITS`` reason."""
    units_now = as_finite_float(getattr(held, "balance", 0.0)) or 0.0
    value_now = as_finite_float(getattr(held, "value_usd", 0.0)) or 0.0
    bought, dollars = window_flows(rows, since_s, until_s)
    units_then = units_now - bought
    gross = sum(float(row["amount"]) for row in rows if inside(row, since_s, until_s))
    tolerance = max(DUST_UNITS, 1e-6 * max(units_now, gross))
    if units_then < -tolerance:
        return None, MISSING_UNITS
    if abs(units_then) <= tolerance:
        return value_now + dollars, ""
    if mark is None:
        return None, MISSING_PRICE
    return value_now - units_then * mark[1] + dollars, ""


def window_starts(at_s: float) -> dict:
    """Each ``WINDOW_KEYS`` window's nominal start for an answer at ``at_s``: its ``WINDOWS`` length back, and ``year_start_s`` for ``YTD_WINDOW``."""
    starts = {name: at_s - length for name, length in WINDOWS}
    starts[YTD_WINDOW] = year_start_s()
    return starts


def venue_window(
    exchange_id: str,
    positions: dict,
    markets: dict,
    rows: list,
    whole: Callable[[str, float], bool],
    prices: PriceHistory,
    start_s: float,
) -> WindowFigure:
    """One window from its nominal ``start_s`` to the answer's ``read_s``, over ``markets``, each asset the fleet trades with its symbols."""
    at_s = float(getattr(positions, "read_s", 0.0) or time.time())
    usd = 0.0
    missing: list = []
    starts = []
    for asset, symbols in markets.items():
        mark = prices.mark_at(exchange_id, asset, start_s)
        since_s = mark[0] if mark is not None else start_s
        starts.append(since_s)
        held = [row for row in rows if row["symbol"] in symbols]
        if any(not whole(symbol, since_s) for symbol in symbols):
            missing.append((MISSING_FILLS, asset))
            continue
        if any(
            not dollar_quote(row["symbol"])
            for row in held
            if inside(row, since_s, at_s)
        ):
            missing.append((MISSING_DOLLARS, asset))
            continue
        figure, why = asset_window(positions.get(asset), held, mark, since_s, at_s)
        if figure is None:
            missing.append((why, asset))
            continue
        usd += figure
    since = min(starts, default=start_s)
    return WindowFigure(None if missing else round(usd, 4), since, at_s, tuple(missing))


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


def venue_pnl(
    exchange_id: str,
    positions: Optional[dict],
    markets: dict,
    rows: list,
    whole: Callable[[str, float], bool],
    prices: PriceHistory,
) -> VenuePnl:
    """``exchange_id``'s ``unrealized_pnl_usd`` by asset over ``markets``, each ``window_starts`` window's ``venue_window`` and ``fiat_rates``; unread with no ``positions``."""
    if positions is None:
        return VenuePnl(exchange_id, unread=True)
    unrealised = {}
    for asset in markets:
        held = positions.get(asset)
        figure = as_finite_float(getattr(held, "unrealized_pnl_usd", 0.0)) or 0.0
        unrealised[asset] = figure
    at_s = float(getattr(positions, "read_s", 0.0) or time.time())
    windows = {
        name: venue_window(exchange_id, positions, markets, rows, whole, prices, start)
        for name, start in window_starts(at_s).items()
    }
    cash = getattr(positions, "cash", None)
    fiat = fiat_rates(cash if isinstance(cash, dict) else {})
    return VenuePnl(exchange_id, at_s, windows, unrealised=unrealised, fiat=fiat)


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
    """Each ``WINDOW_KEYS`` figure, ``NOTES_KEY`` and ``FIAT_RATES_KEY`` over ``venues``; a window any exchange leaves unread is None."""
    held = [
        readings.get(one) or VenuePnl(one, unread=True) for one in sorted(set(venues))
    ]
    unread = sorted(one.exchange_id for one in held if one.unread)
    figures: dict = {FIAT_RATES_KEY: fleet_fiat(held, unread)}
    notes: dict = {}
    if unread or not held:
        figures.update(dict.fromkeys(WINDOW_KEYS.values()))
        if unread:
            notes = dict.fromkeys(WINDOW_KEYS.values(), {UNREAD_NOTE: unread})
        figures[NOTES_KEY] = notes
        return figures
    for name, key in WINDOW_KEYS.items():
        parts = [one.windows[name] for one in held]
        gaps: dict = {}
        for part in parts:
            for why, asset in part.missing:
                gaps.setdefault(why, []).append(asset)
        if gaps:
            figures[key] = None
            notes[key] = {MISSING_NOTE: gaps}
            continue
        figures[key] = round(sum(part.usd for part in parts), 4)
        notes[key] = {SINCE_NOTE: min(part.since_s for part in parts)}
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
        base, _, quote = symbol.partition("/")
        if base and quote:
            markets.setdefault(base.upper(), set()).add(symbol)
    return {asset: tuple(sorted(held)) for asset, held in markets.items()}


class PnlReader:
    """Each exchange's breakdown answer, asked once each ``SPOT_POSITIONS_CACHE_SEC`` at most, read into a ``VenuePnl``."""

    def __init__(self, root: Path) -> None:
        self._root = Path(root)
        self.prices = PriceHistory()
        self._asked_s: dict[str, float] = {}
        self._answers: dict[str, Optional[dict]] = {}
        self._logged: dict[str, tuple] = {}
        self._held: dict[str, tuple] = {}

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
        if answer is not None:
            self.prices.note_answer(
                exchange_id, answer, float(getattr(answer, "read_s", now_s))
            )
        self._answers[exchange_id] = answer
        return answer

    async def read(
        self, connector: Any, exchange_id: str, bots: Iterable[Any]
    ) -> VenuePnl:
        """``_reading`` of ``exchange_id`` on a worker thread, over ``fleet_markets`` of ``bots`` and its breakdown answer."""
        now_s = time.time()
        markets = fleet_markets(bots, exchange_id)
        answer = await self._answer(connector, exchange_id, now_s)
        return await asyncio.to_thread(
            self._reading, exchange_id, answer, markets, now_s
        )

    def _reading(
        self, exchange_id: str, answer: Optional[dict], markets: dict, now_s: float
    ) -> VenuePnl:
        """``venue_pnl`` from the tablets and each market's ``HistoryStore.market_history`` from the oldest ``window_starts`` start, held while none of its inputs moved."""
        starts = window_starts(float(getattr(answer, "read_s", 0.0) or now_s))
        self.prices.read_tablets(
            self._root,
            [(exchange_id, asset) for asset in markets],
            now_s,
            anchor_opens(starts.values(), now_s),
        )
        store = get_store()
        inputs = (
            getattr(answer, "read_s", None),
            store.rows_version,
            markets,
            self.prices.file_marks(exchange_id),
        )
        held = self._held.get(exchange_id)
        if held is not None and held[0] == inputs:
            return held[1]
        first_s = min(starts.values()) - MARK_LEAD_S - STEP_S
        rows = [
            row
            for symbols in markets.values()
            for symbol in symbols
            for row in store.market_history(exchange_id, symbol, first_s)
        ]
        reading = venue_pnl(
            exchange_id,
            answer,
            markets,
            rows,
            lambda symbol, since_s: store.read_whole_since_open(
                exchange_id, symbol, since_s
            ),
            self.prices,
        )
        self._held[exchange_id] = (inputs, reading)
        self._log_change(reading)
        return reading

    def _log_change(self, reading: VenuePnl) -> None:
        """Log ``reading``'s unread state and each window's ``missing`` pairs once per change."""
        said = (
            reading.unread,
            tuple(
                (name, part.missing) for name, part in sorted(reading.windows.items())
            ),
        )
        if said == self._logged.get(reading.exchange_id):
            return
        self._logged[reading.exchange_id] = said
        if reading.unread:
            logger.warning(
                "P/L figures of %s: the exchange gave no portfolio breakdown, so the "
                "six P/L figures draw a dash.",
                reading.exchange_id,
            )
            return
        gaps = [
            f"{name}: {', '.join(f'{asset} {why}' for why, asset in part.missing)}"
            for name, part in reading.windows.items()
            if part.missing
        ]
        if gaps:
            logger.warning(
                "P/L figures of %s: %s. Each window named draws a dash.",
                reading.exchange_id,
                "; ".join(gaps),
            )
            return
        logger.info(
            "P/L figures of %s: every figure reads from the breakdown answered at %s.",
            reading.exchange_id,
            datetime.fromtimestamp(reading.at_s).strftime("%Y-%m-%d %H:%M:%S"),
        )
