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
    "{head}: stopped by the operator: {done} of {total} bot(s) ran to the end of "
    "their tablets; stopped before the end: {cut}; did not start: {unrun}."
)
NONE_TEXT = "none"
SUMMARY_FORMAT = (
    "{head}: {ran} of {total} bot(s) ran; the copy made {sales} sale(s) and "
    "{buys} buy(s) in all."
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

REPORT_NAME_FORMAT = "user_back_test-{run_id}.md"
REPORT_HEAD_FORMAT = (
    "# User Directed Back Test, run {run_id}\n\n"
    "- Written: {written} UTC\n"
    "- Stone Tablets: {root}\n"
    "- Funding: {funding}\n"
    "- Stopped by the operator: {stopped}\n"
    "- No History trade is laid over this run.\n\n"
)
REPORT_COLUMNS = (
    "Bot",
    "Market",
    "Kind",
    "From (UTC)",
    "To (UTC)",
    "Sales",
    "Buys",
    "Units sold",
    "Units bought",
    "Cash moved",
    "Fees",
    "Orders refused",
    "Note",
)
YES_TEXT = "yes"
NO_TEXT = "no"

#: One row ``log_row`` writes: the run's id, the row's kind and its JSON.
ROW_LOG_FORMAT = "User Directed Back Test (run %s): %s %s"
RUN_ROW = "run"
BOT_ROW = "bot"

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


def extractor_seat(
    bot_id: str, config: Any, entries: Sequence[Any], root: Path
) -> tuple[Any, str]:
    """An Extractor ``config``'s ``Seat``, one ``Listing`` for each 5-minute tablet asset on its exchange, else why it has none."""
    from .clone.trading.stone_tablets.catch_up import TABLET_QUOTES
    from .clone.trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms
    from .clone.venue import Listing, Seat
    from .run_process import asset_rows

    base = str(config.base_currency or "").upper()
    venue = str(config.exchange_id)
    if base not in TABLET_QUOTES:
        reason = NO_QUOTE_FORMAT.format(base=base, quotes=", ".join(TABLET_QUOTES))
        return None, reason
    held = [
        one
        for one in entries
        if one.exchange_id == venue
        and one.timeframe == NATIVE_TIMEFRAME
        and one.asset.upper() != base
        and int(one.first_ts_ms) > 0
    ]
    if not held:
        return None, NO_MARKET_TABLET_FORMAT.format(venue=venue, root=root)
    assets = sorted({one.asset.upper() for one in held})
    step = step_ms(NATIVE_TIMEFRAME)
    seat = Seat(
        bot_id=bot_id,
        config=config,
        rows=[],
        open_ms=min(int(one.first_ts_ms) for one in held) + step,
        close_ms=max(int(one.last_ts_ms) for one in held) + step,
        listings=tuple(
            Listing(f"{asset}/{base}", partial(asset_rows, entries, root, venue, asset))
            for asset in assets
        ),
    )
    return seat, ""


def each_seat(
    records: Sequence[Any], root: Path, terms: SeatTerms
) -> Iterator[tuple[str, Any, str]]:
    """Each of ``records``' bot id with its ``Seat`` on ``terms`` with no fill laid over, or None and why."""
    from .clone.trading.container.config import BotMode
    from .clone.trading.stone_tablets.storage import read_manifest
    from .clone.venue import Seat
    from .run_process import NO_COPY_TABLET_FORMAT, NO_SETTINGS_TEXT, asset_rows
    from .run_process import seat_config, seat_kwargs

    entries = read_manifest(root)
    for record in records:
        bot_id, config = seat_config(record)
        if config is None:
            yield bot_id, None, NO_SETTINGS_TEXT
            continue
        if config.mode is BotMode.EXTRACTOR:
            seat, reason = extractor_seat(bot_id, config, entries, root)
            yield bot_id, seat, reason
            continue
        asset = str(config.target_asset).upper()
        rows = asset_rows(entries, root, config.exchange_id, asset)
        if not rows:
            reason = NO_COPY_TABLET_FORMAT.format(
                asset=asset, venue=config.exchange_id, root=root
            )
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
    records: Sequence[Any], root: Path, terms: SeatTerms
) -> tuple[list, dict[str, str]]:
    """Each ``Seat`` of ``each_seat`` over ``records`` on ``terms``, and why each bot with none does not run."""
    seats: list = []
    unseated: dict[str, str] = {}
    for bot_id, seat, reason in each_seat(records, root, terms):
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


def stopped_line(head: str, ends: Sequence[Any], spans: dict[str, Any]) -> str:
    """``STOPPED_FORMAT`` of ``ends``: the bots that reached their span's end, those cut short, and those with a ``reason``."""
    unrun = [one.bot_id for one in ends if one.reason]
    ran = [one for one in ends if not one.reason]
    cut = [one.bot_id for one in ran if one.reached_ms < spans[one.bot_id].end_ms]
    return STOPPED_FORMAT.format(
        head=head,
        done=len(ran) - len(cut),
        total=len(ends),
        cut=named(cut),
        unrun=named(unrun),
    )


def table_cell(text: object) -> str:
    """``text`` with each ``|`` that would end a table cell turned into ``/``."""
    return str(text).replace("|", "/")


def report_row(end: Any) -> list[str]:
    """One bot's cells under ``REPORT_COLUMNS``, its ``reason`` as the note."""
    from .tablet_check import iso_minute

    return [
        end.bot_id,
        end.symbol,
        end.mode,
        iso_minute(end.start_ms) if end.start_ms else "",
        iso_minute(end.reached_ms) if end.reached_ms else "",
        str(end.sales),
        str(end.buys),
        f"{end.units_sold:.8g}",
        f"{end.units_bought:.8g}",
        f"{end.cash_moved:+.2f}",
        f"{end.fees:.2f}",
        str(refusal_count(end)),
        end.reason,
    ]


def report_text(
    run_id: str,
    root: Path,
    funding: str,
    ends: Sequence[Any],
    stopped: bool,
    written_ms: int,
) -> str:
    """The run's report: ``REPORT_HEAD_FORMAT``, then one table row of ``report_row`` for each of ``ends``."""
    from .tablet_check import iso_minute

    head = REPORT_HEAD_FORMAT.format(
        run_id=run_id,
        written=iso_minute(written_ms),
        root=root,
        funding=funding,
        stopped=YES_TEXT if stopped else NO_TEXT,
    )
    rows = [list(REPORT_COLUMNS), ["---"] * len(REPORT_COLUMNS)]
    rows.extend(report_row(end) for end in ends)
    table = "\n".join(
        "| " + " | ".join(table_cell(cell) for cell in row) + " |" for row in rows
    )
    return head + table + "\n"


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
) -> list:
    """One ``BackTestJob`` for each of ``groups``, the longest span first, each seat's budget the sum of ``plans``' Target Balances."""
    from .bot_workers import BackTestJob
    from .run_process import spans_budget_usd, tape_start_s
    from .validation import record_market

    records = {record_market(record)[0]: record for record in job.records}
    spans = {one.span.bot_id: one.span for one in plans}
    budget_usd = spans_budget_usd(list(spans.values()))
    start_s = tape_start_s(job)
    jobs = [
        BackTestJob(
            run_name=run_id,
            records=tuple(records[bot_id] for bot_id in group),
            tablet_root=str(root),
            start_s=start_s,
            funding=str(job.funding),
            budget_usd=budget_usd,
            stats_every_s=float(job.stats_every_s),
            wires=group_wires(job.wires, group),
            weights=job.weights,
        )
        for group in groups
    ]

    def longest(one: Any) -> int:
        return max(
            int(spans[bot_id].end_ms - spans[bot_id].start_ms) for bot_id in one.bot_ids
        )

    return sorted(jobs, key=longest, reverse=True)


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
                or BotEnd(bot_id=bot_id, symbol=spans[bot_id].symbol, reason=reason)
            )
    return ends


def run(
    job: Any,
    send: Callable[..., None],
    stop: threading.Event,
    writer: Any,
    shipper: Any,
) -> UserBackTestRun:
    """Run each of ``job.records`` on the copy through ``bot_workers.run_jobs`` with no fill laid over, and answer its ``UserBackTestRun``."""
    from . import bot_workers
    from .market_rules_reader import fill_record
    from .run_process import (
        COPY_UNFINISHED_FORMAT,
        COPY_UNSEATED_FORMAT,
        LINE,
        LINE_LEVEL,
        UNOPENED_TEXT,
        WARNING_LEVEL,
        spans_budget_usd,
    )
    from .sim_bus import BACK_TEST, SYSTEM_LOGGER, new_run_id
    from .tablet_check import iso_minute
    from .validation import MS_PER_S

    def tell(text: str, level: str = LINE_LEVEL) -> None:
        send(LINE, text, level)

    run_id = new_run_id(BACK_TEST)
    head = HEAD_FORMAT.format(run=RUN_TEXT, run_id=run_id)
    root = Path(job.tablet_root)
    plans, unseated = planned(job.records, root)
    for bot_id, reason in unseated.items():
        tell(COPY_UNSEATED_FORMAT.format(bot_id=bot_id, reason=reason), WARNING_LEVEL)
    spans = {one.span.bot_id: one.span for one in plans}
    budget_usd = spans_budget_usd(list(spans.values()))
    funding = funding_text(str(job.funding), budget_usd)
    unread: dict = {}
    if plans:
        tell(
            START_FORMAT.format(
                head=head,
                count=len(plans),
                root=root,
                start=iso_minute(min(span.start_ms for span in spans.values())),
                end=iso_minute(max(span.end_ms for span in spans.values())),
                funding=funding,
            )
        )
        if job.weights:
            from .clone.trading.ta_engine import weights_away_from_default

            tell(
                WEIGHTS_FORMAT.format(
                    head=head,
                    names=len(job.weights),
                    changed=weights_away_from_default(job.weights),
                )
            )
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
        groups = worker_groups(opened, job.wires)
        for group in groups:
            if len(group) > 1:
                tell(JOINED_FORMAT.format(head=head, bots=", ".join(group)))
        jobs = worker_jobs(job, opened, groups, run_id, root)
        found = bot_workers.run_jobs(
            jobs, len(opened), writer, tell, stop, shipper, send
        )
        ends.extend(job_ends(jobs, found, spans))
        returned = [
            one.wires
            for one in found.values()
            if isinstance(one, bot_workers.BackTestResult)
        ]
    for end in ends:
        if end.reason:
            tell(
                COPY_UNFINISHED_FORMAT.format(
                    bot_id=end.bot_id, symbol=end.symbol, reason=end.reason
                ),
                WARNING_LEVEL,
            )
            continue
        for text in bot_lines(head, end):
            tell(text)
    stopped = stop.is_set()
    ran = [one for one in ends if not one.reason]
    lines = [stopped_line(head, ends, spans)] if stopped else []
    lines.append(
        SUMMARY_FORMAT.format(
            head=head,
            ran=len(ran),
            total=len(job.records),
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
    text = report_text(
        run_id, root, funding, listed, stopped, int(time.time() * MS_PER_S)
    )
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
        },
    )
    for end in listed:
        log_row(run_id, BOT_ROW, asdict(end))
    return UserBackTestRun(run_id, tuple(lines), stopped, wires=wires)
