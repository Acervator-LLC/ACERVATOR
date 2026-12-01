"""The Paper tab's page view model, forked from ``trading_tab_surface``.

``build_view_model`` is Live's ``trading_tab_surface.build_view_model`` under
``METHOD``, with each layer's corner holding ``corner_buttons``, Import Live
Fleet and Start Paper Run at least ``live.ADD_BUTTON_MIN_WIDTH_PX`` wide in
place of the add button, and the Get Started card carrying the same two under
``placeholder_title_text`` and ``placeholder_hint_text``; the watchdog and the
API-log listener are not carried in the payload. ``PaperTradingTabState`` owns
the ``ApiPauseBuffer`` and ``ApiLogPane`` the React host reads and the venues
it has seated and ``run_running``, which turns the run button's face to
``STOP_RUN_BUTTON`` through ``run_buttons``; ``imported_line``,
``no_stored_bot_line``, ``run_started_line``,
``run_no_rule_line`` and ``run_ended_line`` are the Trading Gate Activity lines both
hosts write, ``running_bot_ids`` names the records the runner ticks, and
``exchange_choice_options`` and ``exchange_prompt_text`` what
``PaperExchangeChoiceDialog`` lists. ``rate_snapshot`` feeds the voting panel's
rate strip, ``watchdog_lines`` is the Trading Gate Activity watchdog's tick over the
paper bots, and ``api_block`` and ``api_event_off_thread`` are the two halves
of Live's ``_on_api_event`` both hosts run over their own ``APIInteractionLog``.
"""

from __future__ import annotations

import logging
import time
from datetime import datetime
from typing import Any, Optional

from ...core.event_bus import LINE_KIND_TRADE
from ...core.log_paths import get_log_root
from ...paper import paper_run
from ...paper.fleet_source import BOT_STATE_NAME
from ...simulator.back_test import FOLD, SCRUM
from ...trading.container.config import BotState
from ..main_tabs import simulator_tab_surface as sim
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

ADD_EXCHANGE_ACTION = "add_exchange"
IMPORT_LIVE_FLEET_ACTION = "import_live_fleet"
START_RUN_ACTION = "start_paper_run"
STOP_RUN_ACTION = "stop_paper_run"

IMPORT_LIVE_FLEET_TEXT = "Import Live Fleet"
START_RUN_TEXT = "Start Paper Run"
STOP_RUN_TEXT = "Stop Paper Run"

#: The description each way-in and run button carries, keyed by its action.
RUN_TOOLTIPS = {
    IMPORT_LIVE_FLEET_ACTION: (
        "Copies one exchange's live bots into the Paper Trader. The live fleet is "
        "only read."
    ),
    START_RUN_ACTION: (
        "Starts the paper run, which ticks every running paper bot. No order "
        "reaches an exchange."
    ),
    STOP_RUN_ACTION: "Stops the paper run. The paper bots keep their records.",
}

#: The two corner buttons, in order, each ``(action, text)`` and at least
#: ``live.ADD_BUTTON_MIN_WIDTH_PX`` wide.
CORNER_BUTTONS = (
    (IMPORT_LIVE_FLEET_ACTION, IMPORT_LIVE_FLEET_TEXT),
    (START_RUN_ACTION, START_RUN_TEXT),
)

#: The Trading Gate Activity line a class whose stored fleet names no venue writes.
NO_CLASS_VENUE_FORMAT = "{file} names no {name} venue to add."

#: The second button's face while a run is up: the same seat, Stop.
STOP_RUN_BUTTON = (STOP_RUN_ACTION, STOP_RUN_TEXT)

#: The worker thread one Start Paper Run starts, ``paper_run.RUN_THREAD_NAME``.
RUN_THREAD_NAME = paper_run.RUN_THREAD_NAME


def button_name(action: str) -> str:
    """The accessible name both hosts give the button that sends ``action``."""
    return "paper-" + str(action).replace("_", "-")


def run_buttons(running: bool = False) -> tuple:
    """``CORNER_BUTTONS`` with the second seat reading ``STOP_RUN_BUTTON``
    while ``running``."""
    if not running:
        return CORNER_BUTTONS
    return (CORNER_BUTTONS[0], STOP_RUN_BUTTON)


#: The way-in ask a corner or card press writes on the page's console line.
WAY_IN_PARAM = "way_in"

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

ACTIONS = {
    "layer.corner_button.clicked": "way_in",
    "layer.placeholder_way_in_button.clicked": "way_in",
    "activity_pause_button.toggled": "toggle_activity_pause",
    "api_pause_button.toggled": "toggle_api_pause",
    "watchdog_timer.timeout": "run_activity_log_watchdog",
}

#: The Trading Gate Activity lines Import Live Fleet writes on both hosts.
IMPORTED_FORMAT = "Imported {count} bot(s) from {file} on {exchange}."
NO_STORED_BOT_FORMAT = "{file} holds no bot to import."
IMPORT_CANCELLED_TEXT = "Import Live Fleet cancelled."

#: The Trading Gate Activity lines the paper run writes: at Start Paper Run, at a
#: fleet holding no record, at a venue with no cited unit rule, at Stop
#: Paper Run, and when the runner ends.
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

#: The exchange chooser: Live's one-question dialog holding the bot wizard's
#: ``Exchange:`` row, at the dialog width Live gives Configure Profit Wire.
EXCHANGE_CHOICE_TITLE = IMPORT_LIVE_FLEET_TEXT
EXCHANGE_CHOICE_ROW_LABEL = "Exchange:"
EXCHANGE_CHOICE_MIN_WIDTH_PX = 350


def config_writer(fleet_source: Any, bot_id: str, changed: Any) -> Any:
    """One callable writing ``bot_id``'s stored field through the fleet source
    and calling ``changed``, so the paper fleet file and the rows follow it."""

    def write(field: str, value: Any) -> Any:
        stored = fleet_source.set_config_field(bot_id, field, value)
        changed()
        return stored

    return write


def card_button_name(action: str) -> str:
    """The accessible name of the Get Started card's button that sends ``action``."""
    return button_name(action) + "-card"


def add_exchange_seat(asset_class: Any = None) -> dict:
    """The Add Exchange button's text, tooltip and enabled mark for one class.

    ``asset_class_surface`` owns all three, so Paper's button reads the words
    Live's reads and a class no venue serves names that state here too.
    """
    from ..main_tabs import asset_class_surface as acs

    key = acs.normalise(asset_class)
    return {
        "action": ADD_EXCHANGE_ACTION,
        "text": acs.add_exchange_label(key),
        "tooltip": acs.add_exchange_tooltip(key),
        "enabled": acs.add_exchange_enabled(key),
    }


def corner_buttons(running: bool = False, asset_class: Any = None) -> list:
    """The corner buttons as the page draws them: Add Exchange for
    ``asset_class`` then ``run_buttons`` over ``running``, each at
    ``live.ADD_BUTTON_MIN_WIDTH_PX``."""
    seats = [
        {
            **add_exchange_seat(asset_class),
            "accessible_name": button_name(ADD_EXCHANGE_ACTION),
        }
    ]
    seats += [
        {
            "action": action,
            "text": text,
            "tooltip": RUN_TOOLTIPS[action],
            "accessible_name": button_name(action),
        }
        for action, text in run_buttons(running)
    ]
    for seat in seats:
        seat["minimum_width_px"] = live.ADD_BUTTON_MIN_WIDTH_PX
        seat["corner_widget"] = True
    return seats


def placeholder_way_in_buttons(
    accent: Any, running: bool = False, asset_class: Any = None
) -> list:
    """The card's buttons at Live's card-button size and sheet: Add Exchange
    for ``asset_class`` then ``run_buttons`` over ``running``."""
    seats = [
        {
            **add_exchange_seat(asset_class),
            "accessible_name": card_button_name(ADD_EXCHANGE_ACTION),
        }
    ]
    seats += [
        {
            "action": action,
            "text": text,
            "tooltip": RUN_TOOLTIPS[action],
            "accessible_name": card_button_name(action),
        }
        for action, text in run_buttons(running)
    ]
    for seat in seats:
        seat["minimum_size_px"] = list(live.PLACEHOLDER_ADD_MIN_SIZE_PX)
        seat["style_sheet"] = live.placeholder_add_style(accent)
        seat["align"] = "center"
    return seats


PLACEHOLDER_TAB_TOOLTIP = (
    "Shown until a fleet is loaded. Its buttons add an exchange, import the live "
    "fleet or start a run."
)


def placeholder_title_text(label: Any) -> str:
    """The Get Started card's heading for one layer: the first step is a fleet."""
    return f"No {label} Fleet Loaded"


def placeholder_hint_text(label: Any) -> str:
    """The line under the Get Started card's buttons for one layer."""
    return f"Import the live {label} fleet to begin a paper run"


PLACEHOLDER_ORDER = ["title", "way_in_buttons", "hint"]


def layer_card(
    key: Any,
    exchanges: Any = None,
    current: Any = None,
    running: bool = False,
    asset_class: Any = None,
) -> dict:
    """Live's ``layer_card`` with ``corner_buttons`` in place of ``add_button``
    and the Get Started card asking for a fleet under ``PLACEHOLDER_ORDER``,
    the run button reading Stop while ``running`` and the Add Exchange seat
    reading ``asset_class``."""
    card = live.layer_card(key, exchanges, current)
    card["corner_buttons"] = corner_buttons(running, asset_class)
    del card["add_button"]
    placeholder = card["placeholder"]
    placeholder["order"] = list(PLACEHOLDER_ORDER)
    placeholder["title"]["text"] = placeholder_title_text(card["label"])
    placeholder["hint"]["text"] = placeholder_hint_text(card["label"])
    placeholder["way_in_buttons"] = placeholder_way_in_buttons(
        card["accent"], running, asset_class
    )
    del placeholder["add_button"]
    return card


def no_class_venue_line(asset_class: Any) -> str:
    """The Trading Gate Activity line for a stored fleet naming no venue of one
    class."""
    from ..main_tabs import asset_class_surface as acs

    return NO_CLASS_VENUE_FORMAT.format(
        file=BOT_STATE_NAME, name=acs.display_name(asset_class)
    )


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
    """The chooser's line, ``sim.EXCHANGE_PROMPT_FORMAT`` over the ids in
    ``options``."""
    return sim.EXCHANGE_PROMPT_FORMAT.format(
        options=", ".join(str(one) for one in options)
    )


def imported_line(count: int, exchange_id: Any) -> str:
    """The Trading Gate Activity line for ``count`` records copied from
    ``BOT_STATE_NAME`` on ``exchange_id``."""
    return IMPORTED_FORMAT.format(
        count=int(count), file=BOT_STATE_NAME, exchange=exchange_id
    )


def no_stored_bot_line() -> str:
    """The Trading Gate Activity line for a ``BOT_STATE_NAME`` naming no bot."""
    return NO_STORED_BOT_FORMAT.format(file=BOT_STATE_NAME)


def run_started_line(held: int, running: int, target_usd: float) -> str:
    """The Trading Gate Activity line Start Paper Run writes, ``RUN_STARTED_FORMAT``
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


def run_no_rule_line(venue: str) -> str:
    """The Trading Gate Activity line for a ``venue`` with no cited unit rule,
    ``paper_run.NO_UNIT_RULE_FORMAT`` over ``CLASS_CRYPTO``."""
    from ...trading.scrumming.sizing import CLASS_CRYPTO

    return paper_run.NO_UNIT_RULE_FORMAT.format(asset_class=CLASS_CRYPTO, venue=venue)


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
    exchanges: Any = None,
    current_exchange: Any = None,
    run_running: bool = False,
    asset_class: Any = None,
) -> dict:
    """Return the whole Paper tab state as one serialisable dict; ``layer``
    names the stack page on show, ``exchanges`` the venues seated,
    ``run_running`` whether the run button reads Stop and ``asset_class`` the
    class the Add Exchange seat reads."""
    key = live.layer_named(layer)
    order = live.layer_order()
    buffer = live.ApiPauseBuffer() if api_buffer is None else api_buffer
    pane = live.ApiLogPane() if api_pane is None else api_pane
    routed = live.layer_exchanges(exchanges)
    return {
        "tab_title": TAB_TITLE,
        "container": dict(live.CONTAINER),
        "main_splitter": dict(live.MAIN_SPLITTER),
        "top_splitter": dict(live.TOP_SPLITTER),
        "bottom_splitter": dict(live.BOTTOM_SPLITTER),
        "log_splitter": dict(live.LOG_SPLITTER),
        "equity_exchange_ids": list(live.EQUITY_EXCHANGE_IDS),
        "trading_stack": {
            "pages": list(order),
            "current_index": order.index(key),
        },
        "layers": [
            layer_card(name, routed[name], current_exchange, run_running, asset_class)
            for name in order
        ],
        "alias_layer": live.ALIAS_LAYER,
        "chart_present": live.CHART_PRESENT,
        "activity_pane": {
            "layout": dict(live.ACTIVITY_PANE_LAYOUT),
            "header_row": dict(live.HEADER_ROW_LAYOUT),
            "header_row_order": list(live.HEADER_ROW_ORDER),
            "label": {
                "text": live.ACTIVITY_LABEL_TEXT,
                "style_sheet": live.PANE_LABEL_STYLE,
            },
            "pause_button": live.activity_pause_button(activity_paused),
            "status_log": dict(live.STATUS_LOG),
        },
        "api_pane": {
            "layout": dict(live.API_PANE_LAYOUT),
            "header_row": dict(live.HEADER_ROW_LAYOUT),
            "header_row_order": list(live.HEADER_ROW_ORDER),
            "label": {
                "text": live.API_LABEL_TEXT,
                "style_sheet": live.PANE_LABEL_STYLE,
            },
            "pause_button": live.api_pause_button(buffer.paused),
            "pause_buffer": buffer.as_dict(),
            "log_view": {**live.API_LOG_VIEW, **pane.as_dict()},
        },
        "actions": dict(ACTIONS),
    }


class PaperTradingTabState:
    """The page state the React host owns between asks: ``api_buffer`` and
    ``api_pane`` persist across ``view_model`` calls, which reads the fields
    Live's handler reads, and ``exchanges`` holds the venues ``seat`` recorded."""

    def __init__(self) -> None:
        self.api_buffer = live.ApiPauseBuffer()
        self.api_pane = live.ApiLogPane()
        self.layer = "crypto"
        self.activity_paused = False
        self.exchanges: list = []
        self.current_exchange = ""
        self.run_running = False
        self.asset_class = ""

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
        if asked.get(ASSET_CLASS_PARAM) is not None:
            self.asset_class = str(asked.get(ASSET_CLASS_PARAM))
        return build_view_model(
            layer=self.layer,
            activity_paused=self.activity_paused,
            api_buffer=self.api_buffer,
            api_pane=self.api_pane,
            exchanges=self.exchanges,
            current_exchange=self.current_exchange,
            run_running=self.run_running,
            asset_class=self.asset_class,
        )


def view_model(params: dict) -> dict:
    """Bridge handler for ``METHOD``: ``build_view_model`` over ``layer`` and
    ``activity_paused`` in ``params``, one call holding no host, so no venue
    is seated, no run is up and the Get Started card shows."""
    asked = params if isinstance(params, dict) else {}
    return build_view_model(
        layer=str(asked.get("layer") or "crypto"),
        activity_paused=bool(asked.get(ACTIVITY_PAUSED_PARAM, False)),
        asset_class=asked.get(ASSET_CLASS_PARAM),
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


def ivp_feed(bot: Any) -> dict:
    """The voting panel's feed for ``bot`` with no feed read: ``no_selection``
    with no bot, ``not_running`` in ``NOT_RUNNING_STATES``, ``bot_error`` in
    ``ERROR_STATE``, else the cause ``paper_read_price`` measures.

    ``COLD_START_CAUSE`` is named only where ``paper_read_price`` answers zero,
    and a running bot with a price is given ``TOO_FEW_CANDLES_CAUSE``.
    """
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
