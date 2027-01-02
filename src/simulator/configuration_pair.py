"""Two Back Test Configurations of one run: ``coin_units`` reads each one's units by coin, and ``pair_rows`` sets them side by side."""

from __future__ import annotations

import math
from dataclasses import asdict, dataclass
from typing import Any, Optional, Sequence

#: The name of a configuration nobody saved, where ``RunJob.configuration`` is empty.
SHOWN_NAME = "the bots on show"
#: The name the second configuration's workers hold their logs under, before the path's number.
SECOND_RUN_FORMAT = "{run_id}-second"
SIDE_HEAD_FORMAT = "{head}, {name}"
#: A configuration's name where both of a run hold one name.
PLACED_NAME_FORMAT = "{name} ({place})"
PLACES = ("first", "second")

#: ``PairRow.first_state`` and ``second_state`` where the units are a number.
HELD_STATE = ""
#: The state of a configuration that holds no bot of the coin.
NONE_STATE = "none"
#: The state of a configuration with a bot of the coin that did not end the path.
UNENDED_STATE = "not ended"

SAME_TEXT = "the same"
ONLY_FORMAT = "only {name} trades it"
UNCOMPARED_TEXT = "not compared"

PAIR_FORMAT = (
    "{head}: {first} and {second} run side by side. Both play the same {count} "
    "price path(s), drawn once from seed {seed}, each turning back at {turn} UTC "
    "with noise from {low:g} to {high:g} percent. The tab draws path {shown} of "
    "{first}. The price paths and noise that {second} was saved with are not used."
)
COIN_FORMAT = (
    "{head}: {currency} on {venue}, side by side over {count} price path(s): "
    "{first} ended with more units on {first_more}, {second} on {second_more}, "
    "both ended the same on {same}, and {uncompared} could not be compared. On "
    "path {shown}: {first} {first_units}, {second} {second_units}; {verdict}."
)
MORE_FORMAT = "{name} holds more by {by:.8g}"
SAME_VERDICT_TEXT = "both hold the same"
NO_COIN_FORMAT = "{head}: {first} and {second} hold no coin to set side by side."

PAIR_HEAD_FORMAT = (
    "\n## Side by side: {first} and {second}\n\n"
    "Both configurations played the same price paths, drawn once from seed "
    "{seed}. One reading gives the units each ended every path with.\n\n"
)
SECOND_HEAD_FORMAT = "\n## The second configuration: {name}\n\n- Funding: {funding}\n\n"
PAIR_COLUMNS_FORMAT = (
    "Path",
    "Exchange",
    "Coin",
    "Units, {first}",
    "Units, {second}",
    "Holds more",
    "By (units)",
)
#: The kind of the row ``user_back_test.log_row`` writes for each ``PairRow``.
PAIR_ROW = "side_by_side"
CONFIGURATION_KEY = "configuration"
SECOND_KEY = "side_by_side_with"


@dataclass(frozen=True)
class PairRow:
    """One coin on one path: the units each configuration ended with, which holds ``more`` and ``by`` how many."""

    path: int
    exchange_id: str
    currency: str
    first_units: Optional[float]
    second_units: Optional[float]
    first_state: str
    second_state: str
    more: str
    by: Optional[float]


def pair_of(job: Any) -> tuple:
    """``job`` alone, or ``job`` and its ``second`` where a run sets two configurations side by side."""
    second = getattr(job, "second", None)
    return (job,) if second is None else (job, second)


def side_name(job: Any) -> str:
    """``job.configuration``, or ``SHOWN_NAME`` where it is empty."""
    return str(job.configuration) or SHOWN_NAME


def pair_names(jobs: Sequence[Any]) -> list[str]:
    """``side_name`` of each of ``jobs``, each under ``PLACED_NAME_FORMAT`` where two hold one name."""
    names = [side_name(one) for one in jobs]
    if len(set(names)) == len(names):
        return names
    return [
        PLACED_NAME_FORMAT.format(name=name, place=place)
        for place, name in zip(PLACES, names)
    ]


def path_units(held: Sequence[Optional[float]]) -> Optional[float]:
    """The sum of ``held``, one bot's units each; None where any bot holds None."""
    if any(one is None for one in held):
        return None
    return math.fsum(float(one) for one in held if one is not None)


def coin_units(
    plans: Sequence[Any],
    currencies: dict[str, str],
    units: dict[str, dict[int, float]],
    numbers: Sequence[int],
) -> dict[tuple[str, str], dict[int, Optional[float]]]:
    """Each exchange and currency of ``plans`` with ``path_units`` of its bots' ``units`` on each of ``numbers``."""
    bots: dict[tuple[str, str], list[str]] = {}
    for one in plans:
        bot_id = str(one.span.bot_id)
        coin = (str(one.span.exchange_id), str(currencies.get(bot_id, "")))
        bots.setdefault(coin, []).append(bot_id)
    return {
        coin: {
            int(number): path_units(
                [units.get(bot_id, {}).get(int(number)) for bot_id in bot_ids]
            )
            for number in numbers
        }
        for coin, bot_ids in bots.items()
    }


def side_units(
    held: Optional[dict[int, Optional[float]]], number: int
) -> tuple[Optional[float], str]:
    """One configuration's units of a coin on path ``number`` and their state: ``NONE_STATE`` with no ``held``, ``UNENDED_STATE`` for None."""
    if held is None:
        return None, NONE_STATE
    units = held.get(int(number))
    if units is None:
        return None, UNENDED_STATE
    return float(units), HELD_STATE


def verdict(
    names: Sequence[str], first: tuple, second: tuple
) -> tuple[str, Optional[float]]:
    """Which of ``names`` holds more and by how many units, from each side's ``side_units``."""
    first_units, first_state = first
    second_units, second_state = second
    if first_units is not None and second_units is not None:
        if first_units > second_units:
            return names[0], first_units - second_units
        if second_units > first_units:
            return names[1], second_units - first_units
        return SAME_TEXT, 0.0
    if first_units is not None and second_state == NONE_STATE:
        return ONLY_FORMAT.format(name=names[0]), None
    if second_units is not None and first_state == NONE_STATE:
        return ONLY_FORMAT.format(name=names[1]), None
    return UNCOMPARED_TEXT, None


def pair_rows(
    names: Sequence[str],
    first: dict[tuple[str, str], dict[int, Optional[float]]],
    second: dict[tuple[str, str], dict[int, Optional[float]]],
    numbers: Sequence[int],
) -> list[PairRow]:
    """One ``PairRow`` for each of ``numbers`` and each coin of ``first`` or ``second``, both read through ``side_units``."""
    rows: list[PairRow] = []
    for number in numbers:
        for coin in sorted({*first, *second}):
            one = side_units(first.get(coin), number)
            other = side_units(second.get(coin), number)
            more, by = verdict(names, one, other)
            rows.append(
                PairRow(
                    path=int(number),
                    exchange_id=coin[0],
                    currency=coin[1],
                    first_units=one[0],
                    second_units=other[0],
                    first_state=one[1],
                    second_state=other[1],
                    more=more,
                    by=by,
                )
            )
    return rows


def units_text(units: Optional[float], state: str) -> str:
    """``units`` to eight figures, or ``state`` where there is none."""
    return state if units is None else f"{units:.8g}"


def verdict_text(row: PairRow) -> str:
    """``row``'s ``more`` and ``by`` as one phrase of a line."""
    if row.by is None:
        return row.more
    if row.more == SAME_TEXT:
        return SAME_VERDICT_TEXT
    return MORE_FORMAT.format(name=row.more, by=row.by)


def pair_line(head: str, names: Sequence[str], plan: Any, shown: int) -> str:
    """``PAIR_FORMAT`` of ``names`` on ``plan``'s one seed, turn and noise range."""
    from .tablet_check import iso_minute

    return PAIR_FORMAT.format(
        head=head,
        first=names[0],
        second=names[1],
        count=plan.setting.count,
        seed=plan.seed,
        turn=iso_minute(plan.turn_ms),
        low=plan.setting.low_pct,
        high=plan.setting.high_pct,
        shown=shown,
    )


def coin_lines(
    head: str, names: Sequence[str], rows: Sequence[PairRow], shown: int
) -> list[str]:
    """One ``COIN_FORMAT`` line for each coin of ``rows``, with path ``shown``'s units; ``NO_COIN_FORMAT`` with none."""
    by_coin: dict[tuple[str, str], list[PairRow]] = {}
    for row in rows:
        by_coin.setdefault((row.exchange_id, row.currency), []).append(row)
    if not by_coin:
        return [NO_COIN_FORMAT.format(head=head, first=names[0], second=names[1])]
    lines: list[str] = []
    for (venue, currency), held in sorted(by_coin.items()):
        drawn = next((row for row in held if row.path == shown), held[0])
        lines.append(
            COIN_FORMAT.format(
                head=head,
                currency=currency,
                venue=venue,
                count=len(held),
                first=names[0],
                second=names[1],
                first_more=sum(1 for row in held if row.more == names[0]),
                second_more=sum(1 for row in held if row.more == names[1]),
                same=sum(1 for row in held if row.more == SAME_TEXT),
                uncompared=sum(1 for row in held if row.by is None),
                shown=drawn.path,
                first_units=units_text(drawn.first_units, drawn.first_state),
                second_units=units_text(drawn.second_units, drawn.second_state),
                verdict=verdict_text(drawn),
            )
        )
    return lines


def pair_table(names: Sequence[str], rows: Sequence[PairRow]) -> list[list[str]]:
    """``PAIR_COLUMNS_FORMAT`` under ``names``, then one row of cells for each of ``rows``."""
    table = [
        [cell.format(first=names[0], second=names[1]) for cell in PAIR_COLUMNS_FORMAT]
    ]
    for row in rows:
        table.append(
            [
                str(row.path),
                row.exchange_id,
                row.currency,
                units_text(row.first_units, row.first_state),
                units_text(row.second_units, row.second_state),
                row.more,
                "" if row.by is None else f"{row.by:.8g}",
            ]
        )
    return table


def log_rows(names: Sequence[str], rows: Sequence[PairRow]) -> list[dict]:
    """Each of ``rows`` as the dict a ``PAIR_ROW`` log row holds, under ``names``."""
    return [{"first": names[0], "second": names[1], **asdict(row)} for row in rows]
