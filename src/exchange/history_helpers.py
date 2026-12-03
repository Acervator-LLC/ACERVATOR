"""Pure helpers behind the History tab's trade rows.

``normalize_trade`` turns one exchange trade into a row dict and
``fetch_all_history_chunked`` reads the rows ``history_store`` lacks for every
(exchange, symbol) pair a bot manager exposes. ``build_page_gate_index`` and
``build_page_voting_index`` bucket log entries by ``(bot_id, ts // 60)`` so
``lookup_gate_entry`` and ``lookup_voting_entry`` can pick the closest one.
``gate_cell_text`` and ``voting_cell_text`` render the cell, ``gate_cell_tooltip``
returns plain text, and ``voting_cell_tooltip`` and ``grade_tooltip`` return HTML.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any, Optional

logger = logging.getLogger("acervator.gui.history_helpers")


DEFAULT_START_DATE = datetime(2026, 4, 1, 0, 0, 0, tzinfo=timezone.utc)
"""``fetch_all_history_chunked`` starts from this timestamp when its
``since_ts`` argument is not positive."""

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
"""Largest gap ``_best_entry_within_window`` accepts between a trade and a log
entry, and the backdate the index builders apply to ``since``."""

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

    An answer holding ``per_page_limit`` fills leaves the span before its oldest fill and
    after its newest, each read the same way, and an answer past ``until_ts`` or one whose
    remainder is its own span reads short.
    """
    from .fill_history import fill_key

    await _await_slot(exch, symbol)
    held, short = await _one_page(exch, symbol, since_ts, per_page_limit, until_ts)
    if short:
        return held, True
    times = [float(getattr(one, "timestamp", 0.0) or 0.0) for one in held]
    oldest, newest = min(times), max(times)
    older_left = oldest > since_ts
    newer_left = until_ts is None or newest < until_ts
    if (
        (until_ts is not None and newest > until_ts)
        or (older_left and until_ts is not None and oldest >= until_ts)
        or (newer_left and newest <= since_ts)
    ):
        return held, False
    parts = [held]
    whole = True
    if older_left:
        older, older_whole = await _span_read(
            exch, symbol, since_ts, oldest, per_page_limit
        )
        parts.append(older)
        whole = whole and older_whole
    if newer_left:
        newer, newer_whole = await _span_read(
            exch, symbol, newest, until_ts, per_page_limit
        )
        parts.append(newer)
        whole = whole and newer_whole
    kept: dict = {}
    for part in parts:
        for one in part:
            kept.setdefault(fill_key(one), one)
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
    """Read each (exchange, symbol) pair from ``HistoryStore.read_from`` into the store; answer every stored row from ``since_ts``, newest first.

    ``_shared_reads`` serves an exchange's symbols from one call where it can, and
    ``_fetch_paginated`` reads each symbol it leaves out. ``chunk_days`` and
    ``max_chunks`` are accepted and discarded.
    """
    from .history_store import get_store

    del chunk_days, max_chunks
    if bot_manager is None:
        return []
    if since_ts <= 0:
        since_ts = DEFAULT_START_DATE.timestamp()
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


def resolve_bot_label(bot_manager: Any, exchange_id: str, symbol: str) -> str:
    """Label 'TICKER/last4' for the first bot whose config matches ``symbol``.

    ``exchange_id`` takes no part in the match, and no match gives ''.
    """
    if bot_manager is None:
        return ""
    for bot in _bots_of(bot_manager):
        try:
            cfg = getattr(bot, "config", None)
            if cfg is None or str(getattr(cfg, "symbol", "")) != symbol:
                continue
            bot_id = str(getattr(bot, "bot_id", "") or "")
            ticker = str(getattr(cfg, "target_asset", "") or "")
            if not ticker:
                ticker = symbol.split("/")[0] if "/" in symbol else symbol
            return f"{ticker}/{bot_id[-4:]}" if bot_id else ticker
        except Exception as _label_exc:  # noqa: BLE001 - per-bot best-effort
            logger.debug("history_helpers: resolve_bot_label skip: %s", _label_exc)
            continue
    return ""


def resolve_bot_id_for_row(bot_manager: Any, row: dict) -> str:
    """Bot id for gate/voting join. Prefer row['bot_id'] then symbol lookup."""
    bid = str(row.get("bot_id", "") or "")
    if bid:
        return bid
    if bot_manager is None:
        return ""
    symbol = str(row.get("symbol", ""))
    for bot in _bots_of(bot_manager):
        try:
            cfg = getattr(bot, "config", None)
            if cfg is None or str(getattr(cfg, "symbol", "")) != symbol:
                continue
            return str(getattr(bot, "bot_id", "") or "")
        except Exception as _id_exc:  # noqa: BLE001 - per-bot best-effort
            logger.debug("history_helpers: resolve_bot_id skip: %s", _id_exc)
            continue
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


def _earliest_page_ts(page_rows: list[dict]) -> Optional[float]:
    stamps = [
        float(r.get("timestamp", 0) or 0)
        for r in page_rows
        if (r.get("timestamp") or 0) > 0
    ]
    return min(stamps) if stamps else None


def build_page_gate_index(page_rows: list[dict]) -> dict:
    """Bucket ``live_gate_decisions`` entries as ``{(bot_id, ts // 60): [entry]}``.

    ``since`` backs off ``JOIN_TOLERANCE_SECONDS`` from the earliest
    ``page_rows`` timestamp, and any failure gives an empty dict.
    """
    if not page_rows:
        return {}
    min_ts = _earliest_page_ts(page_rows)
    since = None
    if min_ts is not None:
        since = datetime.fromtimestamp(
            max(0.0, min_ts - JOIN_TOLERANCE_SECONDS), tz=timezone.utc
        )
    try:
        from src.trading.live_log_reader import live_gate_decisions
    except Exception:
        return {}
    idx: dict = {}
    try:
        for entry in live_gate_decisions(since=since, validate=False):
            bot_id = str(entry.get("bot_id", "") or "")
            if not bot_id:
                continue
            ts = _parse_entry_ts(entry.get("timestamp", ""))
            if ts is None:
                continue
            idx.setdefault((bot_id, int(ts) // 60), []).append(entry)
    except Exception as _exc:
        logger.debug("history_helpers: gate index build fail-soft: %s", _exc)
        return {}
    return idx


def build_page_voting_index(page_rows: list[dict]) -> dict:
    """Bucket ``live_voting_panel_snapshots`` entries the same way as
    ``build_page_gate_index``.

    ``since`` backs off ``JOIN_TOLERANCE_SECONDS`` from the earliest
    ``page_rows`` timestamp, and any failure gives an empty dict.
    """
    if not page_rows:
        return {}
    min_ts = _earliest_page_ts(page_rows)
    since = None
    if min_ts is not None:
        since = datetime.fromtimestamp(
            max(0.0, min_ts - JOIN_TOLERANCE_SECONDS), tz=timezone.utc
        )
    try:
        from src.trading.live_log_reader import live_voting_panel_snapshots
    except Exception:
        return {}
    idx: dict = {}
    try:
        for entry in live_voting_panel_snapshots(since=since):
            bot_id = str(entry.get("bot_id", "") or "")
            if not bot_id:
                continue
            ts = _parse_entry_ts(entry.get("timestamp", ""))
            if ts is None:
                continue
            idx.setdefault((bot_id, int(ts) // 60), []).append(entry)
    except Exception as _exc:
        logger.debug("history_helpers: voting index build fail-soft: %s", _exc)
        return {}
    return idx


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


def gate_cell_tooltip(entry: Optional[dict]) -> str:
    """Plain-text per-trade gate explanation for the Gates column.

    Each line names the symbol and bot state from ``entry``, then SCRUM and
    FOLD with up to six blockers each.
    """
    if not entry:
        return (
            "No gate record joined to this trade.\n\n"
            "The trade happened; the gate evaluation for it was not "
            "found in the gate log within the join window. Gate logging "
            "may not have been running at that time, or the trade fired "
            "on a path that does not consult the gate chain "
            "(CARTRIDGE / WIRE_STACK fires bypass it by design)."
        )
    data = entry.get("data") or {}
    sym = str(data.get("symbol", "") or "?")
    s_armed = bool(data.get("scrum_armed"))
    f_armed = bool(data.get("fold_armed"))
    s_b = list(data.get("scrum_blockers") or [])
    f_b = list(data.get("fold_blockers") or [])

    # "held" carries a different meaning in TRACK, COOLDOWN and PAUSED.
    _state = str(data.get("state", "") or "")
    _ts = str(entry.get("timestamp", "") or "")
    _head = f"{sym} — gate state captured at trade time"
    if _state:
        _head += f"  ·  bot state: {_state}"
    lines = [_head]
    if _ts:
        lines.append(f"recorded {_ts}")
    lines.append("")
    lines.append(f"SCRUM (sell high) : {'ARMED' if s_armed else 'held'}")
    if not s_armed and s_b:
        for b in s_b[:6]:
            lines.append(f"    blocked by  {b}")
    lines.append(f"FOLD  (buy low)   : {'ARMED' if f_armed else 'held'}")
    if not f_armed and f_b:
        for b in f_b[:6]:
            lines.append(f"    blocked by  {b}")
    if not s_armed and not f_armed and not s_b and not f_b:
        lines.append("")
        lines.append("Neither side armed and no blocker was recorded.")
    lines.append("")
    lines.append(
        "Same gate vocabulary as the Simulator's gate row: "
        "left bank SCRUM, right bank FOLD."
    )
    return "\n".join(lines)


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


def voting_cell_tooltip(entry: Optional[dict]) -> str:
    """HTML tooltip for the Voting column, built from the ``panel`` in ``entry``.

    It shows the vote counts, ``net_score`` and confidence, then the first 20
    signals with direction, confidence, weight and timeframe.
    """
    if not entry:
        return "<i>No voting.log snapshot within ±60s of trade time.</i>"
    data = entry.get("data") or {}
    panel = data.get("panel") or {}
    parts: list[str] = []
    ts = _html_escape(str(entry.get("timestamp", "")))
    parts.append(f"<b>Voting panel at {ts}</b>")

    tf = panel.get("timeframe")
    if tf:
        parts.append(f"anchor timeframe: {_html_escape(str(tf))}")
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
    parts.append(
        f"votes: <span style='color:#00ff88'>{bullish} bull</span> · "
        f"<span style='color:#ff5566'>{bearish} bear</span> · "
        f"{neutral} neutral"
    )
    parts.append(f"net_score: {net:+.3f}   confidence: {conf:.2f}")

    signals = panel.get("signals") or []
    if signals:
        parts.append("")
        parts.append("<b>indicators:</b>")
        for s in signals[:20]:
            try:
                d = int(s.get("direction", 0) or 0)
                c = float(s.get("confidence", 0) or 0)
                w = float(s.get("weight", 0) or 0)
                t = str(s.get("timeframe", "") or "")
                name = str(s.get("indicator", "") or s.get("name", "") or "?")
            except (TypeError, ValueError):
                continue
            arrow = "↑" if d > 0 else ("↓" if d < 0 else "·")
            color = "#00ff88" if d > 0 else "#ff5566" if d < 0 else "#888"
            parts.append(
                f"  <span style='color:{color}'>{arrow}</span> "
                f"{_html_escape(name):<24} "
                f"conf={c:.2f} wt={w:.2f} tf={_html_escape(t)}"
            )
        if len(signals) > 20:
            parts.append(f"  …+{len(signals) - 20} more")

    return "<pre style='margin:0;font-family:monospace'>" + "\n".join(parts) + "</pre>"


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
    "DEFAULT_START_DATE",
    "CHUNK_WINDOW_DAYS",
    "CHUNK_PER_CALL_LIMIT",
    "BULK_READ_ATTEMPTS",
    "JOIN_TOLERANCE_SECONDS",
    "normalize_trade",
    "fetch_all_history_chunked",
    "fleet_markets",
    "market_of",
    "store_reads",
    "resolve_bot_label",
    "resolve_bot_id_for_row",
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
