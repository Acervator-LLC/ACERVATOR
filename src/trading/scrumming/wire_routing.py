"""Smart Wire routing and wire-credit provenance for ScrummingBot.

Routes each wire's share of a scrum or manual sale's Profit to downstream bots
in whole cents, carrying the rest on the wire, applies incoming wire USD to the
fold queue (or parks it when no tranches are open), and keeps per-tranche
wire-credit provenance bounded.
"""

from __future__ import annotations

import logging
from decimal import Decimal
from typing import Any, Optional, TYPE_CHECKING

from ...core.event_bus import LINE_KIND_WIRE_FLOW
from ..container.config import as_finite_float
from ..otd_math import WHOLE_PCT, DistanceSettingUnreadable
from ..smart_wire import (
    IDLE_NO_BOT,
    IDLE_NO_PROFIT,
    IDLE_OTHER_WALLET,
    MIN_WIRE_USD,
    WireCarry,
    profit_held_usd,
    scaled_wire_pct,
    wire_booking,
    wire_share_usd,
    wire_total_pct,
)
from ..wallet_reservations import wallet_currency, wallet_key
from .sizing import (
    held_wire_usd,
    interval_sale_profit_usd,
    sale_profit_usd,
    tranche_wire_usd,
    wire_credit_entries,
)

logger = logging.getLogger("acervator.scrumming")

if TYPE_CHECKING:
    from ..scrumming_bot import ScrummingBot as _Host
else:
    _Host = object


_WIRE_CREDIT_CAP = 20
"""Per-tranche cap on wire-credit DETAIL entries.

Everything older is folded into ``wire_credits_rolled``, which keeps the
totals exactly.
"""

_WIRE_HELD_FORMAT = (
    "WIRE HELD ({label}): the ${proceeds:.4f} this sale left holds no Profit "
    "past the dollars that buy back its {units:.6f} units at the Minimum "
    "Opposing Trade Distance with the buy fee, so no wire carries any of it."
)
"""The ``bot.log`` line ``_route_scrum_proceeds_via_wires`` writes for a sale
with no ``_sale_profit_usd``."""

WIRE_BOOKED_FORMAT = (
    "WIRE BOOKED ({label}): ${booked:.4f} to {target}, from {pct:.2f}% of this "
    "sale's ${profit:.4f} Profit (${share:.4f}) and the ${before:.4f} the wire "
    "carried. ${after:.4f} stays carried on the wire."
)
WIRE_CARRIED_FORMAT = (
    "WIRE CARRIED ({label}): ${share:.4f} for {target}, {pct:.2f}% of this "
    "sale's ${profit:.4f} Profit, joins the ${before:.4f} the wire carried. The "
    "wire now carries ${after:.4f} and books it once it reaches ${step:.2f}."
)
WIRE_OTHER_WALLET_FORMAT = (
    "WIRE HELD ({label}): {target} trades another wallet, so ${share:.4f} stays "
    "with this bot."
)
WIRE_NO_BOT_FORMAT = (
    "WIRE HELD ({label}): no bot {target} is in the fleet, so ${share:.4f} stays "
    "with this bot."
)
WIRE_NO_SHARE_FORMAT = (
    "WIRE HELD ({label}): {target} takes no share of this sale's ${profit:.4f} "
    "Profit at {pct:.2f}% after the outflow cap."
)
WIRE_OUT_FORMAT = (
    "WIRE OUT ({label}): ${left:.4f} of the ${profit:.4f} Profit in "
    "${proceeds:.4f} of proceeds left this bot across {count} wire(s), "
    "${booked:.4f} booked and the rest carried. ${kept:.4f} stays with this bot."
)
WIRE_CARRY_RETURNED_FORMAT = (
    "WIRE CARRY RETURNED: the wire to {target} is gone, so the ${usd:.4f} it "
    "carried comes back to this bot as wire credit. {place}"
)
"""The ``bot.log`` lines each wire's share of a sale's Profit writes, one per wire."""


def _short_id(bot_id: str) -> str:
    """``bot_id`` cut to eight characters and an ellipsis, as the wire lines print a target."""
    text = str(bot_id)
    return text[:8] + "…" if len(text) > 8 else text


def _roll_wire_credit_overflow(tranche: dict) -> int:
    """Trim a tranche's ``wire_credits`` to the cap, folding the excess
    into a lossless ``wire_credits_rolled`` aggregate.

    Returns how many detail entries were rolled up. The aggregate
    preserves count, total USD and USD-per-source, so no credited dollar
    leaves the record — only per-event granularity ages out.
    """
    wc = tranche.get("wire_credits")
    if not isinstance(wc, list) or len(wc) <= _WIRE_CREDIT_CAP:
        return 0
    overflow = wc[:-_WIRE_CREDIT_CAP]
    del wc[:-_WIRE_CREDIT_CAP]
    rolled = tranche.setdefault(
        "wire_credits_rolled",
        {
            "count": 0,
            "total_usd": 0.0,
            "by_source": {},
            "first_ts": None,
            "last_ts": None,
        },
    )
    by_source = rolled.setdefault("by_source", {})
    for e in overflow:
        if not isinstance(e, dict):
            continue
        try:
            usd = float(e.get("usd", 0.0) or 0.0)
        except (TypeError, ValueError):
            usd = 0.0
        src = str(e.get("source", "") or "unknown")
        rolled["count"] = int(rolled.get("count", 0)) + 1
        rolled["total_usd"] = round(float(rolled.get("total_usd", 0.0) or 0.0) + usd, 8)
        by_source[src] = round(float(by_source.get(src, 0.0) or 0.0) + usd, 8)
        ts = e.get("ts")
        if ts is not None:
            if rolled.get("first_ts") is None:
                rolled["first_ts"] = ts
            rolled["last_ts"] = ts
    return len(overflow)


class WireRoutingMixin(_Host):
    """Smart Wire outflow routing, inflow application, and provenance.

    Methods keep ``self``; composed into ``ScrummingBot``. Outflow
    routing is best-effort and never raises into the caller's sell path.
    """

    # ScrummingBot supplies these at runtime; the annotations create no attributes.
    _anchor_target_balance: float
    _pending_wire_ledger: list[dict]
    _target_balance: Any

    def set_smart_wire(self, manager) -> None:
        """Attach a Smart Wire manager for cross-compounding."""
        self._smart_wire_mgr = manager

    def _shares_wallet(self, other: Any) -> bool:
        """True where ``other`` trades this bot's ``config.exchange_id`` and quote
        currency, the one wallet a wire moves dollars inside."""
        other_config = getattr(other, "config", None)
        return wallet_key(
            getattr(other_config, "exchange_id", ""),
            wallet_currency(
                getattr(other_config, "symbol", ""),
                getattr(other_config, "base_currency", ""),
            ),
        ) == wallet_key(
            self.config.exchange_id,
            wallet_currency(self.config.symbol, self.config.base_currency),
        )

    def _sale_profit_usd(
        self, proceeds_usd: float, sold_units: float, sale_price: float
    ) -> float:
        """``sale_profit_usd`` of one sale at ``opposing_distance_settings``, 0.0 where a distance setting is unreadable."""
        try:
            distance = self.opposing_distance_settings()
        except DistanceSettingUnreadable:
            return 0.0
        return sale_profit_usd(proceeds_usd, sold_units, sale_price, distance)

    def _interval_sale_profit_usd(self) -> float:
        """``interval_sale_profit_usd`` of ``_target_balance`` at ``opposing_distance_settings``, 0.0 where either is unreadable."""
        target = as_finite_float(getattr(self, "_target_balance", None))
        if target is None:
            return 0.0
        try:
            distance = self.opposing_distance_settings()
        except DistanceSettingUnreadable:
            return 0.0
        return interval_sale_profit_usd(target, distance)

    def wire_carry(self, target_id: str) -> WireCarry:
        """The ``WireCarry`` of this bot's wire to ``target_id``: its share of an interval sale's Profit and its carried dollars.

        Its share is ``scaled_wire_pct`` of ``_interval_sale_profit_usd`` over
        ``get_outgoing_wires``, the shares ``_route_scrum_proceeds_via_wires`` splits a sale by.
        """
        manager = self._smart_wire_mgr
        wires = manager.get_outgoing_wires(self.bot_id)
        profit = self._interval_sale_profit_usd()
        share_pct = scaled_wire_pct(
            wires.get(target_id), wire_total_pct(wires.values())
        )
        share_usd = profit * share_pct / 100.0
        reader = getattr(manager, "wire_carried", None)
        carried_usd = float(reader(self.bot_id, target_id)) if callable(reader) else 0.0
        target = (getattr(manager, "_bot_refs", {}) or {}).get(target_id)
        reason: Optional[str] = None
        if target is None:
            reason = IDLE_NO_BOT
        elif not self._shares_wallet(target):
            reason = IDLE_OTHER_WALLET
        elif share_usd <= 0.0:
            reason = IDLE_NO_PROFIT
        return WireCarry(
            share_usd=share_usd,
            profit_usd=profit,
            carried_usd=carried_usd,
            idle_reason=reason,
        )

    def _wire_line(self, message: str) -> None:
        """Emit ``message`` as one ``LINE_KIND_WIRE_FLOW`` ``bot.log`` line for this bot."""
        self._bus.emit(
            "bot.log", bot_id=self.bot_id, message=message, kind=LINE_KIND_WIRE_FLOW
        )

    def _outflow_cap_pct(self, scrum_usd: float, wire_count: int) -> float:
        """``compute_safe_outflow_pct`` of ``scrum_usd`` over ``get_swos_inputs``, split across ``wire_count`` wires."""
        per_wire_safe_pct = 100.0
        try:
            swos_inputs = self.get_swos_inputs()
            if swos_inputs:
                from ..smart_wire import compute_safe_outflow_pct

                safe_pct = compute_safe_outflow_pct(
                    scrum_profit_usd=float(scrum_usd), **swos_inputs
                )
                per_wire_safe_pct = safe_pct / max(1, wire_count)
                logger.debug(
                    "SWOS %s (scrum-route): safe=%.2f%% ÷ %d "
                    "wires = %.2f%% per-wire (scrum_usd=$%.4f)",
                    self.bot_id,
                    safe_pct,
                    wire_count,
                    per_wire_safe_pct,
                    scrum_usd,
                )
        except Exception as _swos_exc:  # noqa: BLE001 - best-effort
            logger.debug(
                "SWOS %s (scrum-route) pre-check raised %s — "
                "falling back to raw pct.",
                self.bot_id,
                _swos_exc,
            )
        return per_wire_safe_pct

    def _route_one_wire(
        self,
        manager: Any,
        target_id: str,
        share: Decimal,
        pct: float,
        profit: Decimal,
        label: str,
        sell_fill: float,
    ) -> tuple[Decimal, Decimal]:
        """Send ``share`` along this bot's wire to ``target_id`` and answer ``(left, booked)``, the dollars that left the sale and those booked.

        ``wire_booking`` books the whole cents of ``share`` plus the wire's
        carried dollars through the target's ``apply_wire_income``, and the rest
        stays carried; one ``bot.log`` line names the outcome.
        """
        tag = label.upper()
        short = _short_id(target_id)
        if share <= 0:
            self._wire_line(
                WIRE_NO_SHARE_FORMAT.format(
                    label=tag, target=short, profit=profit, pct=pct
                )
            )
            return Decimal(0), Decimal(0)
        target = (getattr(manager, "_bot_refs", {}) or {}).get(target_id)
        if target is None or not hasattr(target, "apply_wire_income"):
            self._wire_line(
                WIRE_NO_BOT_FORMAT.format(label=tag, target=short, share=share)
            )
            return Decimal(0), Decimal(0)
        if not self._shares_wallet(target):
            self._wire_line(
                WIRE_OTHER_WALLET_FORMAT.format(label=tag, target=short, share=share)
            )
            return Decimal(0), Decimal(0)
        ref = f"{label}@{sell_fill:.8f}"
        reader = getattr(manager, "wire_carried", None)
        holder = getattr(manager, "hold_wire_carry", None)
        if not callable(reader) or not callable(holder):
            booked, _ = wire_booking(Decimal(0), share)
            if booked > 0:
                target.apply_wire_income(usd=float(booked), source=self.bot_id, ref=ref)
            return booked, booked
        before = reader(self.bot_id, target_id)
        booked, after = wire_booking(before, share)
        if booked > 0:
            target.apply_wire_income(usd=float(booked), source=self.bot_id, ref=ref)
        holder(self.bot_id, target_id, after)
        if booked <= 0:
            self._wire_line(
                WIRE_CARRIED_FORMAT.format(
                    label=tag,
                    target=short,
                    share=share,
                    pct=pct,
                    profit=profit,
                    before=before,
                    after=after,
                    step=MIN_WIRE_USD,
                )
            )
            return share, booked
        self._wire_line(
            WIRE_BOOKED_FORMAT.format(
                label=tag,
                target=short,
                booked=booked,
                pct=pct,
                profit=profit,
                share=share,
                before=before,
                after=after,
            )
        )
        self._record_wire_booking(manager, target_id, booked, pct, profit, label)
        return share, booked

    def _record_wire_booking(
        self,
        manager: Any,
        target_id: str,
        booked: Decimal,
        pct: float,
        profit: Decimal,
        label: str,
    ) -> None:
        """Append one ``WireTransaction`` of ``booked`` and book it through ``SmartWireManager.book_transfer``."""
        _txns = getattr(manager, "_transactions", None)
        if _txns is not None:
            try:
                from ..smart_wire import WireTransaction
                import time as _wt_time

                _txns.append(
                    WireTransaction(
                        timestamp=int(_wt_time.time()),
                        source_bot=self.bot_id,
                        target_bot=str(target_id),
                        amount=float(booked),
                        wire_type=f"{label.upper()}_ROUTE",
                        reason=f"{pct:.2f}% of ${profit:.4f} {label} Profit",
                    )
                )
            except Exception as _sup:  # noqa: BLE001 - audit-only
                logger.debug(
                    "suppressed in %s: %s: %s",
                    "_record_wire_booking",
                    type(_sup).__name__,
                    _sup,
                )
        _booker = getattr(manager, "book_transfer", None)
        if _booker is None:
            logger.warning(
                "Bot %s routed $%.4f to %s through a wire "
                "manager with no book_transfer, so neither the "
                "wire totals nor the provenance breakdown the "
                "Bot Swarm tab draws records this transfer",
                self.bot_id,
                float(booked),
                target_id,
            )
        else:
            _booker(self.bot_id, target_id, float(booked))

    def _route_scrum_proceeds_via_wires(
        self,
        scrum_usd: float,
        sold_units: float,
        sell_fill: float,
        label: str = "scrum",
        profit_usd: Optional[float] = None,
    ) -> float:
        """Send each outgoing wire its share of ``_sale_profit_usd``, or of ``profit_usd`` for a sale with no buy-back, through ``_route_one_wire``.

        Answers the dollars that left the sale, booked and carried, which the caller takes off ``scrum_usd``; ``logger`` takes any failure.
        """
        left = Decimal(0)
        booked = Decimal(0)
        try:
            _wire_mgr = self._smart_wire_mgr
            if _wire_mgr is None or not hasattr(_wire_mgr, "get_outgoing_wires"):
                return 0.0
            _wires = _wire_mgr.get_outgoing_wires(self.bot_id)
            if not _wires:
                return 0.0
            profit = profit_held_usd(
                self._sale_profit_usd(scrum_usd, sold_units, sell_fill)
                if profit_usd is None
                else profit_usd
            )
            if profit <= 0:
                self._wire_line(
                    _WIRE_HELD_FORMAT.format(
                        label=label.upper(), proceeds=scrum_usd, units=sold_units
                    )
                )
                return 0.0
            _total_pct = wire_total_pct(_wires.values())
            if _total_pct > WHOLE_PCT:
                self._bus.emit(
                    "bot.log",
                    bot_id=self.bot_id,
                    message=(
                        f"WIRE WARNING: outgoing wires sum to "
                        f"{_total_pct:.1f}% (>100%); clamping to "
                        f"100% via {WHOLE_PCT / _total_pct:.4f}× scaling factor."
                    ),
                )
            _per_wire_safe_pct = self._outflow_cap_pct(scrum_usd, len(_wires))
            for _tgt_id, _pct in _wires.items():
                try:
                    _eff_pct = min(
                        scaled_wire_pct(_pct, _total_pct), _per_wire_safe_pct
                    )
                    _share = wire_share_usd(profit, _eff_pct, profit - left)
                    _left, _booked = self._route_one_wire(
                        _wire_mgr,
                        str(_tgt_id),
                        _share,
                        _eff_pct,
                        profit,
                        label,
                        sell_fill,
                    )
                    left += _left
                    booked += _booked
                except Exception as _wone_exc:
                    logger.warning(
                        "Bot %s wire route to %s failed (label=%s): %s",
                        self.bot_id,
                        _tgt_id,
                        label,
                        _wone_exc,
                    )
            if left > 0:
                self._wire_line(
                    WIRE_OUT_FORMAT.format(
                        label=label.upper(),
                        left=left,
                        profit=profit,
                        proceeds=scrum_usd,
                        count=len(_wires),
                        booked=booked,
                        kept=scrum_usd - float(left),
                    )
                )
        except Exception as _wr_exc:
            logger.warning(
                "Bot %s %s-time wire routing raised: %s "
                "(continues with full proceeds to local accounting)",
                self.bot_id,
                label,
                _wr_exc,
            )
            return 0.0
        return float(left)

    def apply_wire_income(self, usd: float, source: str, ref: str = "") -> dict:
        """Apply incoming Smart Wire USD to this bot's fold queue.

        Semantic (two cases):

        1. `_fold_tranches` non-empty: distribute `usd` EVENLY across
           all existing tranches. Each tranche's `usd` grows by
           `usd / len(tranches)`. `_fold_queue_usd` recomputed as the
           sum. Each tranche gains a `wire_credits` provenance entry
           naming the source bot + ref.

        2. `_fold_tranches` empty: park the USD in `_pending_wire_credits`
           with a ledger entry. The bucket drains at the next fold-tranche
           build on any of the three build loops, and on state restore --
           see `_land_pending_wire_credits`. On the SCRUM loop with a queue
           that was empty, the whole pool goes to the first new tranche and
           its initial `usd` = scrum_usd + pending.

        Non-blocking: caller ignores return value in happy path. Rejects
        invalid USD with {"applied": False, "reason": ...}.
        """
        try:
            u = float(usd)
        except (TypeError, ValueError):
            return {"applied": False, "reason": f"usd must be numeric; got {usd!r}"}
        if u <= 0:
            return {"applied": False, "reason": f"usd must be > 0; got {u}"}

        src = str(source or "?")
        rf = str(ref or "")
        import time as _t

        credit = {"ts": _t.time(), "source": src, "usd": u, "ref": rf}

        if self._fold_tranches:
            # Case 1 — even distribution across existing tranches
            share = self._spread_wire_usd_over_fold_queue(u, [credit])
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"WIRE INCOME: +${u:.4f} from {src} distributed "
                    f"evenly across {len(self._fold_tranches)} "
                    f"tranche(s) (${share:.4f}/tranche). Fold queue "
                    f"now ${self._fold_queue_usd:.4f}."
                ),
                kind=LINE_KIND_WIRE_FLOW,
            )
            logger.info(
                "Bot %s wire income %.4f from %s → %d tranches",
                self.bot_id,
                u,
                src,
                len(self._fold_tranches),
            )
            return {
                "applied": True,
                "mode": "distributed",
                "tranches_credited": len(self._fold_tranches),
                "per_tranche_usd": share,
                "new_fold_queue_usd": self._fold_queue_usd,
            }

        # Case 2 — no tranches yet; park in pending
        self._pending_wire_credits += u
        self._pending_wire_ledger.append(credit)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"WIRE INCOME PENDING: +${u:.4f} from {src} parked "
                f"(no open tranches). Pending total "
                f"${self._pending_wire_credits:.4f}. Lands in the "
                f"fold queue when the next sell opens a tranche."
            ),
            kind=LINE_KIND_WIRE_FLOW,
        )
        logger.info(
            "Bot %s wire income %.4f from %s → pending " "(no tranches)",
            self.bot_id,
            u,
            src,
        )
        return {
            "applied": True,
            "mode": "pending",
            "pending_total": self._pending_wire_credits,
            "ledger_size": len(self._pending_wire_ledger),
        }

    def take_back_wire_carry(self, usd: float, target_id: str) -> float:
        """Load ``usd`` that this bot's removed wire to ``target_id`` carried onto the fold queue, or park it, as wire credit."""
        import time as _t

        amount = float(usd)
        credit = {
            "ts": _t.time(),
            "source": self.bot_id,
            "usd": amount,
            "ref": f"carried on the wire to {target_id}",
        }
        if self._fold_tranches:
            self._spread_wire_usd_over_fold_queue(amount, [credit])
            place = f"Fold queue now ${self._fold_queue_usd:.4f}."
        else:
            self._park_wire_credits(amount, [credit])
            place = f"Pending total ${self._pending_wire_credits:.4f}."
        self._wire_line(
            WIRE_CARRY_RETURNED_FORMAT.format(
                target=_short_id(target_id), usd=amount, place=place
            )
        )
        return amount

    def _spread_wire_usd_over_fold_queue(self, usd: float, entries: list) -> float:
        """Add `usd` evenly to every standing fold tranche.

        Each tranche's `usd` grows by `usd / len(tranches)` and gains one
        `wire_credits` entry per element of `entries`, each entry's own
        `usd` divided by the same count. Recomputes `_fold_queue_usd`
        from the per-tranche sums.

        Returns the per-tranche share, or 0.0 when the fold queue holds
        no tranche.
        """
        tranches = self._fold_tranches
        if not tranches:
            return 0.0
        n = len(tranches)
        share = float(usd) / n
        for t in tranches:
            t["usd"] = float(t.get("usd", 0) or 0) + share
            self._add_wire_credits(
                t,
                [
                    {
                        "ts": e.get("ts"),
                        "source": e.get("source", "?"),
                        "usd": float(e.get("usd", 0.0) or 0.0) / n,
                        "ref": e.get("ref", ""),
                    }
                    for e in entries
                ],
            )
        self._refresh_fold_queue_total()
        return share

    def _refresh_fold_queue_total(self) -> float:
        """Set `_fold_queue_usd` to the total the tranche rows hold.

        `_fold_queue_usd` is the scalar the Fold Tranches panel prints
        and the fold gate reads. Every write to a tranche's `usd` moves
        it. Returns the new total.
        """
        total = 0.0
        for t in getattr(self, "_fold_tranches", None) or []:
            total += float(t.get("usd", 0) or 0)
        self._fold_queue_usd = total
        return total

    def _land_pending_wire_credits(self) -> float:
        """Move the parked pool into a fold queue that now holds tranches.

        `_pending_wire_credits` is the bucket `apply_wire_income`
        case 2 fills when the fold queue is empty.
        Case 1 distributes evenly the moment a tranche exists, so a
        parked pool standing beside an open tranche is money that missed
        its destination.

        Three build loops create fold tranches -- the SCRUM sell, the
        DIST sell and `_execute_manual_rebalance`. Only the SCRUM loop
        drained the bucket, and only when the queue was empty before it,
        so a DIST or manual sell that opened the first tranche stranded
        the pool until the queue emptied again and a SCRUM fired.

        Called after every build loop and on state restore. Distribution
        is `_spread_wire_usd_over_fold_queue`, the same routine case 1
        uses, so wire USD reaches the same place whether it arrives with
        tranches standing or lands afterwards.

        Returns the landed amount. Returns 0.0 when the pool is empty or
        the fold queue holds no tranche.
        """
        pending = float(getattr(self, "_pending_wire_credits", 0.0) or 0.0)
        tranches = getattr(self, "_fold_tranches", None) or []
        if pending <= 0.0 or not tranches:
            return 0.0

        n = len(tranches)
        ledger = list(getattr(self, "_pending_wire_ledger", []) or [])
        share = self._spread_wire_usd_over_fold_queue(pending, ledger)
        self._pending_wire_credits = 0.0
        self._pending_wire_ledger = []

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"WIRE LANDED: ${pending:.4f} of parked credit spread "
                    f"across {n} standing tranche(s) "
                    f"(${share:.4f}/tranche). Fold queue now "
                    f"${self._fold_queue_usd:.4f}. Pending cleared."
                ),
            )
        except Exception as exc:  # noqa: BLE001 - operator log only
            logger.debug("_land_pending_wire_credits: log emit failed: %s", exc)

        logger.info(
            "Bot %s landed %.4f pending wire credits across %d tranches",
            self.bot_id,
            pending,
            n,
        )
        return pending

    def _park_wire_credits(self, usd: float, entries: list) -> float:
        """Add ``usd`` to ``_pending_wire_credits`` and ``entries`` to
        ``_pending_wire_ledger``, and return the pool total."""
        self._pending_wire_credits = float(
            getattr(self, "_pending_wire_credits", 0.0) or 0.0
        ) + float(usd)
        self._pending_wire_ledger = list(
            getattr(self, "_pending_wire_ledger", []) or []
        ) + [dict(e) for e in entries]
        return self._pending_wire_credits

    def _return_wire_credits_to_pool(self, tranche: dict) -> float:
        """Park ``held_wire_usd`` of ``tranche`` through ``_park_wire_credits``, its
        ``wire_credit_entries`` scaled to that amount, and return the amount."""
        amount = held_wire_usd(tranche)
        if amount <= 0.0:
            return 0.0
        recorded = tranche_wire_usd(tranche)
        entries = wire_credit_entries(tranche)
        if recorded > amount:
            for entry in entries:
                entry["usd"] = float(entry.get("usd", 0.0) or 0.0) * (amount / recorded)
        pool = self._park_wire_credits(amount, entries)
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"WIRE CREDITS RETURNED: ${amount:.4f} of wire credit on the "
                f"tranche sold at ${float(tranche.get('ref', 0.0) or 0.0):.8f} "
                f"went back to the pool, because that tranche's own sale "
                f"dollars are spent. Pool now ${pool:.4f}; it lands on the "
                f"next tranche a sale opens."
            ),
            kind=LINE_KIND_WIRE_FLOW,
        )
        return amount

    def _add_wire_credits(self, tranche: dict, entries: list) -> None:
        """Append wire-credit provenance to a tranche, bounded.

        Every wire-income event appends one entry to every open tranche,
        so growth is credits × tranches. Detail is capped at the most
        recent ``_WIRE_CREDIT_CAP`` entries; older entries fold into a
        running ``wire_credits_rolled`` aggregate that preserves the
        totals (count, total USD, USD per source) exactly. No credited
        dollar disappears from the record; only per-event granularity
        ages out.
        """
        if entries:
            tranche.setdefault("wire_credits", []).extend(entries)
        _roll_wire_credit_overflow(tranche)

    def _compact_wire_credits(self) -> int:
        """Fold already-oversized tranches down on state restore.

        The cap in ``_add_wire_credits`` only engages on the next append,
        so a tranche that never receives another credit would never
        compact. Returns the number of detail entries rolled into the
        aggregate.
        """
        rolled = 0
        for t in getattr(self, "_fold_tranches", None) or []:
            rolled += _roll_wire_credit_overflow(t)
        return rolled

    def _absorb_pending_wire_credits_into(self, new_tranche: dict) -> float:
        """Merge `_pending_wire_credits` into a freshly-formed tranche.

        Called from `_execute_sell` at the tranche-append site. If the
        pending bucket has usd > 0, the new tranche's `usd` grows by that
        amount, the bucket clears, and the ledger entries become this
        tranche's `wire_credits` provenance.

        Returns the absorbed amount (for logging).
        """
        pending = float(self._pending_wire_credits or 0.0)
        if pending <= 0:
            return 0.0
        new_tranche["usd"] = float(new_tranche.get("usd", 0) or 0) + pending
        self._add_wire_credits(new_tranche, list(self._pending_wire_ledger))
        self._pending_wire_credits = 0.0
        self._pending_wire_ledger = []
        self._bus.emit(
            "bot.log",
            bot_id=self.bot_id,
            message=(
                f"WIRE ABSORB: ${pending:.4f} pending wire credits "
                f"absorbed into new tranche (usd now "
                f"${new_tranche['usd']:.4f}). Pending cleared."
            ),
        )
        logger.info(
            "Bot %s absorbed %.4f pending wire credits into new tranche",
            self.bot_id,
            pending,
        )
        return pending

    def clear_pending_wire_credits(self, reason: str = "operator") -> dict:
        """Discard this bot's parked wire credits. Trades nothing.

        `_pending_wire_credits` is bookkeeping, not custody: no code path
        places an order, withdraws, or transfers exchange funds on the
        strength of it. All bots share one exchange wallet, so a Smart
        Wire route is an accounting reallocation of a claim on shared
        cash — the source bot already gave the claim up at the scrum
        site. Clearing the credit releases the earmark; the cash stays in
        the wallet as ordinary spendable balance.

        Returns a report of what was discarded. Never raises.
        """
        amount = float(getattr(self, "_pending_wire_credits", 0.0) or 0.0)
        ledger = list(getattr(self, "_pending_wire_ledger", []) or [])
        report = {
            "bot_id": self.bot_id,
            "symbol": getattr(self.config, "symbol", ""),
            "usd": round(amount, 8),
            "ledger_entries": len(ledger),
            "reason": str(reason),
        }
        if amount <= 1e-9 and not ledger:
            return report

        self._pending_wire_credits = 0.0
        self._pending_wire_ledger = []
        self._wire_credits_discarded_lifetime = round(
            float(getattr(self, "_wire_credits_discarded_lifetime", 0.0) or 0.0)
            + amount,
            8,
        )

        try:
            self.stats.wire_credits_discarded_lifetime = (
                self._wire_credits_discarded_lifetime
            )
        except Exception as exc:  # noqa: BLE001 - telemetry mirror only
            logger.debug("clear_pending_wire_credits: stats mirror failed: %s", exc)

        try:
            self._bus.emit(
                "bot.log",
                bot_id=self.bot_id,
                message=(
                    f"WIRE CREDITS CLEARED ({reason}): discarded "
                    f"${amount:.4f} of parked credit across "
                    f"{len(ledger)} ledger entrie(s). This releases "
                    f"an earmark only — no order was placed and no "
                    f"funds moved; the cash remains in the wallet "
                    f"as spendable balance."
                ),
            )
        except Exception as exc:  # noqa: BLE001 - diagnostic best-effort
            logger.debug("clear_pending_wire_credits: log emit failed: %s", exc)

        logger.info(
            "Bot %s: cleared $%.4f pending wire credits (%d ledger "
            "entries) reason=%s",
            self.bot_id,
            amount,
            len(ledger),
            reason,
        )
        return report
