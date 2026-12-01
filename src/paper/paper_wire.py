"""Smart wire profit routing between paper bots, forked over
``src/simulator/sim_wire.py``.

``PaperWireManager`` holds the wire topology and one ``PaperWireLedger`` per
paper bot. ``distribute_sale_profit`` moves each wire's share of a bot's
sale Profit into the target's standing fold tranches through
``apply_wire_income``, and onto the target ledger's ``parked_usd`` when no
``FakeBalance`` is attached for it, and ``land_parked_credits`` spreads a parked
pool once the target's own scrum builds a tranche. ``compute_safe_outflow_pct``
caps a share only when the attached source answers ``get_swos_inputs``, which a
``FakeBalance`` does not.
"""

from __future__ import annotations

import logging
import math
import time
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any, Optional

from ..trading.smart_wire import (
    CARRY_KEY,
    CHANGE_ACT,
    MAKER_KEY,
    MIN_WIRE_USD,
    OPERATOR_MAKER,
    REMOVE_ACT,
    WireCarries,
    WireMakers,
    compute_safe_outflow_pct,
    mature_profit_usd,
    pct_kind_refusal,
    profit_held_usd,
    read_maker,
    routable_pct,
    saved_carry_usd,
    scaled_wire_pct,
    wire_booking,
    wire_change_refusal,
    wire_share_usd,
    wire_total_pct,
)

logger = logging.getLogger("acervator.paper.wire")

#: ``WireTransaction.wire_type`` for a sale's route, the name Live books it under.
SALE_WIRE_TYPE = "SCRUM_ROUTE"

#: The provenance key ``register_bot`` writes for capital no wire supplied.
SEED_SOURCE = "SEED"

#: What ``_safe_outflow_pct`` answers with no ``get_swos_inputs``.
UNCAPPED_OUTFLOW_PCT: float = 100.0


@dataclass
class PaperWireTransaction:
    """One transfer ``PaperWireManager`` booked, typed by ``wire_type``."""

    timestamp: int
    source_bot: str
    target_bot: str
    amount: float
    wire_type: str
    reason: str = ""


@dataclass
class PaperWireLedger:
    """Profit provenance, wire totals and parked credits for one paper bot.

    ``provenance`` maps each funder id to the amount it supplied, with
    ``SEED_SOURCE`` for the seed capital, and ``parked_usd`` holds what
    ``land_parked_credits`` has yet to spread into fold tranches.
    """

    bot_id: str
    asset: str
    total_profit: float = 0.0
    available_profit: float = 0.0
    wired_in: float = 0.0
    wired_out: float = 0.0
    provenance: dict = field(default_factory=dict)
    starting_balance: float = 0.0
    mature_profit_allocated: float = 0.0
    parked_usd: float = 0.0
    parked_credits: list = field(default_factory=list)

    @property
    def predominant_source(self) -> Optional[str]:
        """The largest funder id in ``provenance`` other than ``SEED_SOURCE``."""
        sources = {
            key: value
            for key, value in self.provenance.items()
            if key != SEED_SOURCE and value > 0
        }
        if not sources:
            return None
        return max(sources, key=sources.get)

    @property
    def mature_profit_total(self) -> float:
        """``starting_balance`` read against ``starting_balance`` plus
        ``total_profit`` through ``mature_profit_usd``."""
        return mature_profit_usd(
            self.starting_balance, self.starting_balance + self.total_profit
        )

    @property
    def mature_profit_available(self) -> float:
        """``mature_profit_total`` less ``mature_profit_allocated``."""
        return self.mature_profit_total - self.mature_profit_allocated


def spread_over_fold_queue(balance: Any, usd: float, credits: list) -> float:
    """Add ``usd`` evenly to every standing tranche of ``balance`` and answer
    the per-tranche share.

    Each tranche's ``usd`` grows by ``usd`` over the tranche count and gains one
    ``wire_credits`` entry per element of ``credits``, each entry's own ``usd``
    divided by the same count.
    """
    tranches = getattr(balance, "fold_tranches", None) or []
    if not tranches:
        return 0.0
    count = len(tranches)
    share = float(usd) / count
    for tranche in tranches:
        tranche["usd"] = float(tranche.get("usd", 0) or 0) + share
        if credits:
            tranche.setdefault("wire_credits", []).extend(
                {
                    "ts": one.get("ts"),
                    "source": one.get("source", "?"),
                    "usd": float(one.get("usd", 0.0) or 0.0) / count,
                    "ref": one.get("ref", ""),
                }
                for one in credits
            )
    return share


def apply_wire_income(balance: Any, usd: float, source: str, ref: str = "") -> dict:
    """Spread ``usd`` over ``balance``'s standing fold tranches, join it to ``balance.cash_usd``, and answer whether it was applied.

    A balance holding no tranche answers ``applied`` False, which ``PaperWireManager.distribute_sale_profit`` reads as the parked case.
    """
    try:
        amount = float(usd)
    except (TypeError, ValueError):
        return {"applied": False, "reason": f"usd must be numeric; got {usd!r}"}
    if not math.isfinite(amount) or amount <= 0:
        return {"applied": False, "reason": f"usd must be > 0; got {amount}"}
    credit = {
        "ts": time.time(),
        "source": str(source or "?"),
        "usd": amount,
        "ref": str(ref or ""),
    }
    tranches = getattr(balance, "fold_tranches", None) or []
    if not tranches:
        return {"applied": False, "reason": "no standing fold tranche"}
    share = spread_over_fold_queue(balance, amount, [credit])
    balance.cash_usd = float(balance.cash_usd) + amount
    logger.info(
        "paper wire income %.4f from %s spread over %d tranche(s)",
        amount,
        credit["source"],
        len(tranches),
    )
    return {
        "applied": True,
        "placement": "tranche",
        "tranches_credited": len(tranches),
        "per_tranche_usd": share,
    }


class PaperWireManager:
    """The paper fleet's wire topology and its ``PaperWireLedger`` set.

    ``register_wire`` and ``import_wires`` write the source-to-target map
    ``distribute_sale_profit`` reads on each sale, and ``attach_bot`` holds the
    ``FakeBalance`` of an open paper bot that a share can reach.
    """

    def __init__(self, min_wire_amount: float = MIN_WIRE_USD) -> None:
        self._min_wire = float(min_wire_amount)
        self._ledgers: dict[str, PaperWireLedger] = {}
        self._transactions: list[PaperWireTransaction] = []
        self._wires: dict[str, dict[str, float]] = {}
        self._makers = WireMakers()
        self._carries = WireCarries()
        self._bot_refs: dict[str, Any] = {}
        self._wallets: dict[str, str] = {}

    def attach_bot(self, bot_id: str, bot_ref: Any) -> None:
        """Hold the ``FakeBalance`` of ``bot_id`` that a share can reach."""
        self._bot_refs[str(bot_id)] = bot_ref

    def note_wallet(self, bot_id: str, wallet: str) -> None:
        """Hold the ``wallet_key`` ``bot_id`` trades, which ``_same_wallet`` reads."""
        self._wallets[str(bot_id)] = str(wallet)

    def release_bot(self, bot_id: str) -> bool:
        """Drop the held balance of ``bot_id`` and keep its ledger and wires;
        answers whether one was held."""
        return self._bot_refs.pop(str(bot_id), None) is not None

    def wire_carried(self, source_id: str, target_id: str) -> Decimal:
        """The dollars the ``source_id`` to ``target_id`` wire carries toward its next booking."""
        return self._carries.carried(source_id, target_id)

    def _give_back_carry(
        self, source_id: str, target_id: str, carried_usd: Decimal
    ) -> None:
        """Hand ``carried_usd`` of a removed wire back to ``source_id`` through ``apply_wire_income`` or ``_park_credit``."""
        if carried_usd <= 0:
            return
        usd = float(carried_usd)
        ref = f"carried on the wire to {target_id}"
        source = self._bot_refs.get(str(source_id))
        landed: dict = {"applied": False}
        if source is not None:
            landed = apply_wire_income(source, usd, source=source_id, ref=ref)
        if not landed.get("applied"):
            landed = self._park_credit(source_id, usd, source_id, ref)
        if not landed.get("applied"):
            logger.warning(
                "paper wire: the removed wire %s -> %s carried $%.8f and %s holds "
                "no ledger to take it back, so that earmark is released",
                source_id,
                target_id,
                usd,
                source_id,
            )

    def detach_bot(self, bot_id: str) -> None:
        """Drop ``bot_id`` from ``_bot_refs`` and ``_ledgers`` and every wire
        naming it, as ``SmartWireManager.detach_bot`` drops a live bot."""
        wanted = str(bot_id)
        for source, target, carried_usd in self._carries.release_bot(wanted):
            self._give_back_carry(source, target, carried_usd)
        self._bot_refs.pop(wanted, None)
        self._ledgers.pop(wanted, None)
        self._wires.pop(wanted, None)
        for source in list(self._wires.keys()):
            self._wires[source].pop(wanted, None)
            if not self._wires[source]:
                del self._wires[source]
        self._makers.forget_bot(wanted)

    def register_bot(
        self,
        bot_id: str,
        asset: str,
        seed_amount: float = 200.0,
        funder_bot_id: Optional[str] = None,
    ) -> PaperWireLedger:
        """Create the ``PaperWireLedger`` of ``bot_id`` with ``seed_amount`` as
        its ``starting_balance`` and answer it.

        ``funder_bot_id`` names the ``provenance`` key and ``SEED_SOURCE`` is
        used when it is None, leaving the funder's own ledger untouched.
        """
        wanted = str(bot_id)
        funder = SEED_SOURCE if funder_bot_id is None else str(funder_bot_id)
        ledger = PaperWireLedger(
            bot_id=wanted,
            asset=str(asset or ""),
            provenance={funder: float(seed_amount)},
            starting_balance=float(seed_amount),
        )
        self._ledgers[wanted] = ledger
        logger.info(
            "paper wire: registered %s (%s) with $%.2f from %s",
            wanted,
            asset,
            float(seed_amount),
            funder,
        )
        return ledger

    def register_wire(
        self,
        source_id: str,
        target_id: str,
        pct: float,
        maker: str = OPERATOR_MAKER,
    ) -> dict:
        """Set the ``source_id`` to ``target_id`` percentage in ``_wires``,
        overwriting any prior value, and answer a dict carrying ``applied``.

        An accepted pair also carries ``pct``, ``maker`` and ``replaced_pct``,
        the prior percentage or None, and the accepted range is
        ``0 < pct <= 100``.
        """
        if str(source_id) == str(target_id):
            return {"applied": False, "reason": "source and target must differ"}
        kind_refusal = pct_kind_refusal(pct)
        if kind_refusal:
            return {"applied": False, "reason": kind_refusal}
        try:
            wanted_pct = float(pct)
        except Exception as exc:  # noqa: BLE001 - float() also raises OverflowError
            return {
                "applied": False,
                "reason": (
                    f"pct could not be read as a number: "
                    f"{pct!r} ({type(exc).__name__}: {exc})"
                ),
            }
        if math.isnan(wanted_pct):
            return {
                "applied": False,
                "reason": "pct must be a real number; got nan, which is unordered",
            }
        if wanted_pct <= 0 or wanted_pct > 100:
            return {
                "applied": False,
                "reason": f"pct must be in (0, 100]; got {wanted_pct}",
            }
        maker_refusal = self._makers.refusal(
            str(source_id),
            str(target_id),
            maker,
            CHANGE_ACT,
            held=str(target_id) in self._wires.get(str(source_id), {}),
        )
        if maker_refusal:
            return {"applied": False, "reason": maker_refusal}
        set_refusal = wire_change_refusal(
            self._wires.get(str(source_id), {}), str(target_id), wanted_pct
        )
        if set_refusal:
            return {"applied": False, "reason": set_refusal}
        prior = self._wires.get(str(source_id), {}).get(str(target_id))
        self._wires.setdefault(str(source_id), {})[str(target_id)] = wanted_pct
        self._makers.record(str(source_id), str(target_id), maker)
        if prior is None:
            logger.info(
                "paper wire: registered %s -> %s @ %.2f%% by %s",
                source_id,
                target_id,
                wanted_pct,
                maker,
            )
        else:
            logger.warning(
                "paper wire: OVERWROTE %s -> %s: %.2f%% replaced by %.2f%% by %s",
                source_id,
                target_id,
                float(prior),
                wanted_pct,
                maker,
            )
        return {
            "applied": True,
            "source_id": str(source_id),
            "target_id": str(target_id),
            "pct": wanted_pct,
            "maker": maker,
            "replaced_pct": (None if prior is None else float(prior)),
        }

    def unregister_wire(
        self, source_id: str, target_id: str, maker: str = OPERATOR_MAKER
    ) -> bool:
        """Delete the ``source_id`` to ``target_id`` entry from ``_wires`` and give
        back what it carried; answers whether one existed, and False for a logged
        ``WireMakers.refusal``."""
        source = str(source_id)
        target = str(target_id)
        held = source in self._wires and target in self._wires[source]
        refusal = self._makers.refusal(source, target, maker, REMOVE_ACT, held=held)
        if refusal:
            logger.warning("paper wire: %s", refusal)
            return False
        if held:
            del self._wires[source][target]
            if not self._wires[source]:
                del self._wires[source]
            self._makers.forget(source, target)
            self._give_back_carry(source, target, self._carries.release(source, target))
            logger.info("paper wire: unregistered %s -> %s", source, target)
            return True
        return False

    def get_outgoing_wires(self, source_id: str) -> dict[str, float]:
        """A copy of the ``source_id`` entry in ``_wires``, or an empty dict."""
        return dict(self._wires.get(str(source_id), {}))

    def wire_maker(self, source_id: str, target_id: str) -> Optional[str]:
        """The maker of the held ``source_id`` to ``target_id`` wire, or None for no wire."""
        if str(target_id) not in self._wires.get(str(source_id), {}):
            return None
        return self._makers.maker_of(source_id, target_id)

    def get_ledger(self, bot_id: str) -> Optional[PaperWireLedger]:
        """The ``PaperWireLedger`` of ``bot_id``, or None."""
        return self._ledgers.get(str(bot_id))

    def record_profit(self, bot_id: str, amount: float) -> None:
        """Add ``amount`` to ``bot_id``'s ``total_profit`` and
        ``available_profit``; an id with no ledger is ignored."""
        ledger = self._ledgers.get(str(bot_id))
        if ledger is not None:
            ledger.total_profit += float(amount)
            ledger.available_profit += float(amount)

    def export_wires(self) -> list[dict]:
        """``_wires`` as a list of ``source_id``, ``target_id``, ``pct``,
        ``MAKER_KEY`` and ``CARRY_KEY`` dicts, the rows ``import_wires`` reads back."""
        rows: list[dict] = []
        for source, targets in self._wires.items():
            for target, pct in targets.items():
                admitted_pct = routable_pct(pct)
                if admitted_pct is None:
                    logger.warning(
                        "paper wire: export DROPPED %s -> %s - stored pct %r is "
                        "not a number this reading admits; that route is "
                        "absent from the save",
                        source,
                        target,
                        pct,
                    )
                    continue
                rows.append(
                    {
                        "source_id": str(source),
                        "target_id": str(target),
                        "pct": admitted_pct,
                        MAKER_KEY: self._makers.maker_of(source, target),
                        CARRY_KEY: float(self._carries.carried(source, target)),
                    }
                )
        return rows

    def export_ledgers(self) -> list[dict]:
        """Each ``PaperWireLedger`` as a dict for ``import_ledgers`` to read
        back; a row that raises is dropped and logged."""
        rows: list[dict] = []
        dropped = 0
        for bot_id, ledger in self._ledgers.items():
            try:
                rows.append(
                    {
                        "bot_id": str(bot_id),
                        "asset": str(ledger.asset or ""),
                        "total_profit": float(ledger.total_profit or 0.0),
                        "available_profit": float(ledger.available_profit or 0.0),
                        "wired_in": float(ledger.wired_in or 0.0),
                        "wired_out": float(ledger.wired_out or 0.0),
                        "provenance": dict(ledger.provenance or {}),
                        "starting_balance": float(ledger.starting_balance or 0.0),
                        "mature_profit_allocated": float(
                            ledger.mature_profit_allocated or 0.0
                        ),
                        "parked_usd": float(ledger.parked_usd or 0.0),
                        "parked_credits": [
                            dict(one) for one in (ledger.parked_credits or [])
                        ],
                    }
                )
            except (AttributeError, TypeError, ValueError) as exc:
                dropped += 1
                logger.warning(
                    "paper wire: export DROPPED ledger row for %s (%s: %s); its "
                    "wired_in, wired_out and parked credits are NOT in this save",
                    bot_id,
                    type(exc).__name__,
                    exc,
                )
        if dropped:
            logger.warning(
                "paper wire: exported %d of %d ledger row(s); %d dropped",
                len(rows),
                len(self._ledgers),
                dropped,
            )
        return rows

    def import_wires(self, wires: Any) -> int:
        """Apply an ``export_wires`` snapshot onto ``_wires`` and answer the
        count accepted.

        A row that is not a dict, names no endpoint or carries a ``pct``
        outside ``0 < pct <= 100`` is dropped and logged, a row with no
        ``MAKER_KEY`` reads ``OPERATOR_MAKER``, and a row carries its
        ``saved_carry_usd``.
        """
        if not isinstance(wires, list):
            return 0
        accepted = 0
        lost = 0
        for offered, row in enumerate(wires, start=1):
            if not isinstance(row, dict):
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED wire row %d of %d - it is a %s, "
                    "not a row; that transfer route does not exist this session",
                    offered,
                    len(wires),
                    type(row).__name__,
                )
                continue
            source = row.get("source_id")
            target = row.get("target_id")
            kind_refusal = pct_kind_refusal(row.get("pct", 0))
            if kind_refusal:
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED wire row %d of %d, %s -> %s - "
                    "%s; no route is created at the figure that kind "
                    "converts to",
                    offered,
                    len(wires),
                    source,
                    target,
                    kind_refusal,
                )
                continue
            try:
                pct = float(row.get("pct", 0))
            except Exception as exc:  # noqa: BLE001 - float() also raises OverflowError
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED wire row %d of %d, %s -> %s - "
                    "float() refused pct %r (%s: %s); a sale's Profit from %s never "
                    "reaches %s this session",
                    offered,
                    len(wires),
                    source,
                    target,
                    row.get("pct"),
                    type(exc).__name__,
                    exc,
                    source,
                    target,
                )
                continue
            if not source or not target or math.isnan(pct) or pct <= 0 or pct > 100:
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED wire row %d of %d, %s -> %s @ %r - "
                    "no endpoint, or a pct outside 0 < pct <= 100; that transfer "
                    "route does not exist this session and the growth it carried "
                    "stays with the source bot",
                    offered,
                    len(wires),
                    source,
                    target,
                    pct,
                )
                continue
            self._wires.setdefault(str(source), {})[str(target)] = pct
            self._makers.record(source, target, read_maker(row.get(MAKER_KEY)))
            self._carries.hold(source, target, saved_carry_usd(row))
            accepted += 1
        if accepted:
            logger.info(
                "paper wire: imported %d wire(s) from the paper fleet", accepted
            )
        if lost:
            logger.warning(
                "paper wire: import accepted %d of %d wire row(s) offered; %d lost",
                accepted,
                len(wires),
                lost,
            )
        return accepted

    def import_ledgers(self, ledgers: Any) -> int:
        """Apply an ``export_ledgers`` snapshot onto ``_ledgers``, updating an
        existing ``PaperWireLedger`` in place and creating a missing one, and
        answer the count applied.

        A row that is not a dict or carries no ``bot_id`` is dropped and
        logged.
        """
        if not isinstance(ledgers, list):
            return 0
        accepted = 0
        lost = 0
        for offered, row in enumerate(ledgers, start=1):
            if not isinstance(row, dict) or not row.get("bot_id"):
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED ledger row %d of %d - it is a %s "
                    "with bot_id %r, so it cannot be applied to any bot; one "
                    "bot's wired_in, wired_out and parked credits are not in "
                    "this session",
                    offered,
                    len(ledgers),
                    type(row).__name__,
                    row.get("bot_id") if isinstance(row, dict) else None,
                )
                continue
            bot_id = str(row["bot_id"])
            try:
                ledger = self._ledgers.get(bot_id)
                if ledger is None:
                    ledger = PaperWireLedger(
                        bot_id=bot_id,
                        asset=str(row.get("asset", "") or ""),
                        starting_balance=float(row.get("starting_balance", 0.0) or 0.0),
                    )
                    self._ledgers[bot_id] = ledger
                ledger.total_profit = float(row.get("total_profit", 0.0) or 0.0)
                ledger.available_profit = float(row.get("available_profit", 0.0) or 0.0)
                ledger.wired_in = float(row.get("wired_in", 0.0) or 0.0)
                ledger.wired_out = float(row.get("wired_out", 0.0) or 0.0)
                ledger.mature_profit_allocated = float(
                    row.get("mature_profit_allocated", 0.0) or 0.0
                )
                ledger.parked_usd = float(row.get("parked_usd", 0.0) or 0.0)
                stored_provenance = row.get("provenance")
                if isinstance(stored_provenance, dict):
                    ledger.provenance = {
                        str(key): float(value or 0.0)
                        for key, value in stored_provenance.items()
                    }
                stored_credits = row.get("parked_credits")
                if isinstance(stored_credits, list):
                    ledger.parked_credits = [
                        dict(one) for one in stored_credits if isinstance(one, dict)
                    ]
                if not ledger.asset and row.get("asset"):
                    ledger.asset = str(row["asset"])
                if not ledger.starting_balance and row.get("starting_balance"):
                    ledger.starting_balance = float(row["starting_balance"])
                accepted += 1
            except (AttributeError, TypeError, ValueError) as exc:
                lost += 1
                logger.warning(
                    "paper wire: import DROPPED ledger row for %s (%s: %s) - the "
                    "row is PARTIALLY applied and that bot's wire totals are "
                    "wrong for this session",
                    bot_id,
                    type(exc).__name__,
                    exc,
                )
        if accepted:
            logger.info(
                "paper wire: imported %d ledger(s) from the paper fleet", accepted
            )
        if lost:
            logger.warning(
                "paper wire: import accepted %d of %d ledger row(s) offered; %d lost",
                accepted,
                len(ledgers),
                lost,
            )
        return accepted

    def land_parked_credits(self, bot_id: str, balance: Any) -> float:
        """Spread ``bot_id``'s parked pool over ``balance``'s standing fold
        tranches, add it to ``cash_usd``, and answer what landed.

        Answers 0.0 while ``parked_usd`` is empty or the balance holds no
        tranche.
        """
        ledger = self._ledgers.get(str(bot_id))
        if ledger is None or ledger.parked_usd <= 0.0:
            return 0.0
        tranches = getattr(balance, "fold_tranches", None) or []
        if not tranches:
            return 0.0
        landed = float(ledger.parked_usd)
        share = spread_over_fold_queue(balance, landed, list(ledger.parked_credits))
        balance.cash_usd = float(balance.cash_usd) + landed
        ledger.parked_usd = 0.0
        ledger.parked_credits = []
        logger.info(
            "paper wire: landed $%.4f of parked credit on %s over %d tranche(s) "
            "($%.4f each)",
            landed,
            bot_id,
            len(tranches),
            share,
        )
        return landed

    def _park_credit(
        self, target_id: str, usd: float, source_id: str, ref: str
    ) -> dict:
        """Hold ``usd`` on ``target_id``'s ``parked_usd`` until
        ``land_parked_credits`` spreads it, and answer the result row
        ``distribute_sale_profit`` reports."""
        ledger = self._ledgers.get(str(target_id))
        if ledger is None:
            return {"applied": False, "reason": "target bot has no ledger"}
        ledger.parked_usd += float(usd)
        ledger.parked_credits.append(
            {
                "ts": time.time(),
                "source": str(source_id),
                "usd": float(usd),
                "ref": str(ref or ""),
            }
        )
        logger.info(
            "paper wire: parked $%.4f from %s on %s; its next scrum lands it on "
            "the tranche that scrum builds",
            float(usd),
            source_id,
            target_id,
        )
        return {
            "applied": True,
            "placement": "parked",
            "parked_total": ledger.parked_usd,
        }

    def _same_wallet(self, source_id: str, target_id: str) -> bool:
        """False where ``note_wallet`` holds both bots' keys and the two differ."""
        source = self._wallets.get(str(source_id), "")
        target = self._wallets.get(str(target_id), "")
        return not source or not target or source == target

    def _safe_outflow_pct(self, source_id: str, profit_usd: float) -> float:
        """``compute_safe_outflow_pct`` over the attached source's
        ``get_swos_inputs``, or ``UNCAPPED_OUTFLOW_PCT`` when it answers none."""
        source_ref = self._bot_refs.get(str(source_id))
        getter = getattr(source_ref, "get_swos_inputs", None)
        if getter is None:
            return UNCAPPED_OUTFLOW_PCT
        try:
            inputs = getter()
        except Exception as exc:  # noqa: BLE001 - the cap is advisory on Live too
            logger.debug(
                "paper wire: %s get_swos_inputs raised %s; no safety cap this fire",
                source_id,
                exc,
            )
            return UNCAPPED_OUTFLOW_PCT
        if not inputs:
            return UNCAPPED_OUTFLOW_PCT
        return compute_safe_outflow_pct(scrum_profit_usd=float(profit_usd), **inputs)

    def _land_booked(
        self, source_id: str, target_id: str, booked_usd: Decimal, ref: str
    ) -> dict:
        """Land ``booked_usd`` on ``target_id`` through ``apply_wire_income``, else ``_park_credit``, and answer the landing."""
        if booked_usd <= 0:
            return {"applied": True, "placement": "carried"}
        target = self._bot_refs.get(str(target_id))
        landed: dict = {"applied": False, "reason": "target bot not attached"}
        if target is not None:
            landed = apply_wire_income(
                target, float(booked_usd), source=source_id, ref=ref
            )
        if not landed.get("applied"):
            landed = self._park_credit(target_id, float(booked_usd), source_id, ref)
        return landed

    def distribute_sale_profit(
        self, source_id: str, profit_usd: float, ref: str = ""
    ) -> list[dict]:
        """Route each wire's share of ``source_id``'s ``profit_usd`` to the target and answer one result row per wire.

        A share is capped by ``_safe_outflow_pct``, joins the wire's ``WireCarries`` dollars, and ``wire_booking`` books their whole ``_min_wire`` steps through ``_land_booked`` and ``_book``; no failure raises.
        """
        results: list[dict] = []
        profit = profit_held_usd(profit_usd)
        if profit <= 0:
            return results
        outgoing = self._wires.get(str(source_id))
        if not outgoing:
            return results
        safe_pct = self._safe_outflow_pct(source_id, float(profit))
        per_wire_safe_pct = safe_pct / max(1, len(outgoing))
        total_pct = wire_total_pct(outgoing.values())
        routed = Decimal(0)
        for target_id, raw_pct in outgoing.items():
            admitted_pct = routable_pct(raw_pct)
            if admitted_pct is None:
                logger.warning(
                    "paper wire: %s -> %s carries pct %r, which the Bot Swarm "
                    "tab draws as an em dash; no share is routed rather "
                    "than one computed from the figure that kind converts to",
                    source_id,
                    target_id,
                    raw_pct,
                )
                results.append(
                    {
                        "target_id": target_id,
                        "pct": None,
                        "share": 0.0,
                        "applied": False,
                        "reason": "stored pct is not a number this reading admits",
                    }
                )
                continue
            pct = min(scaled_wire_pct(admitted_pct, total_pct), per_wire_safe_pct)
            share = wire_share_usd(profit, pct, profit - routed)
            if not self._same_wallet(source_id, target_id):
                results.append(
                    {
                        "target_id": target_id,
                        "pct": pct,
                        "share": float(share),
                        "applied": False,
                        "reason": "target trades another wallet",
                    }
                )
                continue
            before = self._carries.carried(source_id, target_id)
            booked, after = wire_booking(before, share, self._min_wire)
            landed = self._land_booked(source_id, target_id, booked, ref)
            if not landed.get("applied"):
                results.append(
                    {
                        "target_id": target_id,
                        "pct": pct,
                        "share": float(share),
                        "applied": False,
                        "reason": landed.get("reason", "target refused the share"),
                    }
                )
                continue
            if booked > 0:
                self._book(source_id, target_id, float(booked), pct, ref)
            self._carries.hold(source_id, target_id, after)
            routed += share
            logger.info(
                "paper wire: %s -> %s took $%.4f of a $%.4f Profit at %.2f%%; "
                "$%.4f booked and $%.4f carried on the wire",
                source_id,
                target_id,
                float(share),
                float(profit),
                pct,
                float(booked),
                float(after),
            )
            results.append(
                {
                    "target_id": target_id,
                    "pct": pct,
                    "share": float(share),
                    "booked": float(booked),
                    "carried": float(after),
                    "applied": True,
                    "placement": landed.get("placement", ""),
                    "result": landed,
                }
            )
        return results

    def _book(
        self, source_id: str, target_id: str, share: float, pct: float, ref: str
    ) -> None:
        """Move ``share`` onto the source ledger's ``wired_out`` and the target
        ledger's ``wired_in`` and append one ``PaperWireTransaction``."""
        source_ledger = self._ledgers.get(str(source_id))
        if source_ledger is not None:
            source_ledger.wired_out += float(share)
        target_ledger = self._ledgers.get(str(target_id))
        if target_ledger is not None:
            target_ledger.wired_in += float(share)
            held = float(target_ledger.provenance.get(str(source_id), 0.0))
            target_ledger.provenance[str(source_id)] = held + float(share)
        self._transactions.append(
            PaperWireTransaction(
                timestamp=int(time.time()),
                source_bot=str(source_id),
                target_bot=str(target_id),
                amount=float(share),
                wire_type=SALE_WIRE_TYPE,
                reason=f"sale_profit pct={pct} ref={ref}",
            )
        )

    @property
    def stats(self) -> dict:
        """The bot count, the transaction count, the total wired, the total
        profit and the total parked across every ``PaperWireLedger``."""
        return {
            "bots": len(self._ledgers),
            "transactions": len(self._transactions),
            "total_wired": sum(one.amount for one in self._transactions),
            "total_profit": sum(one.total_profit for one in self._ledgers.values()),
            "total_parked": sum(one.parked_usd for one in self._ledgers.values()),
        }


__all__ = [
    "SALE_WIRE_TYPE",
    "MIN_WIRE_USD",
    "SEED_SOURCE",
    "UNCAPPED_OUTFLOW_PCT",
    "PaperWireLedger",
    "PaperWireManager",
    "PaperWireTransaction",
    "apply_wire_income",
    "spread_over_fold_queue",
]
