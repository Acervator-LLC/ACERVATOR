"""The Paper tab's page view model and its Trading Gate Activity lines.

``build_view_model`` is Live's ``trading_tab_surface.build_view_model`` over the
Paper tab's own venues and pane objects, which ``PaperTradingTabState`` holds
between the React host's asks, so ``trading_tab.js`` draws Paper's page as Live's.
``run_seat`` is the face of Start Run, which sits in the add block's fourth
cell beside +Fleet, and ``reset_seat`` the face of Reset, left of +Exchange;
both are buttons Live lacks. ``load_refusal`` decides whether a Load Live Fleet
press loads, in both builds.
``load_live_fleet_line``, ``reset_line``, ``add_venue_line``, ``run_started_line``,
``run_ended_line``, ``api_block`` and ``watchdog_lines`` are what both hosts
write over their own logs, and ``votes_for`` and ``ivp_feed`` feed the panel.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Optional

from ...core.event_bus import LINE_KIND_TRADE
from ...core.log_paths import get_log_root
from ...exchange.public_market import (
    CONNECTOR_ROUTE,
    KEYLESS_ROUTE,
    PUBLIC_ROUTE,
    UNREAD_ROUTE,
)
from ...paper import paper_run
from ...simulator.back_test import FOLD, SCRUM
from ...trading.container.config import BotState
from ..main_tabs import trading_tab_surface as live
from ..main_tabs.status_log_surface import (
    TIMESTAMP_FORMAT,
    TRADE_FIELD_SPLIT,
    TRADE_PREFIX,
)
from ..main_tabs.trade_charts_tab_surface import BUY_SIDE, SELL_SIDE, SIDE_ROLES
from .paper_bot_status_table_surface import base_of, usd_rates

logger = logging.getLogger("acervator.gui")

METHOD = "paper_trading.tab"

#: The tab's name on the bar, the main window's ``PAPER_TAB``.
HEADING = "Paper"
ISSUE = 19

TAB_TITLE = HEADING

START_RUN_ACTION = "start_paper_run"
STOP_RUN_ACTION = "stop_paper_run"

START_RUN_TEXT = "Start Run"
STOP_RUN_TEXT = "Stop Run"

#: The description the run button carries, keyed by its action.
RUN_TOOLTIPS = {
    START_RUN_ACTION: (
        "Starts the paper run over every paper bot held now and opens the paper "
        "ledger. No order reaches an exchange."
    ),
    STOP_RUN_ACTION: "Stops the paper run. The paper bots keep their records.",
}

#: The venue page's ask a press of the run button carries.
RUN_PARAM = "paper_run"

#: The worker thread one Start Run starts, ``paper_run.RUN_THREAD_NAME``.
RUN_THREAD_NAME = paper_run.RUN_THREAD_NAME

#: The fleet menu's Load Live Fleet button: its words and its description.
LOAD_LIVE_FLEET_TEXT = "Load Live Fleet"
LOAD_LIVE_FLEET_TOOLTIP = (
    "Copies each saved fleet bot into Paper, idle, reading the file only. If it is "
    "missing, a picker asks where."
)

#: The file picker's title, and the file kinds it lists.
LOAD_PICKER_TITLE = "Load Live Fleet: choose a saved fleet file"
LOAD_PICKER_FILTER = "Saved fleet file (*.json);;All files (*)"

#: The Trading Gate Activity lines one Load Live Fleet writes.
LOAD_LINE_FORMAT = (
    "Load Live Fleet read {file}: cleared {cleared} paper bot(s) and copied "
    "{count} bot(s): {copied}."
)
LOAD_KEPT_FORMAT = (
    "Load Live Fleet read {file}: copied no bot, so the paper fleet is unchanged."
)
LOAD_REFUSED_FORMAT = " Refused {count}: {causes}."
LOAD_NONE_CHOSEN_FORMAT = (
    "Load Live Fleet: no saved fleet file at {file}, and none was chosen; "
    "nothing was copied."
)
LOAD_READING_TEXT = (
    "Load Live Fleet: the last load still reads its venues; nothing was loaded."
)
LOAD_RUN_ENDING_TEXT = (
    "Load Live Fleet: the paper run that was ended is still ending; nothing was "
    "loaded."
)

#: The clause a Reset or a load adds when it ends a paper run that is up.
RUN_ENDED_CLAUSE = " The paper run ends at the tick reached."

#: Reset, the Paper button left of +Exchange: its action, words and description.
RESET_ACTION = "reset_paper_fleet"
RESET_TEXT = "Reset"
RESET_TOOLTIP = (
    "Clears the paper fleet: every paper bot, its wires and its saved record. "
    "A paper run that is up ends first. No order reaches an exchange."
)

#: The venue page's ask a press of Reset carries.
RESET_PARAM = "paper_reset"

#: The box a Reset asks before it clears, and the Trading Gate Activity lines it writes.
RESET_BOX_TITLE = "Reset Paper Fleet"
RESET_QUESTION_FORMAT = (
    "Reset the paper fleet of {count} bot(s) on {venues}? This cannot be undone."
)
RESET_RUN_QUESTION_CLAUSE = " The paper run that is up ends first."
RESET_LINE_FORMAT = "Reset cleared {count} paper bot(s) on {venues}: {named}."
RESET_NOTHING_TEXT = (
    "Reset: the paper fleet holds no bot and no venue; nothing was cleared."
)
RESET_CANCELLED_TEXT = "Reset cancelled; the paper fleet is unchanged."
NO_VENUE_TEXT = "no venue"

#: The Trading Gate Activity lines +Exchange writes.
ADD_VENUE_FORMAT = (
    "+Exchange: {name} now has a paper page. {route} Paper sends it no order."
)
NO_VENUE_LEFT_FORMAT = (
    "+Exchange: every authorized {name} {noun} already has a paper page."
)
NO_AUTHORIZED_FORMAT = (
    "+Exchange: this computer holds no authorized API for {article} {name} {noun}. "
    "Save the {noun} and its API keys in Settings."
)
OFFERED_FORMAT = (
    "+Exchange lists {venues}: each authorized {name} {noun} with no paper page."
)
ADD_VENUE_CANCELLED_TEXT = "+Exchange cancelled."

#: How Paper reads a venue, by the ``route`` of the venue's ``public_market`` reader.
ROUTE_LINES = {
    PUBLIC_ROUTE: "Paper reads its public market data, which needs no key.",
    KEYLESS_ROUTE: (
        "Paper reads its market data through a ccxt connection that holds no key."
    ),
    CONNECTOR_ROUTE: (
        "Paper reads its market data through the connection Live holds signed in "
        "for it, and holds no key of its own."
    ),
    UNREAD_ROUTE: "No reader serves it, so each read is refused.",
}


def button_name(action: str) -> str:
    """The accessible name both hosts give the button that sends ``action``."""
    return "paper-" + str(action).replace("_", "-")


def run_seat(running: bool = False) -> dict:
    """The run button's face: ``STOP_RUN_TEXT`` while ``running``, else ``START_RUN_TEXT``."""
    action = STOP_RUN_ACTION if running else START_RUN_ACTION
    return {
        "action": action,
        "text": STOP_RUN_TEXT if running else START_RUN_TEXT,
        "tooltip": RUN_TOOLTIPS[action],
        "accessible_name": button_name(action),
    }


#: The request fields the React host reads beside Live's.
LOG_PAUSED_PARAM = "paused"
ACTIVITY_PAUSED_PARAM = "activity_paused"
API_PAUSED_PARAM = "api_paused"
API_LINES_PARAM = "api_lines"
ASSET_CLASS_PARAM = "asset_class"

#: The page's ask when the bot selector changes.
SELECT_BOT_ACTION = "select_bot"
BOT_ID_PARAM = "bot_id"

#: The states the window's ``_ivp_empty_state_cause`` names ``not_running``.
NOT_RUNNING_STATES = (BotState.IDLE.value, BotState.STOPPED.value)
ERROR_STATE = BotState.ERROR.value

#: The thread-violation file and line Live's ``_on_api_event`` writes.
THREAD_VIOLATION_FILE_FORMAT = "thread_violation_{day}.log"
THREAD_VIOLATION_LINE_FORMAT = (
    "{now} {handler} called on thread={current} (origin={origin}) "
    "action={action} - REFUSED to avoid Qt qFatal\n"
)

#: The Trading Gate Activity lines the paper run writes: at Start Run, at a
#: fleet holding no record, at Stop Run, and when the runner ends.
RUN_STARTED_FORMAT = (
    "Paper run started: {running} of {held} paper bot(s) running, fleet target "
    "${target:,.2f} opens Paper Spendable and Paper Locked, unbounded; a tick "
    "every {tick:.0f} s on thread {thread}; fills at the book with the "
    "{fee:.2f}% taker fee."
)
RUN_NO_BOT_TEXT = "Paper run: no paper bot is held; nothing started."
RUN_STOPPING_TEXT = "Paper run stopping; the runner ends at the tick reached."
RUN_ENDED_FORMAT = (
    "Paper run ended: {ticks} tick(s), {worked} worked, {scrums} scrum(s), "
    "{folds} fold(s), fees ${fees:,.4f}, realized ${realized:,.4f}."
)
RUN_FAILED_FORMAT = "Paper run failed: {error}"

#: Why a Push to Paper from the Market Inspector reached no destination. The
#: Paper tab declares no run mode, so the refusal names none.
PUSH_NO_PAPER_TAB_TEXT = (
    "Push to Paper refused: the Paper tab did not build, so no paper bot was "
    "spawned."
)

#: The milliseconds between two redraws of the rows while a run writes stats,
#: Live's own dashboard interval and the Simulator's ``STATS_REDRAW_MS``.
STATS_REDRAW_MS = 2000

#: The Trading Gate Activity lines a runner's ``running`` and ``stopped`` marks write,
#: Live's own two per bot.
BOT_RUNNING_FORMAT = "✓ Bot {bot_id} RUNNING."
BOT_STOPPED_FORMAT = "Bot {bot_id} stopped."
BOT_OPENED_FORMAT = (
    "Paper bot {bot_id} opened on {symbol} at {timeframe}: {units:.8f} unit(s) "
    "at ${price:,.8f}, target ${target:,.4f}."
)
BOT_ENDED_FORMAT = (
    "Paper bot {bot_id} ended: {trades} fill(s), target ${target_open:,.4f} to "
    "${target_end:,.4f}, position ${position:,.4f}, {tranches} tranche(s) queued."
)

#: The Trading Gate Activity line one fill writes, ``_emit_trade_notification``'s own
#: shape, at the kind ``line_style`` reads and the level a plain line takes.
FILL_LINE_KIND = LINE_KIND_TRADE
FILL_LINE_LEVEL = "info"
FILL_STAGE = "FILLED"
FILL_EXTRA_SPLIT = " — "
FILL_LINE_FORMAT = (
    "{prefix} {role}{split}{symbol}{split}{stage}"
    "{extra_split}{units:.6f} @ ${price:.8f}"
)

#: The role a fill's ``side`` names, read from the table ``ROLE_GLYPHS`` keys on.
FILL_ROLES = {SCRUM: SIDE_ROLES[SELL_SIDE], FOLD: SIDE_ROLES[BUY_SIDE]}

#: The +Exchange chooser: Live's one-question dialog holding the bot wizard's
#: ``Exchange:`` row, at the dialog width Live gives Configure Profit Wire.
EXCHANGE_CHOICE_TITLE = "+Exchange: add a paper venue"
EXCHANGE_CHOICE_ROW_LABEL = "Exchange:"
EXCHANGE_CHOICE_MIN_WIDTH_PX = 350
EXCHANGE_PROMPT_FORMAT = (
    "Choose the venue Paper adds a page for. Each venue listed holds an "
    "authorized API on this computer. Paper holds no key and sends no order. "
    "Venues: {options}"
)


def config_writer(fleet_source: Any, bot_id: str, changed: Any) -> Any:
    """One callable writing ``bot_id``'s stored field through the fleet source
    and calling ``changed``, so the paper fleet file and the rows follow it."""

    def write(field: str, value: Any) -> Any:
        stored = fleet_source.set_config_field(bot_id, field, value)
        changed()
        return stored

    return write


def exchange_choice_options(exchanges: Any) -> list:
    """One ``{exchange_id, display_name}`` entry per id in ``exchanges``, the
    shape the bot wizard's ``Exchange:`` combo lists, captioned as the venue
    sub-tab is through ``exchange_display_name``."""
    return [
        {
            "exchange_id": str(eid),
            "display_name": live.exchange_display_name({"exchange_id": str(eid)}),
        }
        for eid in exchanges
        if eid
    ]


def exchange_prompt_text(options: Any) -> str:
    """The chooser's line, ``EXCHANGE_PROMPT_FORMAT`` over the ids in ``options``."""
    return EXCHANGE_PROMPT_FORMAT.format(options=", ".join(str(one) for one in options))


def no_authorized(_sector: Any = "") -> list:
    """No authorized exchange, the source a Paper tab holds until ``set_authorized_source`` hands the window's."""
    return []


def add_venue_options(asset_class: Any, seated: Any, authorized: Any) -> list:
    """The venues ``venues_for_class`` names for ``asset_class`` that ``authorized`` holds, less ``seated``, sorted."""
    from ..main_tabs import asset_class_surface as acs

    offered = {str(one) for one in authorized or ()}
    offered -= {str(one) for one in seated or ()}
    return sorted(
        str(one) for one in acs.venues_for_class(asset_class) if str(one) in offered
    )


def offered_line(asset_class: Any, options: Any) -> str:
    """The log line naming the venues a +Exchange press offers for ``asset_class``."""
    from ..main_tabs import asset_class_surface as acs

    key = acs.normalise(asset_class)
    return OFFERED_FORMAT.format(
        venues=", ".join(
            live.exchange_display_name({"exchange_id": str(one)}) for one in options
        ),
        name=acs.display_name(key),
        noun=acs.venue_noun(key),
    )


def add_venue_line(exchange_id: Any, route: Any) -> str:
    """The Trading Gate Activity line +Exchange writes for ``exchange_id``, with ``ROUTE_LINES`` of ``route``."""
    return ADD_VENUE_FORMAT.format(
        name=live.exchange_display_name({"exchange_id": str(exchange_id)}),
        route=ROUTE_LINES.get(str(route), ROUTE_LINES[UNREAD_ROUTE]),
    )


def empty_choice_line(asset_class: Any, authorized: Any) -> str:
    """The +Exchange line for an empty ``add_venue_options``: ``NO_AUTHORIZED_FORMAT``, or ``NO_VENUE_LEFT_FORMAT`` once one is authorized."""
    from ..main_tabs import asset_class_surface as acs

    key = acs.normalise(asset_class)
    name = acs.display_name(key)
    noun = acs.venue_noun(key)
    served = {str(one) for one in acs.venues_for_class(key)}
    if served & {str(one) for one in authorized or ()}:
        return NO_VENUE_LEFT_FORMAT.format(name=name, noun=noun)
    return NO_AUTHORIZED_FORMAT.format(article=acs.article(name), name=name, noun=noun)


def bots_words(bots: Any) -> str:
    """Each of ``bots`` as its id and symbol, joined, or ``none``."""
    return ", ".join(f"{bot.bot_id} ({bot.symbol})" for bot in bots or ()) or "none"


def load_live_fleet_line(answer: dict, run_ended: bool = False) -> str:
    """The one line a Load Live Fleet writes: the file read, the paper bots it cleared, each bot copied, each bot refused with its cause, and ``RUN_ENDED_CLAUSE`` when it ended a run."""
    copied = list(answer.get("copied") or [])
    refused = list(answer.get("refused") or [])
    if copied:
        line = LOAD_LINE_FORMAT.format(
            file=answer.get("path"),
            cleared=int(answer.get("cleared") or 0),
            count=len(copied),
            copied=bots_words(copied),
        )
    else:
        line = LOAD_KEPT_FORMAT.format(file=answer.get("path"))
    if refused:
        causes = "; ".join(
            f"{bot_id}: {cause}" if bot_id else str(cause) for bot_id, cause in refused
        )
        line += LOAD_REFUSED_FORMAT.format(count=len(refused), causes=causes)
    if run_ended:
        line += RUN_ENDED_CLAUSE
    return line


def load_none_chosen_line(path: Any) -> str:
    """The line a Load Live Fleet writes when no file lies at ``path`` and the picker is cancelled."""
    return LOAD_NONE_CHOSEN_FORMAT.format(file=path)


def load_refusal(reads: Any, run_ending: bool) -> str:
    """The line a Load Live Fleet press writes in place of a load: ``LOAD_RUN_ENDING_TEXT`` while ``run_ending``, ``LOAD_READING_TEXT`` while a thread of ``reads`` is alive, else empty."""
    if run_ending:
        return LOAD_RUN_ENDING_TEXT
    if any(one.is_alive() for one in reads or ()):
        return LOAD_READING_TEXT
    return ""


def reset_seat() -> dict:
    """Reset's face, which both builds draw left of +Exchange in the add buttons' sheet."""
    return {
        "action": RESET_ACTION,
        "text": RESET_TEXT,
        "tooltip": RESET_TOOLTIP,
        "accessible_name": button_name(RESET_ACTION),
    }


def venues_words(venues: Any) -> str:
    """Each of ``venues`` by its display name, joined, or ``NO_VENUE_TEXT``."""
    return (
        ", ".join(
            live.exchange_display_name({"exchange_id": str(one)})
            for one in venues or ()
        )
        or NO_VENUE_TEXT
    )


def reset_question(count: int, venues: Any, running: bool) -> str:
    """The Reset box's question over ``count`` paper bots on ``venues``, with ``RESET_RUN_QUESTION_CLAUSE`` while a run is ``running``."""
    question = RESET_QUESTION_FORMAT.format(
        count=int(count), venues=venues_words(venues)
    )
    return question + RESET_RUN_QUESTION_CLAUSE if running else question


def reset_line(bots: Any, venues: Any, run_ended: bool) -> str:
    """The one line a Reset writes: the paper bots it cleared on ``venues``, and ``RUN_ENDED_CLAUSE`` when it ended a run."""
    held = list(bots or ())
    line = RESET_LINE_FORMAT.format(
        count=len(held), venues=venues_words(venues), named=bots_words(held)
    )
    return line + RUN_ENDED_CLAUSE if run_ended else line


def run_started_line(held: int, running: int, target_usd: float) -> str:
    """The Trading Gate Activity line Start Run writes, ``RUN_STARTED_FORMAT``
    over the ``held`` records, the ``running`` ones, the fleet ``target_usd``,
    ``paper_run.TICK_INTERVAL_S``, ``RUN_THREAD_NAME`` and ``paper_run.TAKER_FEE_PCT``.
    """
    return RUN_STARTED_FORMAT.format(
        running=int(running),
        held=int(held),
        target=float(target_usd),
        tick=paper_run.TICK_INTERVAL_S,
        thread=RUN_THREAD_NAME,
        fee=paper_run.TAKER_FEE_PCT,
    )


def run_ended_line(run: Any) -> str:
    """The Trading Gate Activity line the runner's end writes, ``RUN_ENDED_FORMAT``
    over ``run.summary``."""
    counts = run.summary
    return RUN_ENDED_FORMAT.format(
        ticks=counts["ticks"],
        worked=counts["worked"],
        scrums=counts["scrum_trades"],
        folds=counts["fold_trades"],
        fees=counts["fees_usd"],
        realized=counts["realized_usd"],
    )


def bot_running_line(bot_id: Any) -> str:
    """``BOT_RUNNING_FORMAT`` for ``bot_id``, Live's own RUNNING line."""
    return BOT_RUNNING_FORMAT.format(bot_id=bot_id)


def bot_stopped_line(bot_id: Any) -> str:
    """``BOT_STOPPED_FORMAT`` for ``bot_id``, Live's own stopped line."""
    return BOT_STOPPED_FORMAT.format(bot_id=bot_id)


def bot_opened_line(snapshot: Any) -> str:
    """``BOT_OPENED_FORMAT`` over a runner's opening ``BotStatsSnapshot``: the
    bot, the pair, the timeframe, the units its ``main_lots`` hold, the price
    they opened at and the record's target."""
    saved = snapshot.scrumming_state
    lots = saved.get("main_lots") or []
    units = sum(float(lot.get("units", 0) or 0) for lot in lots)
    return BOT_OPENED_FORMAT.format(
        bot_id=snapshot.bot_id,
        symbol=snapshot.symbol,
        timeframe=snapshot.timeframe or "",
        units=units,
        price=float(snapshot.stats.get("current_price", 0.0) or 0.0),
        target=float(saved.get("target_balance", 0.0) or 0.0),
    )


def bot_ended_line(snapshot: Any) -> str:
    """``BOT_ENDED_FORMAT`` over a runner's closing ``BotStatsSnapshot``: the
    bot, its fills, the target's opening and grown figures, the position it
    ended holding and the tranches left queued."""
    stats = snapshot.stats
    saved = snapshot.scrumming_state
    return BOT_ENDED_FORMAT.format(
        bot_id=snapshot.bot_id,
        trades=int(stats.get("total_trades", 0) or 0),
        target_open=float(saved.get("anchor_target_balance", 0.0) or 0.0),
        target_end=float(saved.get("target_balance", 0.0) or 0.0),
        position=float(stats.get("position_value", 0.0) or 0.0),
        tranches=len(saved.get("fold_tranches") or []),
    )


def fill_stamp(trade: Any) -> str:
    """The stamp a fill's Trading Gate Activity line carries: ``TIMESTAMP_FORMAT``
    over the trade's ``wall_ms``, the fill's own time rather than the clock."""
    return datetime.fromtimestamp(int(trade.wall_ms) / 1000.0).strftime(
        TIMESTAMP_FORMAT
    )


def fill_line(trade: Any) -> str:
    """``FILL_LINE_FORMAT`` over one ``PaperTrade``, the shape
    ``_emit_trade_notification`` writes a Live fill in: the role, the market,
    ``FILL_STAGE``, the units and the price."""
    return FILL_LINE_FORMAT.format(
        prefix=TRADE_PREFIX,
        role=FILL_ROLES.get(str(trade.side), FILL_ROLES[SCRUM]),
        split=TRADE_FIELD_SPLIT,
        symbol=str(trade.symbol),
        stage=FILL_STAGE,
        extra_split=FILL_EXTRA_SPLIT,
        units=float(trade.units),
        price=float(trade.price),
    )


def running_bot_ids(bots: Any) -> list:
    """The ``bot_id`` of each record in ``bots`` whose state reads
    ``paper_run.RUNNING_STATE``, the bots the runner ticks."""
    return [bot.bot_id for bot in bots if bot.state == paper_run.RUNNING_STATE]


FEED_LINE_FORMAT = (
    "Feed: {products} product(s) trade on {exchange}; {traded} of {records} fleet "
    "product(s) among them; {answered} of {records} ticker(s) answered in {calls} call(s)."
)
FEED_NO_PRODUCTS_FORMAT = (
    "Feed: {exchange} answered no product list; {answered} of {records} ticker(s) "
    "answered in {calls} call(s)."
)
FEED_UNTRADED_FORMAT = " Not traded: {symbols}."
FEED_THREAD_NAME = "paper-feed-import"


def feed_line(summary: dict) -> tuple[str, str]:
    """The Trading Gate Activity line and level for one ``read_fleet`` ``summary``:
    ``FEED_LINE_FORMAT`` with ``FEED_UNTRADED_FORMAT`` appended when a symbol
    is untraded, ``FEED_NO_PRODUCTS_FORMAT`` when ``products_answered`` is
    False, ``warning`` unless every product traded and every ticker answered."""
    fields = {
        "products": summary.get("products", 0),
        "exchange": summary.get("exchange", ""),
        "traded": summary.get("traded", 0),
        "records": summary.get("records", 0),
        "answered": summary.get("answered", 0),
        "calls": summary.get("calls", 0),
    }
    products_answered = bool(summary.get("products_answered", fields["products"]))
    text = (FEED_LINE_FORMAT if products_answered else FEED_NO_PRODUCTS_FORMAT).format(
        **fields
    )
    untraded = list(summary.get("untraded") or [])
    if untraded:
        text += FEED_UNTRADED_FORMAT.format(
            symbols=", ".join(str(one) for one in untraded)
        )
    short = (
        not products_answered
        or untraded
        or summary.get("answered", 0) < summary.get("records", 0)
    )
    return text, ("warning" if short else "info")


#: The line one ``read_venue`` writes, and the parts that name what did not answer.
VENUE_FEED_FORMAT = (
    "Feed: {exchange} answered {products} product(s); {symbol} answered {price} "
    "and {candles}."
)
VENUE_NO_PRODUCTS_FORMAT = (
    "Feed: {exchange} answered no product list, so no price or candle was read. "
    "The API Interaction Log names the cause."
)
VENUE_PRICE_FORMAT = "a last price of {price}"
VENUE_NO_PRICE_TEXT = "no last price"
VENUE_CANDLES_FORMAT = "{count} {timeframe} candle(s)"
VENUE_NO_CANDLE_READ_TEXT = "no candle, because the venue publishes no candle read"


def venue_feed_line(summary: dict) -> tuple[str, str]:
    """The line and level for one ``read_venue`` ``summary``, ``warning`` unless a price and candles answered."""
    from ...core.fmt import fmt_price_coerced

    exchange = live.exchange_display_name(
        {"exchange_id": str(summary.get("exchange") or "")}
    )
    if not summary.get("products"):
        return VENUE_NO_PRODUCTS_FORMAT.format(exchange=exchange), "warning"
    last = summary.get("last")
    count = int(summary.get("candles") or 0)
    candles = (
        VENUE_CANDLES_FORMAT.format(count=count, timeframe=summary.get("timeframe"))
        if summary.get("publishes_candles")
        else VENUE_NO_CANDLE_READ_TEXT
    )
    text = VENUE_FEED_FORMAT.format(
        exchange=exchange,
        products=summary.get("products"),
        symbol=summary.get("symbol"),
        price=(
            VENUE_PRICE_FORMAT.format(price=fmt_price_coerced(last))
            if last
            else VENUE_NO_PRICE_TEXT
        ),
        candles=candles,
    )
    return text, ("info" if last and count else "warning")


def feed_summary_line(summary: dict) -> tuple[str, str]:
    """The line and level for one feed ``summary``: ``venue_feed_line`` for ``read_venue``, else ``feed_line``."""
    from ...paper.paper_exchange import VENUE_READ

    if summary.get("read") == VENUE_READ:
        return venue_feed_line(summary)
    return feed_line(summary)


#: The prefix ``_NotifyStub.notify`` puts on the line it writes.
NOTIFICATION_PREFIX = "[notification] "


def notification_line(*parts: Any) -> str:
    """The Trading Gate Activity line ``_NotifyStub.notify`` writes for a window
    notification, ``NOTIFICATION_PREFIX`` over ``parts`` joined by ``" | "``."""
    return NOTIFICATION_PREFIX + " | ".join(
        str(one) for one in parts if one is not None
    )


def watchdog_lines(
    state: live.WatchdogState, stats: Any, bots: Any, now: float
) -> list:
    """Live's ``watchdog_tick`` over the paper bots ``bots``: the ``(text, level)``
    lines one tick force-logs, the silence lines needing a running paper bot."""
    running = live.running_bots(bot.state for bot in bots)
    return live.watchdog_tick(state, stats, now, running, running > 0)


def api_block(entry: dict) -> str:
    """Live's ``api_event_block`` over ``entry``, stamped ``hh:mm:ss`` from
    ``entry["timestamp"]`` in local time."""
    from ..main_tabs.main_window_surface import api_event_block

    stamp = time.strftime("%H:%M:%S", time.localtime(entry["timestamp"]))
    return api_event_block(entry, stamp)


def api_event_off_thread(entry: dict, handler: str, current: str) -> bool:
    """Whether ``current`` is not ``MAIN_THREAD_NAME``; when it is not, one
    ``THREAD_VIOLATION_LINE_FORMAT`` line naming ``handler`` is appended to
    the day's ``THREAD_VIOLATION_FILE_FORMAT`` file under ``get_log_root``,
    or logged when that write fails."""
    from ..main_tabs.main_window_surface import MAIN_THREAD_NAME

    if current == MAIN_THREAD_NAME:
        return False
    origin = entry.get("_thread_name", "unknown")
    now = datetime.now()
    line = THREAD_VIOLATION_LINE_FORMAT.format(
        now=now.isoformat(),
        handler=handler,
        current=current,
        origin=origin,
        action=entry.get("action"),
    )
    try:
        log_path = get_log_root() / THREAD_VIOLATION_FILE_FORMAT.format(
            day=now.strftime("%Y%m%d")
        )
        with open(log_path, "a", encoding="utf-8") as handle:
            handle.write(line)
    except OSError:
        logger.exception(
            "%s called on thread=%s (origin=%s) - REFUSED to avoid Qt qFatal; "
            "the thread_violation log file could not be written",
            handler,
            current,
            origin,
        )
    return True


def build_view_model(
    layer: Any = "crypto",
    activity_paused: bool = False,
    api_buffer: Optional[live.ApiPauseBuffer] = None,
    api_pane: Optional[live.ApiLogPane] = None,
    watchdog: Optional[live.WatchdogState] = None,
    exchanges: Any = None,
    current_exchange: Any = None,
) -> dict:
    """Live's ``trading_tab_surface.build_view_model`` over the Paper tab's own ``exchanges`` and pane objects."""
    return live.build_view_model(
        layer=layer,
        activity_paused=activity_paused,
        api_buffer=api_buffer,
        api_pane=api_pane,
        watchdog=watchdog,
        exchanges=exchanges,
        current_exchange=current_exchange,
    )


class PaperTradingTabState:
    """The page state the React host owns between asks: ``api_buffer``, ``api_pane`` and ``watchdog`` persist, and ``exchanges`` holds the venues ``seat`` recorded."""

    def __init__(self) -> None:
        self.api_buffer = live.ApiPauseBuffer()
        self.api_pane = live.ApiLogPane()
        self.watchdog = live.WatchdogState()
        self.layer = "crypto"
        self.activity_paused = False
        self.exchanges: list = []
        self.current_exchange = ""

    def seat(self, exchange_id: str, display_name: str) -> None:
        """Record one venue for the layer stack to draw."""
        for entry in self.exchanges:
            if entry.get("exchange_id") == exchange_id:
                return
        self.exchanges.append(
            {"exchange_id": exchange_id, "display_name": display_name}
        )

    def unseat(self, exchange_id: str) -> None:
        """Forget one venue so the layer stack stops drawing it."""
        self.exchanges = [
            entry for entry in self.exchanges if entry.get("exchange_id") != exchange_id
        ]
        if self.current_exchange == exchange_id:
            self.current_exchange = ""

    def view_model(self, params: Optional[dict] = None) -> dict:
        """Apply one request and return the tab payload."""
        asked = dict(params or {})
        for line in asked.get(API_LINES_PARAM) or []:
            if self.api_buffer.paused:
                self.api_buffer.hold(line)
            else:
                self.api_pane.append(line)
        requested = asked.get(API_PAUSED_PARAM)
        if requested is not None:
            self.api_buffer.toggle(bool(requested), self.api_pane)
        if asked.get(ACTIVITY_PAUSED_PARAM) is not None:
            self.activity_paused = bool(asked.get(ACTIVITY_PAUSED_PARAM))
        if asked.get("layer") is not None:
            self.layer = str(asked.get("layer"))
        if asked.get(live.EXCHANGE_PARAM) is not None:
            self.current_exchange = str(asked.get(live.EXCHANGE_PARAM))
        return build_view_model(
            layer=self.layer,
            activity_paused=self.activity_paused,
            api_buffer=self.api_buffer,
            api_pane=self.api_pane,
            watchdog=self.watchdog,
            exchanges=self.exchanges,
            current_exchange=self.current_exchange,
        )


def view_model(params: dict) -> dict:
    """Bridge handler for ``METHOD``: ``build_view_model`` over ``layer`` and ``activity_paused`` in ``params``, with no venue seated."""
    asked = params if isinstance(params, dict) else {}
    return build_view_model(
        layer=str(asked.get("layer") or "crypto"),
        activity_paused=bool(asked.get(ACTIVITY_PAUSED_PARAM, False)),
    )


def rate_snapshot(statuses: list) -> Any:
    """A ``CurrencyRates`` over ``usd_rates`` of the fleet's own BTC and ETH
    rows, derived by a private ``CurrencyRateMonitor``; ``source`` is the
    exchange of the row that priced BTC, else ETH."""
    from ...exchange.currency_rate_monitor import CurrencyRateMonitor, CurrencyRates

    rates = usd_rates(list(statuses))
    btc = float(rates.get("BTC", 0.0) or 0.0)
    eth = float(rates.get("ETH", 0.0) or 0.0)
    if btc <= 0 and eth <= 0:
        return CurrencyRates()
    source = ""
    for quote in ("BTC", "ETH"):
        for status in statuses:
            if base_of(status.get("symbol", "")) == quote and rates.get(quote):
                source = str(status.get("exchange", "") or "")
                break
        if source:
            break
    return CurrencyRateMonitor().update_from_prices(btc, eth, source=source)


#: The panel's cause tokens Live's ``_ivp_empty_state_cause`` names.
NO_SELECTION_CAUSE = "no_selection"
NOT_RUNNING_CAUSE = "not_running"
BOT_ERROR_CAUSE = "bot_error"
COLD_START_CAUSE = "cold_start"
TOO_FEW_CANDLES_CAUSE = "too_few_candles"


def zone_state_for(run: Any, bot_id: Any) -> Any:
    """The ``PaperRun.zone_states`` entry of ``bot_id``, the state its newest Paper tick acted on; None with no run or no tick."""
    held = getattr(run, "zone_states", None)
    if not isinstance(held, dict):
        return None
    return held.get(str(bot_id or ""))


def votes_for(run: Any, bot: Any) -> dict:
    """The panel's timeframe map for ``bot``: ``timeframe_votes`` of its newest ``PaperRun.summaries`` entry, empty with none."""
    from ..main_tabs.indicator_panel_surface import timeframe_votes

    held = getattr(run, "summaries", None)
    if bot is None or not isinstance(held, dict):
        return {}
    summary = held.get(str(bot.bot_id))
    if summary is None:
        return {}
    timeframe = str(bot.ta_timeframe or getattr(summary, "timeframe", "") or "1h")
    return {timeframe: timeframe_votes(summary)}


def ivp_feed(bot: Any, refusal: str = "") -> dict:
    """The voting panel's feed for ``bot`` with no feed read: ``no_selection`` with no bot, ``not_running`` in ``NOT_RUNNING_STATES``, ``bot_error`` in ``ERROR_STATE``, the run's ``refusal`` as its reason, else the cause ``paper_read_price`` measures, ``COLD_START_CAUSE`` at zero and ``TOO_FEW_CANDLES_CAUSE`` with a price."""
    if bot is None:
        return {"cause": NO_SELECTION_CAUSE, "detail": {}, "reason": "", "symbol": ""}
    detail = {
        "bot_id": bot.bot_id,
        "state": bot.state,
        "error": bot.last_error,
        "symbol": bot.symbol,
        "timeframe": bot.ta_timeframe,
    }
    if bot.state == ERROR_STATE:
        cause = BOT_ERROR_CAUSE
    elif bot.state in NOT_RUNNING_STATES or not bot.state:
        cause = NOT_RUNNING_CAUSE
    elif refusal:
        return {
            "cause": "",
            "detail": detail,
            "reason": str(refusal),
            "symbol": bot.symbol,
        }
    else:
        price = paper_read_price(bot)
        detail["price"] = price
        if price > 0:
            detail["candles"] = 0
            cause = TOO_FEW_CANDLES_CAUSE
        else:
            cause = COLD_START_CAUSE
    return {"cause": cause, "detail": detail, "reason": "", "symbol": bot.symbol}


def paper_read_price(bot: Any) -> float:
    """``PaperBot.current_price`` as a non-negative float, 0.0 when unreadable.

    ``ivp_feed`` reads it before it may name ``COLD_START_CAUSE``.
    """
    try:
        return max(0.0, float(getattr(bot, "current_price", 0.0) or 0.0))
    except (TypeError, ValueError):
        return 0.0
