"""The User Directed Back Test: ``run`` seats each saved record on the copy, starts its workers and writes its report."""

from __future__ import annotations

import json
import logging
import threading
import time
from dataclasses import asdict, dataclass
from functools import partial
from pathlib import Path
from typing import Any, Callable, Iterator, Optional, Sequence

logger = logging.getLogger("acervator.simulator.user_back_test")

#: The name of the run on the tab's lines.
RUN_TEXT = "User Directed Back Test"
HEAD_FORMAT = "{run} (run {run_id})"

START_FORMAT = (
    "{head}: {count} bot(s) run on the Simulator's copy of Live's bots over the "
    "Stone Tablets in {root}, from {start} to {end} UTC, with no History trade "
    "laid over the run; {funding}."
)
PROCEEDS_TEXT = (
    "each Scrumming bot opens holding its Target Balance in units and no cash, so "
    "each buy spends sale money, and each Extractor opens holding its pool"
)
TARGETS_FORMAT = (
    "each Scrumming bot opens holding its Target Balance in units and "
    "${budget:,.2f} in cash, the sum of the Target Balances, and each Extractor "
    "opens holding its pool"
)
WEIGHTS_FORMAT = (
    "{head}: each Scrumming bot votes at the Back Test's {names} TA Weights, "
    "{changed} of them away from the built-in figures; a bot's own weights stand "
    "over them."
)
JOINED_FORMAT = (
    "{head}: {bots} run in one worker on one venue account, as on Live: a Smart "
    "Wire joins them, or one is an Extractor whose base currency another holds."
)
FIGURES_FORMAT = (
    "{head}: {bot_id} ({symbol}) sold {sold:.8g} unit(s) and bought {bought:.8g}, "
    "a change of {change:+.8g}; its sales less its buys and fees moved "
    "{cash:+,.2f} of its quote currency, and it paid {fees:,.2f} in fees."
)
EXTRACTOR_FIGURES_FORMAT = (
    "{head}: {bot_id} ({symbol}), an Extractor, made {buys} buy(s) and {sales} "
    "sale(s) across its markets; its sales less its buys and fees moved "
    "{cash:+,.2f} of its base currency, and it paid {fees:,.2f} in fees."
)
REFUSALS_FORMAT = (
    "{head}: the Simulator's venue refused {count} order(s) of {bot_id}: {reasons}."
)
REFUSAL_FORMAT = "{count} time(s), {reason}"
STOPPED_FORMAT = (
    "{head}: stopped by the operator: {done} of {total} bot run(s) over the "
    "price paths reached their end; stopped before the end: {cut}; {unrun} did "
    "not start."
)
NONE_TEXT = "none"
SUMMARY_FORMAT = (
    "{head}: {ran} of {total} bot(s) ran; over {paths} price path(s) the copy "
    "made {sales} sale(s) and {buys} buy(s) in all."
)
#: The name a path's workers hold their logs under: the run's id, then the path's number.
PATH_RUN_FORMAT = "{run_id}-path{number}"
#: The number of the path whose fills, votes and figures the tab draws, and whose wires go back.
SHOWN_PATH = 1
PATHS_FORMAT = (
    "{head}: {count} price path(s); each plays the tablets forward to {turn} UTC "
    "and then backward, on a run clock that ends at {end} UTC; each candle's move "
    "is made larger or smaller by {low:g} to {high:g} percent, in the run's "
    "memory only; seed {seed}. The tab draws path {shown}."
)
PATH_HEAD_FORMAT = "{head}, path {number} of {count}"
SPREAD_FORMAT = (
    "{head}: {bot_id} ({symbol}) ended {paths} of {count} price path(s); its "
    "units of {currency} held at a path's end: lowest {lowest:.8g}, middle "
    "{middle:.8g}, highest {highest:.8g}; noise {low:g} to {high:g} percent; "
    "tablets from {start} to {turn} UTC, forward and then backward."
)
NO_SPREAD_FORMAT = (
    "{head}: {bot_id} ended none of {count} price path(s), so it has no lowest, "
    "middle or highest units; noise {low:g} to {high:g} percent; tablets from "
    "{start} to {turn} UTC, forward and then backward."
)
TABLETS_SAME_FORMAT = (
    "{head}: the {files} Stone Tablet file(s) this run read hold the same sha256 "
    "at its end as at its start."
)
TABLETS_CHANGED_FORMAT = (
    "{head}: {count} of the {files} Stone Tablet file(s) this run read hold "
    "another sha256 at its end than at its start: {names}. The run opens each "
    "tablet to read only."
)
WIRES_FORMAT = (
    "{head}: the run's {wires} Smart Wire(s) and {ledgers} wire ledger(s) go "
    "back to the Sim tab's fleet, with what each wire carried."
)
REPORT_LINE_FORMAT = "{head}: the report is {path}."
UNWRITTEN_FORMAT = "{head}: the report was not written to {path}."

NO_QUOTE_FORMAT = (
    "its base currency {base} quotes no Stone Tablet; the tablets hold markets "
    "quoted in {quotes}"
)
NO_MARKET_TABLET_FORMAT = (
    "no 5-minute Stone Tablet on {venue} in {root} holds a market it can trade"
)
NO_END_TEXT = "its worker sent back no end for it"
UNPRICED_FORMAT = (
    "a 5-minute Stone Tablet of {asset} on {venue} holds a price at or under "
    "zero, so no price path is made from it"
)

REPORT_NAME_FORMAT = "user_back_test-{run_id}.md"
REPORT_HEAD_FORMAT = (
    "# User Directed Back Test, run {run_id}\n\n"
    "- Written: {written} UTC\n"
    "- Stone Tablets: {root}\n"
    "- Funding: {funding}\n"
    "- Stopped by the operator: {stopped}\n"
    "- No History trade is laid over this run.\n"
    "- Price paths: {count}\n"
    "- Noise: each candle's move made larger or smaller by {low:g} to {high:g} "
    "percent, in the run's memory only\n"
    "- Seed: {seed}\n"
    "- Tablets played: forward from {start} UTC to {turn} UTC, then backward, on "
    "a run clock that ends at {end} UTC\n\n"
)
REPORT_COLUMNS = (
    "Path",
    "Bot",
    "Market",
    "Kind",
    "From (UTC)",
    "To (UTC)",
    "Sales",
    "Buys",
    "Units sold",
    "Units bought",
    "Units opened",
    "Units held",
    "Cash moved",
    "Fees",
    "Orders refused",
    "Note",
)
SPREAD_HEAD = "\n## Units held at a path's end, by bot\n\n"
SPREAD_COLUMNS = (
    "Bot",
    "Market",
    "Paths ended",
    "Lowest units",
    "Middle units",
    "Highest units",
)
YES_TEXT = "yes"
NO_TEXT = "no"

#: One row ``log_row`` writes: the run's id, the row's kind and its JSON.
ROW_LOG_FORMAT = "User Directed Back Test (run %s): %s %s"
RUN_ROW = "run"
BOT_ROW = "bot"
SPREAD_ROW = "spread"

#: The keys the copy's ``restore_smart_wires_from_state`` reads its wire rows and ledger rows under.
WIRES_STATE_KEY = "smart_wires"
LEDGERS_STATE_KEY = "smart_wire_ledgers"


@dataclass(frozen=True)
class UserBackTestRun:
    """One User Directed Back Test: its ``run_id``, the ``lines`` the tab draws, and the ``wires`` its workers sent back."""

    run_id: str
    lines: tuple = ()
    stopped: bool = False
    report: Any = None
    wires: Any = None


@dataclass(frozen=True)
class Planned:
    """One seated bot as ``run`` plans it: its ``SeatSpan``, whether it is an Extractor, its asset and its base currency."""

    span: Any
    extractor: bool
    asset: str
    base: str


@dataclass(frozen=True)
class TapeCost:
    """The ``seated`` bots' tablet ``files`` and ``candles``, each ``absent`` bot, and the count of ``extractors`` a Back Test reads."""

    seated: int
    files: int
    candles: int
    absent: tuple
    extractors: int


def extractor_mode() -> str:
    """The copy's ``BotMode.EXTRACTOR`` value, which a saved record's mode and ``BotEnd.mode`` hold."""
    from .clone.trading.container.config import BotMode

    return str(BotMode.EXTRACTOR.value)


@dataclass(frozen=True)
class SeatTerms:
    """What each seat of a run opens with: its ``cash_usd``, its ``budget_usd``, and the ``weights`` a Scrumming bot votes at."""

    cash_usd: Optional[float] = None
    budget_usd: float = 0.0
    weights: Optional[dict] = None


def seat_terms(funding: str, budget_usd: float, weights: Optional[dict]) -> SeatTerms:
    """The ``SeatTerms`` of ``funding``: no cash under ``FUNDED_BY_PROCEEDS``, else ``budget_usd``, with ``weights``."""
    from .run_process import FUNDED_BY_PROCEEDS

    cash_usd = 0.0 if funding == FUNDED_BY_PROCEEDS else None
    return SeatTerms(cash_usd=cash_usd, budget_usd=budget_usd, weights=weights)


def market_rows(
    entries: Sequence[Any], root: Path, exchange_id: str, path: Any, asset: str
) -> list:
    """``asset_rows`` of ``asset`` on ``exchange_id``, through ``price_paths.path_rows`` where ``path`` is set."""
    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
    from .price_paths import path_rows
    from .run_process import asset_rows

    rows = asset_rows(entries, root, exchange_id, asset)
    if path is None:
        return rows
    return path_rows(rows, path, exchange_id, asset, step_ms(NATIVE_TIMEFRAME))


def unread_reason(
    entries: Sequence[Any], root: Path, exchange_id: str, path: Any, asset: str
) -> str:
    """Why ``market_rows`` holds no row of ``asset``: ``UNPRICED_FORMAT`` where ``asset_rows`` reads some, else ``NO_COPY_TABLET_FORMAT``."""
    from .run_process import NO_COPY_TABLET_FORMAT, asset_rows

    if path is not None and asset_rows(entries, root, exchange_id, asset):
        return UNPRICED_FORMAT.format(asset=asset, venue=exchange_id)
    return NO_COPY_TABLET_FORMAT.format(asset=asset, venue=exchange_id, root=root)


def extractor_markets(entries: Sequence[Any], venue: str, base: str) -> list:
    """Each 5-minute tablet entry on ``venue`` of an asset other than ``base`` that holds a candle."""
    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME

    return [
        one
        for one in entries
        if one.exchange_id == venue
        and one.timeframe == NATIVE_TIMEFRAME
        and one.asset.upper() != base
        and int(one.first_ts_ms) > 0
    ]


def extractor_seat(
    bot_id: str, config: Any, entries: Sequence[Any], root: Path, path: Any = None
) -> tuple[Any, str]:
    """An Extractor ``config``'s ``Seat``, one ``Listing`` of ``market_rows`` for each 5-minute tablet asset on its exchange, else why it has none."""
    from .clone.trading.stone_tablets.catch_up import TABLET_QUOTES
    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
    from .clone.venue import Listing, Seat
    from .price_paths import path_end_ms

    base = str(config.base_currency or "").upper()
    venue = str(config.exchange_id)
    if base not in TABLET_QUOTES:
        reason = NO_QUOTE_FORMAT.format(base=base, quotes=", ".join(TABLET_QUOTES))
        return None, reason
    held = extractor_markets(entries, venue, base)
    if not held:
        return None, NO_MARKET_TABLET_FORMAT.format(venue=venue, root=root)
    assets = sorted({one.asset.upper() for one in held})
    step = step_ms(NATIVE_TIMEFRAME)
    open_ms = min(int(one.first_ts_ms) for one in held) + step
    close_ms = max(int(one.last_ts_ms) for one in held) + step
    if path is not None:
        close_ms = path_end_ms(open_ms, path.turn_ms, step)
    seat = Seat(
        bot_id=bot_id,
        config=config,
        rows=[],
        open_ms=open_ms,
        close_ms=close_ms,
        listings=tuple(
            Listing(
                f"{asset}/{base}",
                partial(market_rows, entries, root, venue, path, asset),
            )
            for asset in assets
        ),
    )
    return seat, ""


def each_seat(
    records: Sequence[Any], root: Path, terms: SeatTerms, path: Any = None
) -> Iterator[tuple[str, Any, str]]:
    """Each of ``records``' bot id with its ``Seat`` on ``terms`` over ``market_rows`` of ``path``, no fill laid over, or None and why."""
    from .clone.trading.container.config import BotMode
    from .clone.trading.stone_tablets.storage import read_manifest
    from .clone.venue import Seat
    from .run_process import NO_SETTINGS_TEXT, seat_config, seat_kwargs

    entries = read_manifest(root)
    for record in records:
        bot_id, config = seat_config(record)
        if config is None:
            yield bot_id, None, NO_SETTINGS_TEXT
            continue
        if config.mode is BotMode.EXTRACTOR:
            seat, reason = extractor_seat(bot_id, config, entries, root, path)
            yield bot_id, seat, reason
            continue
        asset = str(config.target_asset).upper()
        rows = market_rows(entries, root, config.exchange_id, path, asset)
        if not rows:
            reason = unread_reason(entries, root, config.exchange_id, path, asset)
            yield bot_id, None, reason
            continue
        kwargs = seat_kwargs(record, bot_id, config)
        if terms.weights:
            kwargs = {**kwargs, WEIGHTS_KEYWORD: dict(terms.weights)}
        yield bot_id, Seat(
            bot_id=bot_id,
            config=config,
            rows=rows,
            kwargs=kwargs,
            budget_usd=terms.budget_usd,
            cash_usd=terms.cash_usd,
        ), ""


def free_seats(
    records: Sequence[Any], root: Path, terms: SeatTerms, path: Any = None
) -> tuple[list, dict[str, str]]:
    """Each ``Seat`` of ``each_seat`` over ``records`` on ``terms`` and ``path``, and why each bot with none does not run."""
    seats: list = []
    unseated: dict[str, str] = {}
    for bot_id, seat, reason in each_seat(records, root, terms, path):
        if seat is None:
            unseated[bot_id] = reason
        else:
            seats.append(seat)
    return seats, unseated


#: The copy's ``ScrummingBot`` keyword that takes ``SeatTerms.weights``.
WEIGHTS_KEYWORD = "ta_weights"


def planned(records: Sequence[Any], root: Path) -> tuple[list[Planned], dict[str, str]]:
    """One ``Planned`` for each of ``records`` that ``each_seat`` seats, without its rows, and why each other bot does not run."""
    from .clone.trading.container.config import BotMode
    from .run_process import SeatSpan

    plans: list[Planned] = []
    unseated: dict[str, str] = {}
    for bot_id, seat, reason in each_seat(records, root, SeatTerms()):
        if seat is None:
            unseated[bot_id] = reason
            continue
        config = seat.config
        span = SeatSpan(
            bot_id=seat.bot_id,
            exchange_id=str(config.exchange_id),
            symbol=str(config.symbol),
            asset_class=str(config.asset_class),
            first_ms=seat.start_ms,
            start_ms=seat.start_ms,
            end_ms=seat.end_ms,
            target_usd=float(config.target_balance or 0.0),
        )
        plans.append(
            Planned(
                span=span,
                extractor=config.mode is BotMode.EXTRACTOR,
                asset=str(config.target_asset).upper(),
                base=str(config.base_currency or "").upper(),
            )
        )
    return plans, unseated


def worker_groups(plans: Sequence[Planned], wires: Any) -> list[list[str]]:
    """``plans``' bot ids by worker: bots a wire joins, and an Extractor with each bot holding its base currency."""
    group_of = {one.span.bot_id: one.span.bot_id for one in plans}

    def head(bot_id: str) -> str:
        while group_of[bot_id] != bot_id:
            bot_id = group_of[bot_id]
        return bot_id

    pairs = [
        (str(row.get("source_id") or ""), str(row.get("target_id") or ""))
        for row in getattr(wires, "wires", ())
    ]
    for one in plans:
        pairs.extend(
            (one.span.bot_id, other.span.bot_id)
            for other in plans
            if one.extractor
            and not other.extractor
            and other.asset == one.base
            and other.span.exchange_id == one.span.exchange_id
        )
    for first, second in pairs:
        if first in group_of and second in group_of:
            group_of[head(second)] = head(first)
    groups: dict[str, list[str]] = {}
    for one in plans:
        groups.setdefault(head(one.span.bot_id), []).append(one.span.bot_id)
    return list(groups.values())


def group_wires(wires: Any, group: Sequence[str]) -> Any:
    """The ``WireRows`` of ``wires`` that name a bot of ``group``; None where ``group`` holds one bot."""
    from .run_process import WireRows

    if len(group) < 2:
        return None
    sent = wires if wires is not None else WireRows()
    return WireRows(
        wires=tuple(
            row
            for row in sent.wires
            if row.get("source_id") in group or row.get("target_id") in group
        ),
        ledgers=tuple(row for row in sent.ledgers if row.get("bot_id") in group),
    )


def merged_wires(sent: Any, returned: Sequence[Any]) -> Any:
    """``sent`` with each wire and ledger row of ``returned`` laid over the row it names; None for no ``sent``."""
    from .run_process import WireRows

    if sent is None:
        return None
    wires = {(row.get("source_id"), row.get("target_id")): row for row in sent.wires}
    ledgers = {row.get("bot_id"): row for row in sent.ledgers}
    for rows in returned:
        for row in getattr(rows, "wires", ()):
            pair = (row.get("source_id"), row.get("target_id"))
            wires[pair] = {**wires.get(pair, {}), **row}
        for row in getattr(rows, "ledgers", ()):
            bot_id = row.get("bot_id")
            ledgers[bot_id] = {**ledgers.get(bot_id, {}), **row}
    return WireRows(wires=tuple(wires.values()), ledgers=tuple(ledgers.values()))


def join_bots(bots: Sequence[Any], wires: Any) -> Any:
    """Register ``bots`` with the copy's ``BotManager``, restore ``wires`` through it, and answer the manager."""
    from .clone.core.event_bus import get_event_bus
    from .clone.trading.bot_container import BotManager

    manager = BotManager(bus=get_event_bus())
    for bot in bots:
        manager.register(bot)
    manager.restore_smart_wires_from_state(
        {
            WIRES_STATE_KEY: [dict(row) for row in getattr(wires, "wires", ())],
            LEDGERS_STATE_KEY: [dict(row) for row in getattr(wires, "ledgers", ())],
        }
    )
    return manager


def joined_wires(manager: Any) -> Any:
    """The ``WireRows`` the copy's ``manager`` exports, after ``detach_bus``; None where ``manager`` is None."""
    from .run_process import WireRows

    if manager is None:
        return None
    held = manager.smart_wire_manager
    manager.detach_bus()
    return WireRows(
        wires=tuple(held.export_wires()), ledgers=tuple(held.export_ledgers())
    )


def tape_cost(bots: Sequence[Any], entries: Sequence[Any]) -> TapeCost:
    """The ``TapeCost`` of ``bots`` over ``entries``, each Scrumming bot by its own asset's 5-minute tablets."""
    from .tablet_check import native_entries

    seated = 0
    absent: list[str] = []
    read: dict[str, int] = {}
    scrumming = [bot for bot in bots if bot.mode != extractor_mode()]
    for bot in scrumming:
        held = native_entries(entries, bot.exchange_id, str(bot.asset).upper())
        if not held:
            absent.append(str(bot.bot_id))
            continue
        seated += 1
        read.update({str(one.file): int(one.candle_count) for one in held})
    return TapeCost(
        seated=seated,
        files=len(read),
        candles=sum(read.values()),
        absent=tuple(absent),
        extractors=len(bots) - len(scrumming),
    )


def funding_text(funding: str, budget_usd: float) -> str:
    """``PROCEEDS_TEXT`` under ``FUNDED_BY_PROCEEDS``, else ``TARGETS_FORMAT`` of ``budget_usd``."""
    from .run_process import FUNDED_BY_PROCEEDS

    if funding == FUNDED_BY_PROCEEDS:
        return PROCEEDS_TEXT
    return TARGETS_FORMAT.format(budget=budget_usd)


def refusal_count(end: Any) -> int:
    """How many orders the venue refused of the bot ``end`` names."""
    return sum(int(count) for _reason, count in end.refusals)


def bot_lines(head: str, end: Any) -> list[str]:
    """One bot's end lines: its ``end_line``, its figures line, and a refusals line where ``end.refusals`` holds one."""
    lines = [end.end_line] if end.end_line else []
    if end.mode == extractor_mode():
        lines.append(
            EXTRACTOR_FIGURES_FORMAT.format(
                head=head,
                bot_id=end.bot_id,
                symbol=end.symbol,
                buys=end.buys,
                sales=end.sales,
                cash=end.cash_moved,
                fees=end.fees,
            )
        )
    else:
        lines.append(
            FIGURES_FORMAT.format(
                head=head,
                bot_id=end.bot_id,
                symbol=end.symbol,
                sold=end.units_sold,
                bought=end.units_bought,
                change=end.units_bought - end.units_sold,
                cash=end.cash_moved,
                fees=end.fees,
            )
        )
    if end.refusals:
        reasons = "; ".join(
            REFUSAL_FORMAT.format(count=count, reason=reason)
            for reason, count in end.refusals
        )
        lines.append(
            REFUSALS_FORMAT.format(
                head=head,
                count=refusal_count(end),
                bot_id=end.bot_id,
                reasons=reasons,
            )
        )
    return lines


def named(bot_ids: Sequence[str]) -> str:
    """``bot_ids`` joined by commas, ``NONE_TEXT`` where there is none."""
    return ", ".join(bot_ids) if bot_ids else NONE_TEXT


def path_named(end: Any) -> str:
    """``end.bot_id`` under ``bot_workers.PATH_NAME_FORMAT`` with ``end.path``; the bot id alone for path 0."""
    from .bot_workers import PATH_NAME_FORMAT

    if not end.path:
        return str(end.bot_id)
    return PATH_NAME_FORMAT.format(bot_id=end.bot_id, number=end.path)


def reached_end(end: Any, spans: dict[str, Any]) -> bool:
    """True where ``end`` holds no ``reason`` and its ``reached_ms`` is at or past its bot's span end."""
    span = spans.get(end.bot_id)
    return not end.reason and span is not None and end.reached_ms >= span.end_ms


def stopped_line(head: str, ends: Sequence[Any], spans: dict[str, Any]) -> str:
    """``STOPPED_FORMAT`` of ``ends``: the count that ``reached_end``, each one cut short, and the count with a ``reason``."""
    ran = [one for one in ends if not one.reason]
    cut = [path_named(one) for one in ran if not reached_end(one, spans)]
    return STOPPED_FORMAT.format(
        head=head,
        done=len(ran) - len(cut),
        total=len(ends),
        cut=named(cut),
        unrun=len(ends) - len(ran),
    )


@dataclass(frozen=True)
class PathPlan:
    """A run's price paths as ``run`` plans them: the user's ``setting``, the ``seed``, and the tablets' ``start_ms``, ``turn_ms`` and ``end_ms``."""

    setting: Any
    seed: int
    start_ms: int = 0
    turn_ms: int = 0
    end_ms: int = 0


def path_plan(setting: Any, run_id: str, plans: Sequence[Planned]) -> PathPlan:
    """The ``PathPlan`` of ``setting`` over ``plans``: the earliest start, the latest close as the turn, and ``path_end_ms``."""
    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
    from .price_paths import path_end_ms, run_seed

    seed = run_seed(run_id)
    if not plans:
        return PathPlan(setting, seed)
    start_ms = min(int(one.span.start_ms) for one in plans)
    turn_ms = max(int(one.span.end_ms) for one in plans)
    end_ms = path_end_ms(start_ms, turn_ms, step_ms(NATIVE_TIMEFRAME))
    return PathPlan(setting, seed, start_ms, turn_ms, end_ms)


def played(plans: Sequence[Planned], plan: PathPlan) -> list[Planned]:
    """``plans`` with each span's ``end_ms`` at ``path_end_ms`` of its start and ``plan.turn_ms``."""
    from dataclasses import replace

    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
    from .price_paths import path_end_ms

    step = step_ms(NATIVE_TIMEFRAME)
    return [
        replace(
            one,
            span=replace(
                one.span, end_ms=path_end_ms(one.span.start_ms, plan.turn_ms, step)
            ),
        )
        for one in plans
    ]


def tablet_names(plans: Sequence[Planned], entries: Sequence[Any]) -> set[str]:
    """The file of each 5-minute tablet ``plans`` read: a Scrumming bot's own asset, an Extractor's ``extractor_markets``."""
    from .tablet_check import native_entries

    names: set[str] = set()
    for one in plans:
        venue = one.span.exchange_id
        held = (
            extractor_markets(entries, venue, one.base)
            if one.extractor
            else native_entries(entries, venue, one.asset)
        )
        names.update(str(entry.file) for entry in held)
    return names


def tablets_line(head: str, before: dict[str, str], after: dict[str, str]) -> str:
    """``TABLETS_SAME_FORMAT`` where ``price_paths.changed_files`` names none, else ``TABLETS_CHANGED_FORMAT``."""
    from .price_paths import changed_files

    changed = changed_files(before, after)
    if not changed:
        return TABLETS_SAME_FORMAT.format(head=head, files=len(before))
    return TABLETS_CHANGED_FORMAT.format(
        head=head, count=len(changed), files=len(before), names=", ".join(changed)
    )


def run_spreads(
    plans: Sequence[Planned], ends: Sequence[Any], spans: dict[str, Any]
) -> dict[str, Any]:
    """Each of ``plans``' bot id with ``price_paths.spread`` of its ``units_held`` over the ``ends`` that ``reached_end``."""
    from .price_paths import spread

    units: dict[str, list[float]] = {one.span.bot_id: [] for one in plans}
    for end in ends:
        if reached_end(end, spans):
            units[end.bot_id].append(float(end.units_held))
    return {
        one.span.bot_id: spread(
            one.span.bot_id, one.span.symbol, units[one.span.bot_id]
        )
        for one in plans
    }


def spread_lines(
    head: str,
    plan: PathPlan,
    bot_ids: Sequence[str],
    spreads: dict[str, Any],
    currencies: dict[str, str],
) -> list[str]:
    """One line for each of ``bot_ids``: ``SPREAD_FORMAT`` of its ``Spread``, ``NO_SPREAD_FORMAT`` with none."""
    from .tablet_check import iso_minute

    named_run = {
        "head": head,
        "count": plan.setting.count,
        "low": plan.setting.low_pct,
        "high": plan.setting.high_pct,
        "start": iso_minute(plan.start_ms),
        "turn": iso_minute(plan.turn_ms),
    }
    lines: list[str] = []
    for bot_id in bot_ids:
        held = spreads.get(bot_id)
        if held is None:
            lines.append(NO_SPREAD_FORMAT.format(bot_id=bot_id, **named_run))
            continue
        lines.append(
            SPREAD_FORMAT.format(
                bot_id=bot_id,
                symbol=held.symbol,
                paths=held.paths,
                currency=currencies.get(bot_id, ""),
                lowest=held.lowest,
                middle=held.middle,
                highest=held.highest,
                **named_run,
            )
        )
    return lines


def table_cell(text: object) -> str:
    """``text`` with each ``|`` that would end a table cell turned into ``/``."""
    return str(text).replace("|", "/")


def table_text(rows: Sequence[Sequence[object]]) -> str:
    """``rows`` as a markdown table, the first row its head, each cell through ``table_cell``."""
    head, *body = rows
    lines = [head, ["---"] * len(head), *body]
    return "\n".join(
        "| " + " | ".join(table_cell(cell) for cell in row) + " |" for row in lines
    )


def spread_rows(bot_ids: Sequence[str], spreads: dict[str, Any]) -> list[list[str]]:
    """``SPREAD_COLUMNS``, then one row for each of ``bot_ids``, empty figures where it holds no ``Spread``."""
    rows: list[list[str]] = [list(SPREAD_COLUMNS)]
    for bot_id in bot_ids:
        held = spreads.get(bot_id)
        if held is None:
            rows.append([bot_id, "", "0", "", "", ""])
            continue
        rows.append(
            [
                bot_id,
                held.symbol,
                str(held.paths),
                f"{held.lowest:.8g}",
                f"{held.middle:.8g}",
                f"{held.highest:.8g}",
            ]
        )
    return rows


def report_row(end: Any) -> list[str]:
    """One bot's cells under ``REPORT_COLUMNS``, its ``reason`` as the note."""
    from .tablet_check import iso_minute

    return [
        str(end.path),
        end.bot_id,
        end.symbol,
        end.mode,
        iso_minute(end.start_ms) if end.start_ms else "",
        iso_minute(end.reached_ms) if end.reached_ms else "",
        str(end.sales),
        str(end.buys),
        f"{end.units_sold:.8g}",
        f"{end.units_bought:.8g}",
        f"{end.units_opened:.8g}",
        f"{end.units_held:.8g}",
        f"{end.cash_moved:+.2f}",
        f"{end.fees:.2f}",
        str(refusal_count(end)),
        end.reason,
    ]


@dataclass(frozen=True)
class ReportNotes:
    """What ``report_text`` heads a report with: the run's id, its tablets' ``root``, its ``funding`` text, ``stopped`` and ``written_ms``."""

    run_id: str
    root: Path
    funding: str
    stopped: bool
    written_ms: int


def report_text(
    notes: ReportNotes,
    plan: PathPlan,
    ends: Sequence[Any],
    spread_table: Sequence[Sequence[object]],
) -> str:
    """The run's report: ``REPORT_HEAD_FORMAT``, one ``report_row`` for each of ``ends``, then ``spread_table`` under ``SPREAD_HEAD``."""
    from .tablet_check import iso_minute

    head = REPORT_HEAD_FORMAT.format(
        run_id=notes.run_id,
        written=iso_minute(notes.written_ms),
        root=notes.root,
        funding=notes.funding,
        stopped=YES_TEXT if notes.stopped else NO_TEXT,
        count=plan.setting.count,
        low=plan.setting.low_pct,
        high=plan.setting.high_pct,
        seed=plan.seed,
        start=iso_minute(plan.start_ms),
        turn=iso_minute(plan.turn_ms),
        end=iso_minute(plan.end_ms),
    )
    rows = [list(REPORT_COLUMNS), *(report_row(end) for end in ends)]
    return (
        head + table_text(rows) + "\n" + SPREAD_HEAD + table_text(spread_table) + "\n"
    )


def report_place(run_id: str) -> str:
    """The report's place in the Simulator's logs: ``REPORT_NAME_FORMAT`` in the ``simulator`` folder."""
    from .sim_bus import SIMULATOR_DIR, safe_name

    return f"{SIMULATOR_DIR}/{REPORT_NAME_FORMAT.format(run_id=safe_name(run_id))}"


def write_report(writer: Any, head: str, run_id: str, text: str) -> str:
    """Write ``text`` whole through ``writer`` at ``report_place``; answer the line naming its file, or that it was not written."""
    from .bot_workers import WHOLE

    place = report_place(run_id)
    path = Path(writer.root) / place
    data = text.encode("utf-8")
    writer.write(WHOLE, place, data)
    if path.is_file() and path.read_bytes() == data:
        return REPORT_LINE_FORMAT.format(head=head, path=path)
    return UNWRITTEN_FORMAT.format(head=head, path=path)


def log_row(run_id: str, kind: str, row: dict) -> None:
    """Write ``row`` as one ``ROW_LOG_FORMAT`` line of ``kind`` to ``logger``."""
    logger.info(ROW_LOG_FORMAT, run_id, kind, json.dumps(row, default=str))


def worker_jobs(
    job: Any,
    plans: Sequence[Planned],
    groups: Sequence[Sequence[str]],
    run_id: str,
    root: Path,
    paths: Sequence[Any],
) -> list:
    """One ``BackTestJob`` for each of ``paths`` and ``groups``, by path and then the longest span first, each seat's budget the sum of ``plans``' Target Balances."""
    from .bot_workers import BackTestJob
    from .run_process import spans_budget_usd, tape_start_s
    from .validation import record_market

    records = {record_market(record)[0]: record for record in job.records}
    spans = {one.span.bot_id: one.span for one in plans}
    budget_usd = spans_budget_usd(list(spans.values()))
    start_s = tape_start_s(job)
    jobs = [
        BackTestJob(
            run_name=PATH_RUN_FORMAT.format(run_id=run_id, number=path.number),
            records=tuple(records[bot_id] for bot_id in group),
            tablet_root=str(root),
            start_s=start_s,
            funding=str(job.funding),
            budget_usd=budget_usd,
            stats_every_s=float(job.stats_every_s),
            wires=group_wires(job.wires, group),
            weights=job.weights,
            path=path,
            shown=path.number == SHOWN_PATH,
        )
        for path in paths
        for group in groups
    ]

    def order(one: Any) -> tuple[int, int]:
        longest = max(
            int(spans[bot_id].end_ms - spans[bot_id].start_ms) for bot_id in one.bot_ids
        )
        return one.path_number, -longest

    return sorted(jobs, key=order)


def job_ends(jobs: Sequence[Any], found: dict[str, Any], spans: dict[str, Any]) -> list:
    """One ``BotEnd`` for each bot of ``jobs``: the one in ``found``, else one naming why its worker sent none."""
    from .bot_workers import BackTestResult, BotEnd
    from .run_process import UNLAUNCHED_TEXT

    ends: list = []
    for one in jobs:
        outcome = found.get(one.key, UNLAUNCHED_TEXT)
        result = isinstance(outcome, BackTestResult)
        sent = {end.bot_id: end for end in outcome.bots} if result else {}
        reason = NO_END_TEXT if result else str(outcome)
        for bot_id in one.bot_ids:
            ends.append(
                sent.get(bot_id)
                or BotEnd(
                    bot_id=bot_id,
                    symbol=spans[bot_id].symbol,
                    reason=reason,
                    path=one.path_number,
                )
            )
    return ends


class ShownRelay:
    """Passes each worker message to ``send``; with ``hold``, keeps each stopped ``STATS`` until ``release``."""

    def __init__(self, send: Callable[..., None], hold: bool) -> None:
        from .clone.trading.container.config import BotState

        self._send = send
        self._hold = hold
        self._stopped = str(BotState.STOPPED.value)
        self._held: list[tuple] = []

    def __call__(self, kind: str, *args: Any) -> None:
        """Send ``kind`` and ``args``, or hold a ``STATS`` whose ``state`` reads stopped."""
        from .run_process import STATS

        stopped = kind == STATS and args and args[0].state == self._stopped
        if self._hold and stopped:
            self._held.append(args)
            return
        self._send(kind, *args)

    def release(self) -> None:
        """Send each held ``STATS``, in the order the workers sent them."""
        from .run_process import STATS

        held, self._held = self._held, []
        for args in held:
            self._send(STATS, *args)


def end_lines(head: str, count: int, end: Any, stopped: bool) -> list[tuple[str, str]]:
    """The tab's lines of ``end`` with their levels: its reason, else ``bot_lines`` for a path the tab draws."""
    from .run_process import COPY_UNFINISHED_FORMAT, LINE_LEVEL, WARNING_LEVEL

    drawn = end.path in (0, SHOWN_PATH)
    if end.reason:
        if stopped and not drawn:
            return []
        text = COPY_UNFINISHED_FORMAT.format(
            bot_id=path_named(end), symbol=end.symbol, reason=end.reason
        )
        return [(text, WARNING_LEVEL)]
    if not drawn:
        return []
    path_head = PATH_HEAD_FORMAT.format(head=head, number=end.path, count=count)
    return [(text, LINE_LEVEL) for text in bot_lines(path_head, end)]


def run_paths_on_workers(
    job: Any,
    opened: Sequence[Planned],
    plan: PathPlan,
    head: str,
    tools: tuple,
) -> tuple[list, list]:
    """Run each path of ``plan`` over ``opened`` through ``bot_workers.run_jobs``; answer each ``BotEnd`` and the drawn path's wire rows."""
    from . import bot_workers
    from .clone.trading.stone_tablets.storage import read_manifest
    from .price_paths import LEAST_PATHS, changed_files, run_paths, tablet_digests
    from .run_process import LINE_LEVEL, WARNING_LEVEL

    run_id, root, tell, stop, writer, shipper, send = tools
    spans = {one.span.bot_id: one.span for one in opened}
    groups = worker_groups(opened, job.wires)
    for group in groups:
        if len(group) > 1:
            tell(JOINED_FORMAT.format(head=head, bots=", ".join(group)))
    names = tablet_names(opened, read_manifest(root))
    before = tablet_digests(root, names)
    paths = run_paths(plan.setting, plan.seed, plan.turn_ms)
    jobs = worker_jobs(job, opened, groups, run_id, root, paths)
    relay = ShownRelay(send, plan.setting.count > LEAST_PATHS)
    found = bot_workers.run_jobs(
        jobs, len(opened) * len(paths), writer, tell, stop, shipper, relay
    )
    relay.release()
    after = tablet_digests(root, names)
    level = WARNING_LEVEL if changed_files(before, after) else LINE_LEVEL
    tell(tablets_line(head, before, after), level)
    returned = [
        found[one.key].wires
        for one in jobs
        if one.shown and isinstance(found.get(one.key), bot_workers.BackTestResult)
    ]
    return job_ends(jobs, found, spans), returned


def start_lines(
    job: Any, head: str, root: Path, plans: Sequence[Planned], plan: PathPlan
) -> list[str]:
    """The run's opening lines: ``START_FORMAT``, ``PATHS_FORMAT``, and ``WEIGHTS_FORMAT`` where ``job.weights`` holds any."""
    from .run_process import spans_budget_usd
    from .tablet_check import iso_minute

    budget_usd = spans_budget_usd([one.span for one in plans])
    lines = [
        START_FORMAT.format(
            head=head,
            count=len(plans),
            root=root,
            start=iso_minute(plan.start_ms),
            end=iso_minute(plan.turn_ms),
            funding=funding_text(str(job.funding), budget_usd),
        ),
        PATHS_FORMAT.format(
            head=head,
            count=plan.setting.count,
            turn=iso_minute(plan.turn_ms),
            end=iso_minute(plan.end_ms),
            low=plan.setting.low_pct,
            high=plan.setting.high_pct,
            seed=plan.seed,
            shown=SHOWN_PATH,
        ),
    ]
    if job.weights:
        from .clone.trading.ta_engine import weights_away_from_default

        lines.append(
            WEIGHTS_FORMAT.format(
                head=head,
                names=len(job.weights),
                changed=weights_away_from_default(job.weights),
            )
        )
    return lines


def run(
    job: Any,
    send: Callable[..., None],
    stop: threading.Event,
    writer: Any,
    shipper: Any,
) -> UserBackTestRun:
    """Run each price path of ``job.paths`` over ``job.records`` on the copy, no fill laid over, and answer its ``UserBackTestRun``."""
    from . import bot_workers
    from .market_rules_reader import fill_record
    from .price_paths import PathSetting
    from .run_process import (
        COPY_UNSEATED_FORMAT,
        LINE,
        LINE_LEVEL,
        UNOPENED_TEXT,
        WARNING_LEVEL,
        spans_budget_usd,
    )
    from .sim_bus import BACK_TEST, SYSTEM_LOGGER, new_run_id
    from .validation import MS_PER_S, record_market

    def tell(text: str, level: str = LINE_LEVEL) -> None:
        send(LINE, text, level)

    run_id = new_run_id(BACK_TEST)
    head = HEAD_FORMAT.format(run=RUN_TEXT, run_id=run_id)
    root = Path(job.tablet_root)
    setting = job.paths if job.paths is not None else PathSetting()
    plans, unseated = planned(job.records, root)
    for bot_id, reason in unseated.items():
        tell(COPY_UNSEATED_FORMAT.format(bot_id=bot_id, reason=reason), WARNING_LEVEL)
    plan = path_plan(setting, run_id, plans)
    plans = played(plans, plan)
    spans = {one.span.bot_id: one.span for one in plans}
    budget_usd = spans_budget_usd(list(spans.values()))
    unread: dict = {}
    if plans:
        for text in start_lines(job, head, root, plans, plan):
            tell(text)
        unread = fill_record(
            [
                (one.span.exchange_id, one.span.symbol, one.span.asset_class)
                for one in plans
                if not one.extractor
            ]
        )
        for text in unread.values():
            logging.getLogger(SYSTEM_LOGGER).warning("%s", text)
            tell(text, WARNING_LEVEL)
    opened = [
        one
        for one in plans
        if one.extractor or (one.span.exchange_id, one.span.symbol) not in unread
    ]
    ends = [
        bot_workers.BotEnd(
            bot_id=one.span.bot_id, symbol=one.span.symbol, reason=UNOPENED_TEXT
        )
        for one in plans
        if one not in opened
    ]
    returned: list = []
    if opened:
        tools = (run_id, root, tell, stop, writer, shipper, send)
        ran_ends, returned = run_paths_on_workers(job, opened, plan, head, tools)
        ends.extend(ran_ends)
    stopped = stop.is_set()
    for end in ends:
        for text, level in end_lines(head, setting.count, end, stopped):
            tell(text, level)
    ran = [one for one in ends if not one.reason]
    bot_ids = [record_market(record)[0] for record in job.records]
    spreads = run_spreads(plans, ends, spans)
    currencies = {
        one.span.bot_id: one.base if one.extractor else one.asset for one in plans
    }
    lines = [stopped_line(head, ends, spans)] if stopped else []
    lines.extend(spread_lines(head, plan, bot_ids, spreads, currencies))
    lines.append(
        SUMMARY_FORMAT.format(
            head=head,
            ran=len({one.bot_id for one in ran}),
            total=len(job.records),
            paths=setting.count,
            sales=sum(one.sales for one in ran),
            buys=sum(one.buys for one in ran),
        )
    )
    wires = merged_wires(job.wires, returned)
    if wires is not None and (wires.wires or wires.ledgers):
        lines.append(
            WIRES_FORMAT.format(
                head=head, wires=len(wires.wires), ledgers=len(wires.ledgers)
            )
        )
    listed = [
        *(
            bot_workers.BotEnd(bot_id=bot_id, symbol="", reason=reason)
            for bot_id, reason in unseated.items()
        ),
        *ends,
    ]
    notes = ReportNotes(
        run_id,
        root,
        funding_text(str(job.funding), budget_usd),
        stopped,
        int(time.time() * MS_PER_S),
    )
    text = report_text(notes, plan, listed, spread_rows(bot_ids, spreads))
    lines.append(write_report(writer, head, run_id, text))
    for line in lines:
        logger.info("%s", line)
    log_row(
        run_id,
        RUN_ROW,
        {
            "tablet_root": str(root),
            "funding": str(job.funding),
            "budget_usd": budget_usd,
            "stopped": stopped,
            "paths": setting.count,
            "noise_low_pct": setting.low_pct,
            "noise_high_pct": setting.high_pct,
            "seed": plan.seed,
            "turn_ms": plan.turn_ms,
        },
    )
    for end in listed:
        log_row(run_id, BOT_ROW, asdict(end))
    for bot_id in bot_ids:
        held = spreads.get(bot_id)
        log_row(run_id, SPREAD_ROW, asdict(held) if held else {"bot_id": bot_id})
    return UserBackTestRun(run_id, tuple(lines), stopped, wires=wires)
