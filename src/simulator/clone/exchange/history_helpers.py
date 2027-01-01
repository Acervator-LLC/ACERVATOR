"""Pure helpers behind the History tab's trade rows.

``normalize_trade`` turns one exchange trade into a row dict and
``fetch_all_history_chunked`` reads the rows ``history_store`` lacks for every
(exchange, symbol) pair a bot manager exposes. ``build_page_gate_index`` and
``build_page_voting_index`` bucket log entries by ``(bot_id, ts // 60)`` so
``lookup_gate_entry`` and ``lookup_voting_entry`` can pick the closest one.
``gate_cell_text`` and ``voting_cell_text`` render the cell, ``gate_cell_tooltip``
and ``voting_cell_tooltip`` return plain text, and ``grade_tooltip`` returns HTML.
"""

from __future__ import annotations

import logging
from datetime import timezone
from src.simulator.clone.bubble import ClockDatetime as datetime
from typing import Any, Optional

logger = logging.getLogger("acervator.gui.history_helpers")


CHUNK_WINDOW_DAYS = 30
"""Default for the ``chunk_days`` argument of ``fetch_all_history_chunked``,
which discards it."""

CHUNK_PER_CALL_LIMIT = 500
"""``_fetch_paginated`` passes this as the ``limit`` of each
``get_my_trades`` call."""

BULK_READ_ATTEMPTS = 2
"""Submissions ``_fetch_paginated`` makes for one symbol. A refusal at the
connector's call-queue cap drops the symbol's rows, so one refusal earns a
second wait for room."""

JOIN_TOLERANCE_SECONDS = 60.0
"""Largest gap ``_best_entry_within_window`` accepts between a trade and a log entry, and each side of a ``join_spans`` span."""

ORDER_ID_KEYS = ("order", "client_order_id", "order_id")
"""The ``Trade.raw`` keys ``venue_order_id`` reads, in order: ccxt's, then a broker's two."""


def venue_order_id(raw: Any) -> str:
    """The first ``ORDER_ID_KEYS`` value ``raw`` holds, as text, or empty."""
    if not isinstance(raw, dict):
        return ""
    for key in ORDER_ID_KEYS:
        held = raw.get(key)
        if held is not None and str(held):
            return str(held)
    return ""


def normalize_trade(trade: Any, exchange_id: str) -> Optional[dict]:
    """Convert an exchange ``Trade`` dataclass or ccxt dict into a row dict.

    Keys are id, order_id, exchange, symbol, side, amount, price, cost, fee,
    fee_currency, timestamp in unix seconds, and datetime; a malformed
    ``trade`` gives None.
    """
    if trade is None:
        return None

    if isinstance(trade, dict):
        order_id = venue_order_id(trade)
        tid = str(trade.get("id", "") or "")
        symbol = str(trade.get("symbol", "") or "")
        side = str(trade.get("side", "") or "").upper()
        try:
            amount = float(trade.get("amount", 0) or 0)
            price = float(trade.get("price", 0) or 0)
            fee_obj = trade.get("fee", {}) or {}
            fee = float(
                (fee_obj.get("cost") if isinstance(fee_obj, dict) else fee_obj) or 0
            )
            fee_ccy = str(
                (fee_obj.get("currency") if isinstance(fee_obj, dict) else "") or ""
            )
            ts_raw = trade.get("timestamp", 0)
            ts = float(ts_raw or 0)
            if ts > 10_000_000_000:  # ccxt millisecond convention
                ts /= 1000.0
        except Exception:
            return None
        if "BUY" in side or side == "B":
            side = "BUY"
        elif "SELL" in side or side == "S":
            side = "SELL"
    else:
        order_id = venue_order_id(getattr(trade, "raw", None))
        try:
            tid = str(getattr(trade, "id", "") or "")
            symbol = str(getattr(trade, "symbol", "") or "")
            side_obj = getattr(trade, "side", None)
            if hasattr(side_obj, "value"):
                side = str(side_obj.value).upper()
            elif side_obj is not None:
                side = str(side_obj).upper()
            else:
                side = ""
            if "BUY" in side or side == "B":
                side = "BUY"
            elif "SELL" in side or side == "S":
                side = "SELL"
            amount = float(getattr(trade, "amount", 0) or 0)
            price = float(getattr(trade, "price", 0) or 0)
            fee = float(getattr(trade, "fee", 0) or 0)
            fee_ccy = str(getattr(trade, "fee_currency", "") or "")
            ts = float(getattr(trade, "timestamp", 0) or 0)
        except Exception:
            return None

    if not symbol or amount <= 0 or price <= 0:
        return None

    return {
        "id": tid,
        "order_id": order_id,
        "exchange": exchange_id,
        "symbol": symbol,
        "side": side,
        "amount": amount,
        "price": price,
        "cost": amount * price,
        "fee": fee,
        "fee_currency": fee_ccy,
        "timestamp": ts,
        "datetime": (datetime.fromtimestamp(ts, tz=timezone.utc) if ts > 0 else None),
    }


def _bots_of(bot_manager: Any) -> list:
    if bot_manager is None:
        return []
    try:
        return list(getattr(bot_manager, "_bots", {}).values())
    except Exception:
        return []


POOL_TARGET = "*"
"""The ``target_asset`` an Extractor's config holds, which ``BotConfig.validate_mode_shape`` requires; it names no one market."""


def market_of(bot: Any) -> Optional[tuple[str, str]]:
    """The ``(exchange id, symbol)`` ``bot`` trades, or None where its config names no symbol or targets ``POOL_TARGET``."""
    cfg = getattr(bot, "config", None)
    symbol = str(getattr(cfg, "symbol", "") or "")
    if not symbol or str(getattr(cfg, "target_asset", "") or "") == POOL_TARGET:
        return None
    exch_id = str(getattr(cfg, "exchange_id", "") or "")
    return (exch_id or type(getattr(bot, "exchange", None)).__name__, symbol)


def fleet_markets(bot_manager: Any) -> dict[tuple[str, str], int]:
    """Each ``market_of`` the bots ``bot_manager`` holds, to how many of them trade it."""
    markets: dict[tuple[str, str], int] = {}
    for bot in _bots_of(bot_manager):
        market = market_of(bot)
        if market is not None:
            markets[market] = markets.get(market, 0) + 1
    return markets


def store_reads(
    exchange_id: str, symbol: str, trades: Any, span: Optional[tuple] = None
) -> int:
    """Store each of ``trades`` as ``normalize_trade`` reads it, with ``span`` answered whole; answers the rows stored."""
    from .history_store import get_store

    rows = []
    for trade in trades or ():
        row = normalize_trade(trade, exchange_id)
        if row is not None and row["id"] and row["symbol"] == symbol:
            rows.append(row)
    return get_store().record_fills(exchange_id, symbol, rows, span)


def _pairs_from_bot_manager(bot_manager: Any) -> dict[str, tuple[Any, set[str]]]:
    """Each exchange id ``market_of`` names, to the first of its bots' connectors that serves ``get_my_trades`` and every symbol its bots trade."""
    by_exchange: dict[str, tuple[Any, set[str]]] = {}
    for bot in _bots_of(bot_manager):
        exch = getattr(bot, "exchange", None)
        market = market_of(bot)
        if exch is None or market is None:
            continue
        exch_id, symbol = market
        held, symbols = by_exchange.get(exch_id, (exch, set()))
        if not hasattr(held, "get_my_trades"):
            held = exch
        symbols.add(symbol)
        by_exchange[exch_id] = (held, symbols)
    return by_exchange


async def _await_slot(exch: Any, symbol: str) -> float:
    """Wait for ``exch.await_bulk_read_slot`` and answer the seconds waited.

    An ``exch`` with no such method, or one whose wait raises, answers 0.0 and
    the caller's venue call goes ahead, so a connector that does not serialise
    its calls is unaffected by this gate.
    """
    slot = getattr(exch, "await_bulk_read_slot", None)
    if slot is None:
        return 0.0
    try:
        waited = float(await slot())
    except Exception as exc:  # noqa: BLE001 - the venue call must still run
        logger.debug(
            "history_helpers: bulk-read slot wait for %s skipped: %s", symbol, exc
        )
        return 0.0
    if waited > 0:
        logger.debug(
            "history_helpers: %s waited %.3fs for a free venue call queue",
            symbol,
            waited,
        )
    return waited


def _is_queue_full(exc: BaseException) -> bool:
    """True when ``exc`` is a connector's refusal at its call-queue cap."""
    try:
        from .ccxt_connector import CCXTQueueFullError
    except Exception:  # noqa: BLE001 - no ccxt connector in this process
        return False
    return isinstance(exc, CCXTQueueFullError)


async def _one_page(
    exch: Any,
    symbol: str,
    since_ts: float,
    per_page_limit: int,
    until_ts: Optional[float] = None,
) -> tuple[list[Any], bool]:
    """One ``get_my_trades`` call for ``symbol`` from ``since_ts`` to ``until_ts`` with ``paginate`` set, and whether it holds fewer than ``per_page_limit`` fills."""
    params: dict = {"paginate": True}
    if until_ts is not None:
        params["until"] = int(until_ts * 1000)
    try:
        trades = await exch.get_my_trades(
            symbol=symbol,
            since=since_ts if since_ts > 0 else None,
            limit=per_page_limit,
            params=params,
        )
    except TypeError:
        # A connector without a ``params`` kwarg returns at most
        # ``per_page_limit`` trades from ``since_ts``.
        trades = await exch.get_my_trades(
            symbol=symbol,
            since=since_ts if since_ts > 0 else None,
            limit=per_page_limit,
        )
    held = list(trades or [])
    return held, len(held) < per_page_limit


async def _span_read(
    exch: Any,
    symbol: str,
    since_ts: float,
    until_ts: Optional[float],
    per_page_limit: int,
) -> tuple[list[Any], bool]:
    """``symbol``'s fills from ``since_ts`` to ``until_ts``, now where None, and whether every one was read.

    An answer holding ``per_page_limit`` fills leaves the spans before its oldest fill and
    after its newest to read, and an answer past its span's end, or one that leaves no
    smaller span, reads short.
    """
    from .fill_history import fill_key

    kept: dict = {}
    whole = True
    spans: list = [(since_ts, until_ts)]
    while spans:
        start, end = spans.pop()
        await _await_slot(exch, symbol)
        held, short = await _one_page(exch, symbol, start, per_page_limit, end)
        for one in held:
            kept.setdefault(fill_key(one), one)
        if short:
            continue
        times = [float(getattr(one, "timestamp", 0.0) or 0.0) for one in held]
        oldest, newest = min(times), max(times)
        if end is not None and newest > end:
            whole = False
            continue
        left = []
        if start < oldest and (end is None or oldest < end):
            left.append((start, oldest))
        if start < newest and (end is None or newest < end):
            left.append((newest, end))
        whole = whole and bool(left)
        spans.extend(left)
    return list(kept.values()), whole


async def _fetch_paginated(
    exch: Any,
    symbol: str,
    since_ts: float,
    per_page_limit: int = CHUNK_PER_CALL_LIMIT,
) -> Optional[tuple[list[Any], bool]]:
    """``_span_read`` for ``symbol`` from ``since_ts`` to now; None where the venue refused.

    ``BULK_READ_ATTEMPTS`` bounds the attempts and ``_is_queue_full`` decides which refusal earns another.
    """
    if not hasattr(exch, "get_my_trades"):
        return None
    for attempt in range(BULK_READ_ATTEMPTS):
        try:
            return await _span_read(exch, symbol, since_ts, None, per_page_limit)
        except Exception as exc:  # noqa: BLE001 - per-symbol best-effort
            if _is_queue_full(exc) and attempt + 1 < BULK_READ_ATTEMPTS:
                logger.debug(
                    "history_helpers: %s refused at the call-queue cap on "
                    "attempt %d; waiting for room again",
                    symbol,
                    attempt + 1,
                )
                continue
            logger.warning(
                "history_helpers: get_my_trades(%s, since=%.0f) raised: %s",
                symbol,
                since_ts,
                exc,
            )
            return None
    return None


async def _shared_reads(
    exch: Any, starts: dict[str, float]
) -> dict[str, tuple[list[Any], float]]:
    """Each symbol of ``starts`` one ``exch.get_fills`` call from the earliest start
    serves, to its trades from its own start and the moment that call was asked."""
    shares = getattr(exch, "shares_fill_calls", None)
    earliest = min(starts.values(), default=0.0)
    if shares is None or not shares() or len(starts) < 2 or earliest <= 0:
        return {}
    await _await_slot(exch, "every market")
    asked_s = datetime.now(timezone.utc).timestamp()
    answered = await exch.get_fills(
        sorted(starts), earliest, CHUNK_PER_CALL_LIMIT, {"paginate": True}
    )
    served: dict[str, tuple[list[Any], float]] = {}
    for symbol, trades in answered.items():
        floor_ms = int(starts[symbol] * 1000)
        held = [one for one in trades if round(one.timestamp * 1000) >= floor_ms]
        served[symbol] = (held, asked_s)
    return served


async def fetch_all_history_chunked(
    bot_manager: Any,
    since_ts: float,
    chunk_days: int = CHUNK_WINDOW_DAYS,
    max_chunks: int = 48,
) -> list[dict]:
    """Read each (exchange, symbol) pair from ``HistoryStore.read_from`` into the store; answer every stored row from a positive ``since_ts``, else ``history_start_s``, newest first.

    ``_shared_reads`` serves an exchange's symbols from one call where it can, and
    ``_fetch_paginated`` reads the rest. ``chunk_days`` and ``max_chunks`` are
    discarded.
    """
    from .history_start import history_start_s
    from .history_store import get_store

    del chunk_days, max_chunks
    if bot_manager is None:
        return []
    if since_ts <= 0:
        since_ts = history_start_s()
    store = get_store()
    for exch_id, (exch, symbols) in _pairs_from_bot_manager(bot_manager).items():
        if not hasattr(exch, "get_my_trades"):
            logger.debug(
                "history_helpers: exchange %s has no get_my_trades; skipping", exch_id
            )
            continue
        starts = {
            symbol: store.read_from(exch_id, symbol, since_ts)
            for symbol in sorted(symbols)
        }
        shared = await _shared_reads(exch, starts)
        for symbol in sorted(symbols):
            start = starts[symbol]
            if symbol in shared:
                trades, asked_s = shared[symbol]
                whole = True
            else:
                asked_s = datetime.now(timezone.utc).timestamp()
                read = await _fetch_paginated(exch, symbol, start)
                if read is None:
                    continue
                trades, whole = read
            stored = store_reads(
                exch_id, symbol, trades, (start, asked_s) if whole else None
            )
            logger.debug(
                "history_helpers: read %s %s from %.0f: %d fills, %d new to the store",
                exch_id,
                symbol,
                start,
                len(trades),
                stored,
            )
    return store.rows(since_ts, fleet_markets(bot_manager))


def resolve_bot_id_for_row(bot_manager: Any, row: dict) -> str:
    """The id ``row`` holds under ``BOT_KEY``, else the first ``market_of`` bot on its exchange and symbol, else ''."""
    from .history_store import BOT_KEY

    booked = str(row.get(BOT_KEY, "") or "")
    if booked:
        return booked
    market = (str(row.get("exchange", "") or ""), str(row.get("symbol", "") or ""))
    for bot in _bots_of(bot_manager):
        if market_of(bot) == market:
            return str(getattr(bot, "bot_id", "") or "")
    return ""


def _parse_entry_ts(s: str) -> Optional[float]:
    if not s:
        return None
    try:
        if s.endswith("Z"):
            s = s[:-1] + "+00:00"
        return datetime.fromisoformat(s).timestamp()
    except (ValueError, TypeError):
        return None


def unread_stamps(rows: list, reading_key: str) -> list:
    """The positive stamps of ``rows`` whose own record holds no reading under ``reading_key``."""
    stamps = (
        float(row.get("timestamp", 0) or 0) for row in rows if not row.get(reading_key)
    )
    return [stamp for stamp in stamps if stamp > 0]


def join_spans(stamps: list) -> list:
    """The spans ``JOIN_TOLERANCE_SECONDS`` each side of each of ``stamps``, sorted and joined by ``merged_spans``."""
    from .history_store import merged_spans

    return merged_spans(
        (stamp - JOIN_TOLERANCE_SECONDS, stamp + JOIN_TOLERANCE_SECONDS)
        for stamp in stamps
    )


def _bucketed(entries: Any) -> dict:
    """``entries`` filed as ``{(bot_id, ts // 60): [entry]}``, leaving out one with no bot or readable time."""
    idx: dict = {}
    for entry in entries:
        bot_id = str(entry.get("bot_id", "") or "")
        if not bot_id:
            continue
        ts = _parse_entry_ts(entry.get("timestamp", ""))
        if ts is None:
            continue
        idx.setdefault((bot_id, int(ts) // 60), []).append(entry)
    return idx


def build_page_gate_index(page_rows: list[dict]) -> dict:
    """``gate_decisions_in`` over ``join_spans`` of the ``page_rows`` lacking a gate reading, ``_bucketed``; a failed read gives {}."""
    from .history_store import GATE_READING_KEY

    spans = join_spans(unread_stamps(page_rows, GATE_READING_KEY))
    if not spans:
        return {}
    try:
        from ..trading.live_log_reader import gate_decisions_in
    except ImportError:
        return {}
    try:
        return _bucketed(gate_decisions_in(spans))
    except (OSError, ValueError) as _exc:
        logger.debug("history_helpers: gate index build fail-soft: %s", _exc)
        return {}


def build_page_voting_index(page_rows: list[dict]) -> dict:
    """``voting_snapshots_in`` over ``join_spans`` of the ``page_rows`` lacking a voting reading, ``_bucketed``; a failed read gives {}."""
    from .history_store import VOTING_READING_KEY

    spans = join_spans(unread_stamps(page_rows, VOTING_READING_KEY))
    if not spans:
        return {}
    try:
        from ..trading.live_log_reader import voting_snapshots_in
    except ImportError:
        return {}
    try:
        return _bucketed(voting_snapshots_in(spans))
    except (OSError, ValueError) as _exc:
        logger.debug("history_helpers: voting index build fail-soft: %s", _exc)
        return {}


def _best_entry_within_window(
    candidates: list[dict],
    target_ts: float,
) -> Optional[dict]:
    if not candidates:
        return None
    best = None
    best_delta = JOIN_TOLERANCE_SECONDS
    for e in candidates:
        ets = _parse_entry_ts(e.get("timestamp", ""))
        if ets is None:
            continue
        dt = abs(ets - target_ts)
        if dt > JOIN_TOLERANCE_SECONDS:
            continue
        if best is None or dt < best_delta:
            best = e
            best_delta = dt
    return best


def lookup_gate_entry(
    index: dict,
    bot_id: str,
    ts: float,
) -> Optional[dict]:
    if not bot_id or ts <= 0 or not index:
        return None
    bucket = int(ts) // 60
    candidates: list[dict] = []
    for delta in (-1, 0, 1):
        entries = index.get((bot_id, bucket + delta))
        if entries:
            candidates.extend(entries)
    return _best_entry_within_window(candidates, ts)


def lookup_voting_entry(
    index: dict,
    bot_id: str,
    ts: float,
    side: str = "",
) -> Optional[dict]:
    if not bot_id or ts <= 0 or not index:
        return None
    bucket = int(ts) // 60
    candidates: list[dict] = []
    for delta in (-1, 0, 1):
        entries = index.get((bot_id, bucket + delta))
        if entries:
            candidates.extend(entries)
    if side:
        same_side = [
            e
            for e in candidates
            if str((e.get("data") or {}).get("side", "")).upper() in ("", side.upper())
        ]
        if same_side:
            candidates = same_side
    return _best_entry_within_window(candidates, ts)


def gate_cell_text(entry: Optional[dict]) -> str:
    """Compact text for the Gates column cell.

    A missing ``entry`` gives "no record"; an armed side gives "S✓" or "F✓",
    an unarmed side names its first blocker as "S⊘" or "F⊘", and a recorded
    entry with no blocker gives "held".
    """
    if not entry:
        return "no record"
    data = entry.get("data") or {}
    parts = []
    if data.get("scrum_armed"):
        parts.append("S✓")
    if data.get("fold_armed"):
        parts.append("F✓")
    if parts:
        return " ".join(parts)
    s_b = list(data.get("scrum_blockers") or [])
    f_b = list(data.get("fold_blockers") or [])
    bits = []
    if s_b:
        bits.append(f"S⊘ {s_b[0]}")
    if f_b:
        bits.append(f"F⊘ {f_b[0]}")
    return "  ".join(bits) if bits else "held"


def _html_escape(s: str) -> str:
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


GATE_NO_RECORD_TOOLTIP = (
    "No gate record joined this trade: gate logging was off, or it fired on a path "
    "skipping the gate chain."
)
GATE_TIP_HEAD_FORMAT = "{symbol} at trade time"
GATE_TIP_STATE_FORMAT = ", bot {state}"
GATE_LABELS_SHOWN = 3
GATE_MORE_FORMAT = " +{count}"
GATE_OTHER_LABEL = "other"


def one_word(value: Any, empty: str = "") -> str:
    """``value`` as text with its spaces removed, or ``empty`` where it holds none."""
    return "".join(str(value or "").split()) or empty


def bank_words(bank: str, armed: bool, blockers: list) -> str:
    """``bank`` ARMED, or held by its first ``GATE_LABELS_SHOWN`` gate labels and a count of the rest."""
    from ..trading.gate_vocabulary import gate_for_blocker

    if armed:
        return f"{bank} ARMED."
    labels: list[str] = []
    for one in blockers:
        label = gate_for_blocker(str(one)) or GATE_OTHER_LABEL
        if label not in labels:
            labels.append(label)
    if not labels:
        return f"{bank} held."
    shown = ", ".join(labels[:GATE_LABELS_SHOWN])
    if len(labels) > GATE_LABELS_SHOWN:
        shown += GATE_MORE_FORMAT.format(count=len(labels) - GATE_LABELS_SHOWN)
    return f"{bank} held by {shown}."


def gate_cell_tooltip(entry: Optional[dict]) -> str:
    """The Gates cell's description: the market, the bot state, and each side armed or held by gate labels."""
    if not entry:
        return GATE_NO_RECORD_TOOLTIP
    data = entry.get("data") or {}
    head = GATE_TIP_HEAD_FORMAT.format(symbol=one_word(data.get("symbol"), "?"))
    state = one_word(data.get("state"))
    if state:
        head += GATE_TIP_STATE_FORMAT.format(state=state)
    scrum = bank_words(
        "SCRUM", bool(data.get("scrum_armed")), list(data.get("scrum_blockers") or [])
    )
    fold = bank_words(
        "FOLD", bool(data.get("fold_armed")), list(data.get("fold_blockers") or [])
    )
    return f"{head}: {scrum} {fold}"


def voting_cell_text(entry: Optional[dict]) -> str:
    """Compact text for the Voting column cell."""
    if not entry:
        return "—"
    data = entry.get("data") or {}
    panel = data.get("panel") or {}
    direction = str(panel.get("direction", "") or "").upper()
    try:
        net = float(panel.get("net_score", 0) or 0)
    except (TypeError, ValueError):
        net = 0.0
    if not direction:
        return f"{net:+.2f}" if net != 0 else "—"
    return f"{direction} {net:+.2f}"


VOTING_NO_SNAPSHOT_TOOLTIP = "No voting.log snapshot within ±60s of trade time."
VOTING_TIP_FORMAT = (
    "Vote at trade time{timeframe}: {bullish} bull, {bearish} bear, {neutral} "
    "neutral; net {net:+.3f}, confidence {conf:.2f}."
)
VOTING_TIMEFRAME_FORMAT = ", {timeframe}"
VOTING_STRONGEST_FORMAT = " Strongest: {name} {direction}."


def strongest_signal(signals: list) -> str:
    """``VOTING_STRONGEST_FORMAT`` over the voting signal with the largest weight times confidence, empty with none."""
    best, best_score = None, 0.0
    for one in signals:
        try:
            direction = int(one.get("direction", 0) or 0)
            score = float(one.get("weight", 0) or 0) * float(
                one.get("confidence", 0) or 0
            )
        except (AttributeError, TypeError, ValueError):
            continue
        if direction and score > best_score:
            best, best_score = (one, direction), score
    if best is None:
        return ""
    name = one_word(best[0].get("indicator") or best[0].get("name"), "?")
    return VOTING_STRONGEST_FORMAT.format(
        name=name, direction="bull" if best[1] > 0 else "bear"
    )


def voting_cell_tooltip(entry: Optional[dict]) -> str:
    """The Voting cell's description: the vote counts, net score, confidence and timeframe, then the strongest indicator."""
    if not entry:
        return VOTING_NO_SNAPSHOT_TOOLTIP
    data = entry.get("data") or {}
    panel = data.get("panel") or {}
    timeframe = one_word(panel.get("timeframe"))
    anchor = VOTING_TIMEFRAME_FORMAT.format(timeframe=timeframe) if timeframe else ""
    try:
        bullish = int(panel.get("bullish_count", 0) or 0)
        bearish = int(panel.get("bearish_count", 0) or 0)
        neutral = int(panel.get("neutral_count", 0) or 0)
        net = float(panel.get("net_score", 0) or 0)
        conf = float(panel.get("consensus_confidence", 0) or 0)
    except (TypeError, ValueError):
        bullish = bearish = neutral = 0
        net = 0.0
        conf = 0.0
    said = VOTING_TIP_FORMAT.format(
        timeframe=anchor,
        bullish=bullish,
        bearish=bearish,
        neutral=neutral,
        net=net,
        conf=conf,
    )
    return said + strongest_signal(list(panel.get("signals") or []))


def grade_tooltip(grade: str, grade_context: Optional[dict] = None) -> str:
    """HTML tooltip for the Grade column.

    The first letter of ``grade`` selects a line from ``meanings``, and the
    first eight ``grade_context`` items follow it.
    """
    letter = (grade or "").strip()[:1].upper()
    meanings = {
        "A": "Excellent — traded near local extreme with the trend",
        "B": "Good — favourable entry with positive R:R",
        "C": "Average — mid-range entry, unclear edge",
        "D": "Poor — chased price or countertrend without confirmation",
        "F": "Failed — traded at the worst possible point in the window",
    }
    parts = [f"<b>Grade: {letter or '—'}</b>"]
    if letter in meanings:
        parts.append(meanings[letter])
    if grade_context:
        parts.append("")
        for k, v in list(grade_context.items())[:8]:
            parts.append(f"{_html_escape(str(k))}: {_html_escape(str(v))}")
    return "<pre style='margin:0'>" + "\n".join(parts) + "</pre>"


__all__ = [
    "CHUNK_WINDOW_DAYS",
    "CHUNK_PER_CALL_LIMIT",
    "BULK_READ_ATTEMPTS",
    "JOIN_TOLERANCE_SECONDS",
    "normalize_trade",
    "fetch_all_history_chunked",
    "fleet_markets",
    "market_of",
    "store_reads",
    "resolve_bot_id_for_row",
    "unread_stamps",
    "join_spans",
    "build_page_gate_index",
    "build_page_voting_index",
    "lookup_gate_entry",
    "lookup_voting_entry",
    "gate_cell_text",
    "gate_cell_tooltip",
    "voting_cell_text",
    "voting_cell_tooltip",
    "grade_tooltip",
]
