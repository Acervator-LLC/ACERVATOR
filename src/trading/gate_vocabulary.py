"""gate_vocabulary.py -- the bot's gate labels, blocker map, light states and first-buy hold words.

Qt-free. The History table's gate cell
(``src/exchange/history_read_contract.py``) reads it.

The labels and the blocker prefixes are the ones ScrummingBot writes into
``_last_gate_state.{scrum,fold}_blockers``.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Optional

from .gate_chain import RULE_ONE

#: The words ``FIRST_BUY_HOLD_WORDS`` gives a first buy ``RULE_ONE`` holds on a green candle.
RULE_ONE_GREEN_WORDS = f"{RULE_ONE} holds a buy while the candle is green"

#: The line ``TickPhaseMixin._rule_one_holds`` writes once per new hold of a trade no chain decides.
RULE_ONE_HELD_FORMAT = (
    "{trade} HELD: {refusal}. Nothing is sent, and the next read decides again."
)

#: What a Manual Fire or Fold Tranche Fire press ``RULE_ONE`` holds says last.
RULE_ONE_PRESS_AGAIN = (
    "Nothing is sent, so press it again when the candle's colour allows the trade"
)

# Scrum and fold are asymmetric: the bot evaluates a different condition
# set on each side. 10 scrum labels, 8 fold labels, 18 lights per row.
_GATE_ORDER_SCRUM: tuple[str, ...] = (
    "TGT",  # delta<=0
    "INT",  # below_interval(delta% < scrumming_interval_pct)
    "BB",  # BB-below-upper-detect / scrum_ok=False
    "FIRE",  # target_fires=False (detect/fire state machine)
    "TA",  # TA-not-bullish
    "LS",  # landing-strip override, not a blocker
    "TRND",  # trend_hold(strength)
    "HTF",  # HTF-bullish
    "CB",  # circuit breaker
    "OTD",  # opposing-trade-distance hysteresis
)
_GATE_ORDER_FOLD: tuple[str, ...] = (
    "BB",  # BB-above-lower-detect
    "MID",  # fold_ok_midline=False
    "TA",  # TA-not-bearish
    "LS",  # landing-strip override
    "CEIL",  # position ceiling
    "HTF",  # HTF-bearish
    "CB",  # circuit breaker
    "OTD",  # opposing-trade-distance hysteresis
)

# LS is an override, not a pass/fail gate, and never appears in a blocker list.
_GATE_OVERRIDE = "LS"

# LS lights a bank only while that bank's TA label is neither blocked nor overridden.
_GATE_TA = "TA"

# One sentence of the module docstring above is overtaken. Quoted whole:
#   "The labels and the blocker prefixes are the ones ScrummingBot writes into
#   ``_last_gate_state.{scrum,fold}_blockers``."
# The prefixes also carry the ``Gate.name`` values ``ChainResult.blocked``
# reports, so a blocker named by either source resolves to the same label.
# Ordered most-specific-first; sorting breaks the prefix match.
_BLOCKER_PREFIXES: tuple[tuple[str, str], ...] = (
    # scrum -- specific before general
    ("target_fires", "FIRE"),
    ("below_interval", "INT"),
    ("BB-below-upper", "BB"),
    ("scrum_ok=False", "BB"),
    ("TA-conf-below-floor", "TA"),
    ("TA-not-bullish", "TA"),
    ("trend_hold", "TRND"),
    ("HTF-bullish", "HTF"),
    ("delta", "TGT"),
    # fold
    ("BB-above-lower", "BB"),
    ("fold_ok_midline", "MID"),
    ("TA-not-bearish", "TA"),
    ("position-ceiling", "CEIL"),
    ("HTF-bearish", "HTF"),
    # The exit TickPhaseMixin._first_buy_clears writes for a held fold.
    ("initial-entry", "TA"),
    # shared
    # ZoneTimingGate: the vote reads price going deeper into the zone.
    ("zone-timing", "TA"),
    ("zone_timing", "TA"),
    # BandPaceGate: the band moves past its normal pace at a touch.
    ("band-pace", "BB"),
    ("band_pace", "BB"),
    # CandleColourGate: RULE_ONE holds a side on the forming candle's colour.
    ("candle-colour", "TA"),
    ("candle_colour", "TA"),
    ("CB-soft-trip", "CB"),
    ("CB-hard", "CB"),
    ("OTD-hyst", "OTD"),
    # Gate.name in src/trading/gate_chain.py, as ChainResult.blocked names it.
    ("circuit_breaker_scrum", "CB"),
    ("circuit_breaker_fold", "CB"),
    ("smart_ceiling", "CEIL"),
    ("hysteresis_scrum", "OTD"),
    ("hysteresis_fold", "OTD"),
    ("interval", "INT"),
)

# The six light states and the colour each one paints. "override" is the LS
# light alone; "overridden" is a gate whose refusal an override replaced, and
# both paint the landing strip's cyan.
LIGHT_COLORS: dict[str, str] = {
    "override": "#22d3ee",
    "overridden": "#22d3ee",
    "not_evaluated": "#333340",
    "blocked": "#ff3366",
    "passed": "#00cc55",
    "not_the_blocker": "#c8901e",
}

LIGHT_LABEL_COLOR = "#9aa0b5"
BANK_MARKER_COLOR = "#6b7280"


def gate_for_blocker(blocker: str) -> str:
    """Map one blocker string to its gate label, or "" if unknown.

    An unknown blocker means the bot grew a condition the display does
    not represent. Callers surface it rather than discarding it. A
    ``refused_blocker`` maps to no label, whatever words its cause holds.
    """
    text = str(blocker or "")
    if blocker_refusal(text):
        return ""
    for prefix, gate in _BLOCKER_PREFIXES:
        if text.startswith(prefix):
            return gate
    # A few sites prepend context to the blocker text, so a
    # contains-check runs before the mapping gives up.
    low = text.lower()
    for prefix, gate in _BLOCKER_PREFIXES:
        if prefix.lower() in low:
            return gate
    return ""


def _labels_for(phrases: list) -> set[str]:
    """The set of gate labels the given refusal phrases name.

    ``gate_light_row`` reads it for a blocker list and for the refusals an
    override replaced.
    """
    hits: set[str] = set()
    for one in phrases or []:
        gate = gate_for_blocker(one)
        if gate:
            hits.add(gate)
    return hits


def unknown_blockers(blockers: list) -> list[str]:
    """Blocker phrases that map to no gate label."""
    return [str(b) for b in (blockers or []) if not gate_for_blocker(b)]


def gate_light_state(
    label: str,
    evaluated: bool,
    armed: bool,
    blocked: set,
    ls_active: bool,
    overridden: Optional[set] = None,
) -> str:
    """The state one light is in, a key of ``LIGHT_COLORS``.

    ``_GATE_OVERRIDE`` is decided ahead of ``evaluated``, and ``blocked``
    ahead of ``overridden``.
    """
    if label == _GATE_OVERRIDE:
        return "override" if ls_active else "not_evaluated"
    if not evaluated:
        return "not_evaluated"
    if label in blocked:
        return "blocked"
    if label in (overridden or ()):
        return "overridden"
    if armed:
        return "passed"
    return "not_the_blocker"


def gate_light_color(
    label: str,
    evaluated: bool,
    armed: bool,
    blocked: set,
    ls_active: bool,
    overridden: Optional[set] = None,
) -> str:
    """The "#rrggbb" one light paints."""
    return LIGHT_COLORS[
        gate_light_state(label, evaluated, armed, blocked, ls_active, overridden)
    ]


def gate_light_row(
    scrum_armed: bool,
    fold_armed: bool,
    scrum_blockers: Optional[list] = None,
    fold_blockers: Optional[list] = None,
    landing_strip_side: str = "",
    evaluated: bool = True,
    scrum_overridden: Optional[list] = None,
    fold_overridden: Optional[list] = None,
    scrum_not_run: Optional[list] = None,
    fold_not_run: Optional[list] = None,
) -> list[dict]:
    """The eighteen lights, in draw order: the scrum bank then the fold.

    ``scrum_overridden`` and ``fold_overridden`` carry each refusal an
    override replaced, and a gate ``scrum_not_run`` or ``fold_not_run`` names
    reads not evaluated.
    """
    scrum_blocked = _labels_for(scrum_blockers or [])
    fold_blocked = _labels_for(fold_blockers or [])
    scrum_replaced = _labels_for(scrum_overridden or [])
    fold_replaced = _labels_for(fold_overridden or [])
    scrum_ta_held = _GATE_TA in scrum_blocked | scrum_replaced
    fold_ta_held = _GATE_TA in fold_blocked | fold_replaced
    side = str(landing_strip_side or "").lower()
    out: list[dict] = []
    for bank, gates, armed, blocked, ls_active, replaced, unread in (
        (
            "S",
            _GATE_ORDER_SCRUM,
            bool(scrum_armed),
            scrum_blocked,
            side == "upper" and not scrum_ta_held,
            scrum_replaced,
            _labels_for(scrum_not_run or []),
        ),
        (
            "F",
            _GATE_ORDER_FOLD,
            bool(fold_armed),
            fold_blocked,
            side == "lower" and not fold_ta_held,
            fold_replaced,
            _labels_for(fold_not_run or []),
        ),
    ):
        for label in gates:
            state = gate_light_state(
                label,
                evaluated and label not in unread,
                armed,
                blocked,
                ls_active,
                replaced,
            )
            out.append(
                {
                    "bank": bank,
                    "label": label,
                    "state": state,
                    "color": LIGHT_COLORS[state],
                }
            )
    return out


SCRUM_BANK = "S"
FOLD_BANK = "F"

#: The exits ``TickPhaseMixin`` holds a bot's first buy at, one per hold.
FIRST_BUY_NO_PRICE = "initial-entry(no-price)"
FIRST_BUY_CONTRACT_CLOSING = "initial-entry(contract-closing)"
FIRST_BUY_NO_WEIGHTS = "initial-entry(no-weights)"
FIRST_BUY_SHORT_CANDLES = "initial-entry(short-candles)"
FIRST_BUY_CANDLES_UNREAD = "initial-entry(candles-unread)"
FIRST_BUY_BAND_UNREAD = "initial-entry(band-unread)"
FIRST_BUY_DISTANCE = "initial-entry(distance)"
FIRST_BUY_ZONE_TIMING = "initial-entry(zone-timing)"
FIRST_BUY_BAND_PACE = "initial-entry(band-pace)"
FIRST_BUY_GUARD_A = "initial-entry(guard-a)"
FIRST_BUY_GUARD_B = "initial-entry(guard-b)"
FIRST_BUY_POSITION_CEILING = "initial-entry(position-ceiling)"
FIRST_BUY_WALLET_UNREAD = "initial-entry(wallet-unread)"
FIRST_BUY_CLAIMS_UNREAD = "initial-entry(claims-unread)"
FIRST_BUY_OVER_ALLOCATION = "initial-entry(over-allocation)"
FIRST_BUY_WALLET_SHORT = "initial-entry(wallet-short)"
FIRST_BUY_CANDLE_GREEN = "initial-entry(candle-green)"

#: The fold blockers ``TickPhaseMixin._tick_fold_target_delta`` records when the armed fold chain sends no order.
FOLD_UNDER_INTERVAL = "below_interval(fold)"
FOLD_NO_DEFICIT = "fold-no-deficit"
FOLD_AT_CEILING = "position-ceiling(fold-taper)"
FOLD_HEDGE_SPENT = "hedge-budget-spent(fold)"
FOLD_BELOW_MINIMUM = "below-minimum(fold)"
FOLD_BUY_REFUSED = "fold-buy-refused"

#: The scrum blockers ``TickPhaseMixin._tick_execute_scrum`` records when the armed scrum chain sends no order.
SCRUM_BELOW_MINIMUM = "below-minimum(scrum)"
SCRUM_SALE_REFUSED = "scrum-sale-refused"

#: The labels ``refused_blocker`` puts in front of a refused trade's cause.
REFUSED_LABELS = (SCRUM_SALE_REFUSED, FOLD_BUY_REFUSED)

#: A refused trade's blocker: its bank's refusal label, then the cause in brackets.
REFUSED_BLOCKER_FORMAT = "{label}({cause})"


def refused_blocker(label: str, cause: Any) -> str:
    """``REFUSED_BLOCKER_FORMAT`` over ``label``, one of ``REFUSED_LABELS``, and ``cause``."""
    return REFUSED_BLOCKER_FORMAT.format(label=label, cause=cause)


def blocker_refusal(blocker: Any) -> str:
    """The cause a ``refused_blocker`` carries, empty for any other blocker."""
    text = str(blocker or "")
    for label in REFUSED_LABELS:
        opening = f"{label}("
        if text.startswith(opening) and text.endswith(")"):
            return text[len(opening) : -1]
    return ""


def blocker_key(blocker: Any) -> str:
    """``bare_gate_name`` of ``blocker``, or for a ``refused_blocker`` its label and the
    ``cause_key`` of its cause, so one cause read at two prices answers one key."""
    from .container.order_path import cause_key

    cause = blocker_refusal(blocker)
    if not cause:
        return bare_gate_name(blocker)
    return refused_blocker(str(blocker).split("(", 1)[0], cause_key(cause))


#: The seven words a gate blocker, a bot log line and the Fire tooltip name a holding open order by.
OPEN_ORDER_HOLD_FORMAT = "open order {order_id}: {side} {units} at ${price}"


def open_order_hold(order: Any) -> str:
    """``OPEN_ORDER_HOLD_FORMAT`` over an open-order record ``order``: its id, its side,
    its ``unfilled_units`` and its limit price."""
    from .container.press_outcome import count_text, unfilled_units

    held = order if isinstance(order, dict) else {}
    return OPEN_ORDER_HOLD_FORMAT.format(
        order_id=held.get("order_id", "?"),
        side=str(held.get("side") or "").upper() or "ORDER",
        units=count_text(unfilled_units(held)),
        price=count_text(held.get("price")),
    )


def open_order_holds(blockers: Any) -> list[str]:
    """Each blocker of ``blockers`` that ``open_order_hold`` wrote, in order."""
    opening = OPEN_ORDER_HOLD_FORMAT.split("{", 1)[0]
    return [str(one) for one in blockers or [] if str(one).startswith(opening)]


#: The words a bot's row and its Detail window name each first-buy hold by.
FIRST_BUY_HOLD_WORDS: dict[str, str] = {
    FIRST_BUY_NO_PRICE: "the ticker holds no price",
    FIRST_BUY_CONTRACT_CLOSING: "this contract closes for the bot",
    FIRST_BUY_NO_WEIGHTS: (
        "every TA weight is zero, so press Save on Live's TA Weights page"
    ),
    FIRST_BUY_SHORT_CANDLES: "too few candles for the vote",
    FIRST_BUY_CANDLES_UNREAD: "the candles could not be read",
    FIRST_BUY_BAND_UNREAD: "the Bollinger Band is not formed yet",
    FIRST_BUY_DISTANCE: "price is not inside BB Tolerance of the lower band",
    FIRST_BUY_ZONE_TIMING: "zone timing reads price going deeper",
    FIRST_BUY_BAND_PACE: "the lower band moves past its normal pace, a large candle",
    FIRST_BUY_GUARD_A: "the saved state holds units that no lot records",
    FIRST_BUY_GUARD_B: "the position is not empty",
    FIRST_BUY_POSITION_CEILING: "the buy would pass the Position Ceiling",
    FIRST_BUY_WALLET_UNREAD: "the wallet balance could not be read",
    FIRST_BUY_CLAIMS_UNREAD: "what the other bots claimed could not be read",
    FIRST_BUY_OVER_ALLOCATION: (
        "the bots on this exchange claim more than the wallet holds"
    ),
    FIRST_BUY_WALLET_SHORT: "the wallet cannot pay the Target Delta and its fee",
    FIRST_BUY_CANDLE_GREEN: RULE_ONE_GREEN_WORDS,
}


def first_buy_hold_words(tick_exit: Any) -> str:
    """``FIRST_BUY_HOLD_WORDS`` of ``tick_exit``, the exit itself where the table lacks it, empty for none."""
    named = str(tick_exit or "")
    return FIRST_BUY_HOLD_WORDS.get(named, named)


def bare_gate_name(blocker: Any) -> str:
    """A blocker phrase with the live figures it carries dropped.

    ``BB-below-upper-detect(bb_pos=0.39<0.88)`` answers
    ``BB-below-upper-detect``, so one gate refusing at two prices answers one name.
    """
    text = str(blocker)
    for mark in ("(", "="):
        cut = text.find(mark)
        if cut > 0:
            text = text[:cut]
    return text


@dataclass(frozen=True)
class LightReading:
    """One gate reading's ``gate_light_row`` lights, with ``armed``, ``blockers``,
    ``replaced`` and ``unmapped`` keyed by ``SCRUM_BANK`` and ``FOLD_BANK``."""

    lights: list
    armed: dict
    blockers: dict
    replaced: dict
    unmapped: dict


def light_reading(
    armed: dict,
    blockers: dict,
    replaced: dict,
    landing_strip_side: str = "",
    not_run: Optional[dict] = None,
) -> LightReading:
    """``gate_light_row`` over per-bank ``armed``, ``blockers`` and ``replaced``.

    A gate ``not_run`` names reads not evaluated, and each ``unknown_blockers``
    phrase is kept under ``unmapped`` by its ``bare_gate_name``.
    """
    unread = not_run or {}
    return LightReading(
        lights=gate_light_row(
            scrum_armed=bool(armed.get(SCRUM_BANK)),
            fold_armed=bool(armed.get(FOLD_BANK)),
            scrum_blockers=list(blockers.get(SCRUM_BANK) or []),
            fold_blockers=list(blockers.get(FOLD_BANK) or []),
            landing_strip_side=landing_strip_side,
            scrum_overridden=list(replaced.get(SCRUM_BANK) or []),
            fold_overridden=list(replaced.get(FOLD_BANK) or []),
            scrum_not_run=list(unread.get(SCRUM_BANK) or []),
            fold_not_run=list(unread.get(FOLD_BANK) or []),
        ),
        armed=dict(armed),
        blockers=dict(blockers),
        replaced=dict(replaced),
        unmapped={
            bank: [
                bare_gate_name(one)
                for one in unknown_blockers(blockers.get(bank) or [])
            ]
            for bank in (SCRUM_BANK, FOLD_BANK)
        },
    )


__all__ = [
    "BANK_MARKER_COLOR",
    "FIRST_BUY_BAND_UNREAD",
    "FIRST_BUY_CANDLES_UNREAD",
    "FIRST_BUY_CANDLE_GREEN",
    "FIRST_BUY_CLAIMS_UNREAD",
    "FIRST_BUY_CONTRACT_CLOSING",
    "FIRST_BUY_DISTANCE",
    "FIRST_BUY_GUARD_A",
    "FIRST_BUY_GUARD_B",
    "FIRST_BUY_HOLD_WORDS",
    "FIRST_BUY_NO_PRICE",
    "FIRST_BUY_NO_WEIGHTS",
    "FIRST_BUY_OVER_ALLOCATION",
    "FIRST_BUY_POSITION_CEILING",
    "FIRST_BUY_SHORT_CANDLES",
    "FIRST_BUY_WALLET_SHORT",
    "FIRST_BUY_WALLET_UNREAD",
    "FIRST_BUY_ZONE_TIMING",
    "FOLD_BANK",
    "LIGHT_COLORS",
    "LIGHT_LABEL_COLOR",
    "RULE_ONE_GREEN_WORDS",
    "RULE_ONE_HELD_FORMAT",
    "RULE_ONE_PRESS_AGAIN",
    "SCRUM_BANK",
    "LightReading",
    "bare_gate_name",
    "first_buy_hold_words",
    "gate_for_blocker",
    "gate_light_color",
    "gate_light_row",
    "gate_light_state",
    "light_reading",
    "unknown_blockers",
]
