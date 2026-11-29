"""Pure text-and-colour formatters for the bot-table Current Position Value,
Ammo and Target-denom cells.

No Qt: the caller applies the returned hex with ``QColor``. Module scope
so the bot tables and their pin tests read one definition.
"""

from __future__ import annotations

import logging

from . import design_system as ds
from ..core.price_age import past_age_limit, price_age_limit_s

# One definition of the texts the Electron table also draws.
from .main_tabs.table_cells_surface import (
    PRICED_POSITION_TIP_FORMAT,
    TableCellsModel,
    balance_units_note,
    held_figure_text,
    units_text,
)

# The Ammo cell reads the engine's thresholds rather than restating them.
from ..trading.target_bands import MANUAL_FIRE_REFUSE_PCT

logger = logging.getLogger("acervator.gui")

# Appended to any dashboard figure that could not be recomputed this tick.
_STALE_MARKER = "(stale)"

_AMMO_SCRUM = ds.SUCCESS
_AMMO_FOLD = ds.ERROR
_AMMO_NEUTRAL = ds.TEXT_MED

# Manual Fire's no-op band is ten times the dashboard's actionable band.
_MANUAL_FIRE_DUST_PCT = MANUAL_FIRE_REFUSE_PCT


def _ammo_price_pool():
    """The shared MarketDataPool, or None if it is not available.

    Import is deferred and failure is swallowed so the dashboard still
    renders in harnesses and paper mode where the pool never gets wired.
    Returning None simply falls the caller back to the stats field.
    """
    try:
        from ..exchange.data_pool import get_data_pool

        return get_data_pool()
    except Exception:
        logger.debug("Ammo: data pool unavailable", exc_info=True)
        return None


def _fresh_display_price(pool, exchange_id: str, symbol: str, fallback_price: float):
    """Best available price for DISPLAY, plus its age in seconds.

    Prefers the ``pool`` entry over ``fallback_price``: a bot writes
    ``stats.current_price`` FROM a pool fetch, so the pool entry is never the
    older of the two. Returns ``(price, age_seconds_or_None)``, falling back
    to ``fallback_price`` when the pool is unavailable or holds no entry.
    """
    try:
        entry = pool.get_ticker(exchange_id, symbol) if pool else None
        if entry is not None:
            last = float(getattr(entry, "last", 0) or 0)
            if last > 0 and entry.has_data:
                return last, entry.age_seconds
    except Exception:
        logger.debug(
            "Ammo: pool price lookup failed for %s/%s",
            exchange_id,
            symbol,
            exc_info=True,
        )
    return fallback_price, None


def _priced_position(holdings: float, price: float, quote_rate: float) -> float:
    """The position value at one price: ``holdings`` times ``price`` times
    ``quote_rate``."""
    return holdings * price * quote_rate


def _compose_position_value_cell(
    holdings: float,
    cur_price: float,
    qrate: float,
    price_age_s: float | None = None,
    venue_units=None,
) -> dict:
    """Compute the Current Position Value cell from an exchange price only.

    ``price_age_s`` is None whenever ``_fresh_display_price`` fell back to
    the bot's own reading, and every path but ``priced`` returns an empty
    text with the reason in ``tip``. The figure is priced from the bot's
    attributed ``holdings``, and the priced tooltip says so and adds
    ``balance_units_note`` over ``venue_units``. Qt-free: returns
    ``{text, color, tip, position_val, priced, path}``.
    """
    if holdings <= 0:
        return {
            "text": "",
            "color": "",
            "tip": (
                "No position. This bot holds nothing, so the exchange "
                "prices nothing for it."
            ),
            "position_val": None,
            "priced": False,
            "path": "holdings_absent",
        }
    if cur_price <= 0:
        return {
            "text": "",
            "color": "",
            "tip": (
                "No exchange price for this pair yet. The cell stays blank "
                "until one arrives."
            ),
            "position_val": None,
            "priced": False,
            "path": "price_absent",
        }
    if price_age_s is None:
        return {
            "text": "",
            "color": "",
            "tip": (
                "No exchange price this tick. Blank rather than the bot's "
                "own last reading, which is not a current value."
            ),
            "position_val": None,
            "priced": False,
            "path": "off_exchange",
        }
    if past_age_limit(price_age_s):
        return {
            "text": "",
            "color": "",
            "tip": (
                f"Exchange price is {price_age_s:,.0f}s old, past the "
                f"{price_age_limit_s():g}s limit. Blank rather than a "
                f"figure priced off it."
            ),
            "position_val": None,
            "priced": False,
            "path": "aged",
        }
    position_val = _priced_position(holdings, cur_price, qrate)
    return {
        "text": f"${abs(position_val):,.4f}",
        "color": "",
        "tip": PRICED_POSITION_TIP_FORMAT.format(
            holdings=holdings, price=cur_price, price_age_s=price_age_s
        )
        + balance_units_note(holdings, venue_units, cur_price, qrate, price_age_s),
        "position_val": position_val,
        "priced": True,
        "path": "priced",
    }


def _compose_ammo_cell(
    stats_pv: float,
    holdings: float,
    cur_price: float,
    qrate: float,
    target_val: float,
    price_age_s: float | None = None,
    venue_units: float | None = None,
    venue_refusal=None,
    lot_units: float | None = None,
) -> dict:
    """The Ammo cell ``TableCellsModel.ammo_cell`` composes for the browser row, so both
    builds draw ``holdings`` priced at ``cur_price`` less ``target_val``."""
    return dict(
        TableCellsModel().ammo_cell(
            stats_pv,
            holdings,
            cur_price,
            qrate,
            target_val,
            price_age_s=price_age_s,
            venue_units=venue_units,
            venue_refusal=venue_refusal,
            lot_units=lot_units,
        )
    )


def _compose_table_target_denom_cell(
    quote_currency: str,
    base_asset: str,
    exchange_id: str,
    target_usd: float,
) -> tuple[str, str]:
    """`(cell_text, color_hex)` for a Target-BTC or Target-ETH cell.

    Returns an empty `cell_text` when `base_asset` equals `quote_currency`,
    when `target_usd` is not positive, or when the pair is unlisted on
    `exchange_id`.
    """
    _quote = (quote_currency or "").upper()
    _base = (base_asset or "").upper()
    _neutral = ds.TEXT_MED
    if not _quote or not _base:
        return ("", _neutral)
    if _base == _quote:
        # Self-reference row hidden (e.g. BTC bot's Target BTC cell).
        return ("", _neutral)
    if target_usd <= 0:
        return ("", _neutral)
    try:
        from src.exchange.currency_rate_monitor import get_currency_monitor
        from src.exchange.market_pairs_scout import get_scout

        _rates = get_currency_monitor().snapshot()
        _scout = get_scout()
        if _quote == "BTC":
            _quote_usd = float(_rates.btc_usd or 0)
        elif _quote == "ETH":
            _quote_usd = float(_rates.eth_usd or 0)
        else:
            _quote_usd = 0.0
        if _quote_usd <= 0:
            return ("pending", _neutral)
        _pair = _scout.get_pair(_base, _quote, exchange_id=(exchange_id or None))
        if _pair is None:
            return ("—", _neutral)
        _usd_pair = _scout.get_pair(_base, "USD", exchange_id=(exchange_id or None))
        if _usd_pair is None:
            _usd_pair = _scout.get_pair(
                _base, "USDC", exchange_id=(exchange_id or None)
            )
        _usd_pct = float(_usd_pair.pct_24h) if _usd_pair else 0.0
        _units = target_usd / _quote_usd
        _delta = float(_pair.pct_24h) - _usd_pct
        if abs(_delta) < 0.1:
            _color = _neutral
            _sign = ""
        elif _delta > 0:
            _color = ds.SUCCESS
            _sign = "+"
        else:
            _color = ds.ERROR
            _sign = ""
        _figure = f"{units_text(_units)} ({_sign}{_delta:.1f}%)"
        return (held_figure_text(_figure, _rates.held), _color)
    except Exception:  # noqa: BLE001 - table paint best-effort
        return ("", _neutral)
