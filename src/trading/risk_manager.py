# Copyright (c) 2025 Anthony L. Brown (Ekthelius the Accumulator). All rights reserved.
"""``RiskManager`` raises a ``RiskAlert`` when a ``RiskRule`` breach begins, and logs when it clears."""

from __future__ import annotations

import logging
import time
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from enum import Enum
from typing import NamedTuple, Optional

logger = logging.getLogger("acervator.risk")


class RiskAction(Enum):
    WARN = "warn"


#: The only action ``RiskManager`` takes on an alert; it pauses and stops no bot.
ACTION_TAKEN = RiskAction.WARN

#: The severity every ``RiskAlert`` carries; no rule raises a critical alert.
ALERT_SEVERITY = "warning"

#: The rules that read the fall of total P/L from its peak.
DRAWDOWN_RULES = ("max_drawdown", "critical_drawdown")

#: The ``RiskAlert.subject`` of a rule that reads the whole portfolio.
PORTFOLIO = "portfolio"

#: Seconds of snapshots ``rapid_loss`` reads its fall of total P/L across.
RAPID_LOSS_WINDOW_S = 300


@dataclass
class RiskRule:
    """A single risk rule with its threshold."""

    name: str
    description: str
    enabled: bool = True
    threshold: float = 0.0

    def exceeded_by(self, reading: float) -> bool:
        """True only for a ``reading`` strictly above ``threshold``; ``evaluate``
        applies this one test to every rule.
        """
        return reading > self.threshold


class BreachReading(NamedTuple):
    """One rule's reading above its threshold for one ``subject`` in one ``evaluate`` sweep."""

    rule_name: str
    subject: str
    breach: str
    value: float

    @property
    def key(self) -> tuple[str, str]:
        """The ``(rule_name, subject)`` pair ``RiskManager._breaches`` is keyed by."""
        return (self.rule_name, self.subject)


@dataclass
class RiskAlert:
    """One breach that began: its ``rule_name``, its ``subject`` and its ``breach`` text."""

    timestamp: float
    rule_name: str
    subject: str
    breach: str
    value: float = 0.0

    @property
    def severity(self) -> str:
        """Return ``ALERT_SEVERITY`` for every ``RiskAlert``."""
        return ALERT_SEVERITY

    @property
    def is_drawdown(self) -> bool:
        """True for an alert of a rule in ``DRAWDOWN_RULES``."""
        return self.rule_name in DRAWDOWN_RULES

    @property
    def action_taken(self) -> RiskAction:
        """Return ``ACTION_TAKEN`` for every ``RiskAlert``."""
        return ACTION_TAKEN

    @property
    def message(self) -> str:
        """``breach`` and ``action_taken``, the text each alert reader prints."""
        return f"{self.breach} (action={self.action_taken.value})"


@dataclass
class PortfolioSnapshot:
    """One ``evaluate`` cycle's totals, with ``drawdown_pct`` against ``peak_pnl``."""

    timestamp: float
    total_pnl: float
    total_exposure: float  # USD: sum of target_balance over running bots only
    bot_count: int
    running_count: int
    peak_pnl: float
    drawdown_pct: float
    asset_exposures: dict = field(default_factory=dict)  # asset → USD exposure
    exchange_exposures: dict = field(default_factory=dict)  # exchange → USD exposure


# Every key is a sorted tuple; get_correlation looks up tuple(sorted([a, b])).
CRYPTO_CORRELATIONS = {
    ("ADA", "BTC"): 0.73,
    ("ADA", "DOT"): 0.71,
    ("ADA", "ETH"): 0.74,
    ("AVAX", "BTC"): 0.75,
    ("AVAX", "ETH"): 0.80,
    ("AVAX", "SOL"): 0.77,
    ("BTC", "DOT"): 0.72,
    ("BTC", "ETH"): 0.85,
    ("BTC", "LINK"): 0.70,
    ("BTC", "SOL"): 0.78,
    ("DOT", "ETH"): 0.76,
    ("DOT", "LINK"): 0.65,
    ("DOT", "SOL"): 0.68,
    ("ETH", "LINK"): 0.78,
    ("ETH", "SOL"): 0.82,
}


def get_correlation(asset_a: str, asset_b: str) -> float:
    """Return the ``CRYPTO_CORRELATIONS`` entry for a sorted, upper-cased asset pair.

    A pair absent from the table returns 0.3, which ``_find_correlated_groups``
    reads as uncorrelated.
    """
    if asset_a == asset_b:
        return 1.0
    key = tuple(sorted([asset_a.upper(), asset_b.upper()]))
    return CRYPTO_CORRELATIONS.get(key, 0.3)


class RiskManager:
    """``evaluate`` raises one ``RiskAlert`` per breach as it begins; no method here pauses or stops a bot."""

    DEFAULT_RULES = [
        RiskRule(
            name="max_drawdown",
            description="Maximum portfolio drawdown from peak P/L",
            threshold=10.0,
        ),
        RiskRule(
            name="critical_drawdown",
            description="Critical drawdown from peak P/L",
            threshold=25.0,
        ),
        RiskRule(
            name="per_bot_loss",
            description="Maximum USD loss per individual bot",
            threshold=50.0,
        ),
        RiskRule(
            name="asset_concentration",
            description="Maximum % of portfolio in a single asset",
            threshold=40.0,
        ),
        RiskRule(
            name="exchange_concentration",
            description="Maximum % of portfolio on a single exchange",
            threshold=60.0,
        ),
        RiskRule(
            name="correlated_exposure",
            description="Maximum combined exposure to correlated assets (r>=0.7)",
            threshold=50.0,
        ),
        RiskRule(
            name="rapid_loss",
            description="Loss exceeding threshold in 5-minute window (flash crash)",
            threshold=5.0,
        ),
    ]

    def __init__(self, bot_manager=None):
        self._bot_manager = bot_manager
        # replace() gives this instance its own RiskRule copies, which set_rule writes.
        self._rules: dict[str, RiskRule] = {
            r.name: replace(r) for r in self.DEFAULT_RULES
        }
        self._alerts: list[RiskAlert] = []
        self._snapshots: list[PortfolioSnapshot] = []
        self._peak_pnl: float = 0.0
        # Each standing breach, keyed by BreachReading.key, holds the RiskAlert that began it.
        self._breaches: dict[tuple[str, str], RiskAlert] = {}
        self._enabled: bool = True
        self._max_alerts = 1000
        self._max_snapshots = 8640

    @property
    def rules(self) -> dict[str, RiskRule]:
        return self._rules

    @property
    def alerts(self) -> list[RiskAlert]:
        return list(self._alerts)

    @property
    def snapshots(self) -> list[PortfolioSnapshot]:
        return list(self._snapshots)

    @property
    def enabled(self) -> bool:
        return self._enabled

    @enabled.setter
    def enabled(self, val: bool):
        self._enabled = val

    def set_rule(
        self,
        name: str,
        threshold: float = None,
        enabled: bool = None,
    ):
        """Set ``threshold`` or ``enabled`` on the named ``RiskRule``; a None argument stays unwritten and an unknown name only logs."""
        if name not in self._rules:
            logger.warning("Unknown risk rule: %s", name)
            return
        rule = self._rules[name]
        if threshold is not None:
            rule.threshold = threshold
        if enabled is not None:
            rule.enabled = enabled

    def evaluate(self, bot_manager=None) -> list[RiskAlert]:
        """Return a ``RiskAlert`` for each breach this sweep reads that ``_breaches`` does not hold."""
        if not self._enabled:
            return []

        bm = bot_manager or self._bot_manager
        if not bm:
            return []

        now = time.time()

        statuses = bm.list_bots()
        snapshot = self._build_snapshot(statuses, now)
        self._snapshots.append(snapshot)
        if len(self._snapshots) > self._max_snapshots:
            self._snapshots = self._snapshots[-self._max_snapshots :]

        if snapshot.total_pnl > self._peak_pnl:
            self._peak_pnl = snapshot.total_pnl

        readings = {
            reading.key: reading for reading in self._readings(snapshot, statuses, now)
        }
        for key in [key for key in self._breaches if key not in readings]:
            self._clear(key)
        return [
            self._begin(reading, now)
            for key, reading in readings.items()
            if key not in self._breaches
        ]

    def _readings(
        self, snapshot: PortfolioSnapshot, statuses: list[dict], now: float
    ) -> Iterator[BreachReading]:
        """Yield every enabled rule's ``BreachReading`` for one sweep's ``snapshot`` and ``statuses``."""
        yield from self._drawdown_readings(snapshot)
        yield from self._bot_loss_readings(statuses)
        yield from self._asset_readings(snapshot)
        yield from self._exchange_readings(snapshot)
        yield from self._correlated_readings(snapshot)
        yield from self._rapid_loss_readings(snapshot, now)

    def _enabled_rule(self, name: str) -> Optional[RiskRule]:
        """Return the ``RiskRule`` named ``name`` while it is enabled, else None."""
        rule = self._rules.get(name)
        return rule if rule and rule.enabled else None

    def _drawdown_readings(
        self, snapshot: PortfolioSnapshot
    ) -> Iterator[BreachReading]:
        """Yield each ``DRAWDOWN_RULES`` breach; ``drawdown_pct`` stays 0 until ``total_pnl`` was once above 0."""
        if self._peak_pnl <= 0 or snapshot.drawdown_pct <= 0:
            return
        for name in DRAWDOWN_RULES:
            rule = self._enabled_rule(name)
            if rule and rule.exceeded_by(snapshot.drawdown_pct):
                yield BreachReading(
                    name,
                    PORTFOLIO,
                    f"Portfolio drawdown {snapshot.drawdown_pct:.1f}% exceeds "
                    f"{rule.threshold:.1f}% threshold (peak ${self._peak_pnl:.2f}, "
                    f"current ${snapshot.total_pnl:.2f})",
                    snapshot.drawdown_pct,
                )

    def _bot_loss_readings(self, statuses: list[dict]) -> Iterator[BreachReading]:
        """Yield a ``per_bot_loss`` breach for each bot in ``statuses`` whose realised loss exceeds the threshold."""
        rule = self._enabled_rule("per_bot_loss")
        if rule is None:
            return
        for status in statuses:
            pnl = status.get("stats", {}).get("realised_pnl", 0)
            bid = status.get("bot_id", "")
            if rule.exceeded_by(-pnl):
                yield BreachReading(
                    rule.name,
                    bid,
                    f"Bot {bid[:8]} loss ${pnl:.2f} exceeds "
                    f"${rule.threshold:.2f} limit",
                    abs(pnl),
                )

    def _asset_readings(self, snapshot: PortfolioSnapshot) -> Iterator[BreachReading]:
        """Yield an ``asset_concentration`` breach for each asset whose share of ``total_exposure`` exceeds the threshold."""
        rule = self._enabled_rule("asset_concentration")
        if rule is None or snapshot.total_exposure <= 0:
            return
        for asset, exposure in snapshot.asset_exposures.items():
            pct = (exposure / snapshot.total_exposure) * 100
            if rule.exceeded_by(pct):
                yield BreachReading(
                    rule.name,
                    asset,
                    f"{asset} concentration {pct:.1f}% exceeds "
                    f"{rule.threshold:.0f}% limit (${exposure:.2f})",
                    pct,
                )

    def _exchange_readings(
        self, snapshot: PortfolioSnapshot
    ) -> Iterator[BreachReading]:
        """Yield an ``exchange_concentration`` breach for each exchange whose share of ``total_exposure`` exceeds the threshold."""
        rule = self._enabled_rule("exchange_concentration")
        if rule is None or snapshot.total_exposure <= 0:
            return
        for exch, exposure in snapshot.exchange_exposures.items():
            pct = (exposure / snapshot.total_exposure) * 100
            if rule.exceeded_by(pct):
                yield BreachReading(
                    rule.name,
                    exch,
                    f"{exch.capitalize()} concentration {pct:.1f}% exceeds "
                    f"{rule.threshold:.0f}% limit",
                    pct,
                )

    def _correlated_readings(
        self, snapshot: PortfolioSnapshot
    ) -> Iterator[BreachReading]:
        """Yield a ``correlated_exposure`` breach for each correlated pair whose combined share exceeds the threshold."""
        rule = self._enabled_rule("correlated_exposure")
        if rule is None or snapshot.total_exposure <= 0:
            return
        for group_assets, combined_pct in self._find_correlated_groups(
            snapshot.asset_exposures
        ):
            if rule.exceeded_by(combined_pct):
                names = "+".join(group_assets)
                yield BreachReading(
                    rule.name,
                    "+".join(sorted(group_assets)),
                    f"Correlated assets ({names}) combined exposure "
                    f"{combined_pct:.1f}% exceeds {rule.threshold:.0f}% limit",
                    combined_pct,
                )

    def _rapid_loss_readings(
        self, snapshot: PortfolioSnapshot, now: float
    ) -> Iterator[BreachReading]:
        """Yield a ``rapid_loss`` breach when total P/L fell past the threshold within ``RAPID_LOSS_WINDOW_S``."""
        rule = self._enabled_rule("rapid_loss")
        if rule is None or len(self._snapshots) < 2:
            return
        old_snaps = [
            s for s in self._snapshots if now - s.timestamp <= RAPID_LOSS_WINDOW_S
        ]
        # A portfolio whose oldest in-window total_pnl is <= 0 raises nothing.
        if not old_snaps or old_snaps[0].total_pnl <= 0:
            return
        loss_pct = (
            (old_snaps[0].total_pnl - snapshot.total_pnl) / old_snaps[0].total_pnl * 100
        )
        if rule.exceeded_by(loss_pct):
            yield BreachReading(
                rule.name,
                PORTFOLIO,
                f"Rapid loss {loss_pct:.1f}% in {RAPID_LOSS_WINDOW_S}s window — "
                f"possible flash crash",
                loss_pct,
            )

    def _build_snapshot(self, statuses: list[dict], now: float) -> PortfolioSnapshot:
        """Total ``PortfolioSnapshot`` fields over ``statuses``, one ``list_bots`` sweep.

        Only a bot whose state is ``running`` adds its ``target_balance`` to
        ``total_exposure``; every bot contributes to ``total_pnl``.
        """
        total_pnl = 0.0
        total_exposure = 0.0
        asset_exp: dict[str, float] = {}
        exchange_exp: dict[str, float] = {}
        running = 0

        for s in statuses:
            stats = s.get("stats", {})
            pnl = stats.get("realised_pnl", 0) + stats.get("unrealised_pnl", 0)
            total_pnl += pnl

            tb = s.get("target_balance", 0)
            if s.get("state") == "running":
                running += 1
                total_exposure += tb

                sym = s.get("symbol", "")
                asset = sym.split("/")[0] if "/" in sym else sym
                asset_exp[asset] = asset_exp.get(asset, 0) + tb

                exch = s.get("exchange", "")
                exchange_exp[exch] = exchange_exp.get(exch, 0) + tb

        drawdown = 0.0
        if self._peak_pnl > 0 and total_pnl < self._peak_pnl:
            drawdown = ((self._peak_pnl - total_pnl) / self._peak_pnl) * 100

        return PortfolioSnapshot(
            timestamp=now,
            total_pnl=total_pnl,
            total_exposure=total_exposure,
            bot_count=len(statuses),
            running_count=running,
            peak_pnl=self._peak_pnl,
            drawdown_pct=drawdown,
            asset_exposures=asset_exp,
            exchange_exposures=exchange_exp,
        )

    def _find_correlated_groups(self, asset_exposures: dict) -> list[tuple]:
        """Return ``([a, b], combined_pct)`` for each correlated asset pair.

        A pair is correlated at ``get_correlation`` 0.7 or above, and
        ``combined_pct`` is its share of ``asset_exposures``.
        """
        assets = list(asset_exposures.keys())
        total = sum(asset_exposures.values()) or 1
        results = []
        seen = set()

        for i, a in enumerate(assets):
            for j, b in enumerate(assets):
                if i >= j:
                    continue
                corr = get_correlation(a, b)
                if corr >= 0.7:
                    key = tuple(sorted([a, b]))
                    if key not in seen:
                        seen.add(key)
                        combined = (
                            (asset_exposures[a] + asset_exposures[b]) / total * 100
                        )
                        results.append(([a, b], combined))

        return results

    def _begin(self, reading: BreachReading, now: float) -> RiskAlert:
        """Hold ``reading`` in ``_breaches`` as a ``RiskAlert``, log it once, and return it."""
        alert = RiskAlert(
            timestamp=now,
            rule_name=reading.rule_name,
            subject=reading.subject,
            breach=reading.breach,
            value=reading.value,
        )
        self._breaches[reading.key] = alert
        self._alerts.append(alert)
        if len(self._alerts) > self._max_alerts:
            self._alerts = self._alerts[-self._max_alerts :]

        logger.warning("RISK ALERT [%s]: %s", alert.rule_name, alert.message)
        return alert

    def _clear(self, key: tuple[str, str]) -> None:
        """Drop ``key`` from ``_breaches`` and log the clear once."""
        alert = self._breaches.pop(key)
        logger.info(
            "RISK CLEARED [%s]: %s no longer exceeds the limit",
            alert.rule_name,
            alert.subject,
        )

    def get_status(self) -> dict:
        """Return the latest ``PortfolioSnapshot`` figures, the ``_breaches`` count and each ``RiskRule``."""
        latest = self._snapshots[-1] if self._snapshots else None

        return {
            "enabled": self._enabled,
            "total_pnl": latest.total_pnl if latest else 0,
            "total_exposure": latest.total_exposure if latest else 0,
            "drawdown_pct": latest.drawdown_pct if latest else 0,
            "peak_pnl": self._peak_pnl,
            "standing_breaches": len(self._breaches),
            "rules": {
                name: {
                    "enabled": r.enabled,
                    "threshold": r.threshold,
                    "action": ACTION_TAKEN.value,
                }
                for name, r in self._rules.items()
            },
        }
