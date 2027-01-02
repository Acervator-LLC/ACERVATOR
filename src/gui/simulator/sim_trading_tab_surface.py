"""The Simulator tab's page view model, forked from ``trading_tab_surface``.

``build_view_model`` is Live's ``trading_tab_surface.build_view_model`` under
``METHOD``, with each layer's corner holding nothing in place of the add button
and a way-in row above the exchange tab bar holding ``way_in_buttons`` while
records are held, ``clear_fleet_button`` then the ways in the active run
mode offers from ``sim.reserved_rows`` then ``start_run_button``, the Get
Started card carrying the mode's way-in
buttons in its button position under ``placeholder_title_text`` and
``placeholder_hint_text`` with Clear Fleet above them while ``held`` records
are held, the watchdog and the API-log listener not carried,
and ``replay_layer``, ``layer_buttons``, ``layer_splitter`` and ``replay_header``
added. ``SimTradingTabState`` owns the run mode, the ``ApiPauseBuffer`` and
``ApiLogPane`` one host reads and the venues it has seated; ``way_in_refused_line``
is the Trading Gate Activity line both hosts write for a way-in whose run has not
landed, ``imported_line`` and ``no_stored_bot_line`` the lines Import Live
Fleet writes, ``generated_line``, ``no_target_line``, ``ytd_root_line``,
``ytd_no_pair_line`` and ``ytd_file_missing_line`` the lines Generate From YTD
writes, and ``exchange_choice_options`` and ``exchange_prompt_text``
what ``SimExchangeChoiceDialog`` lists. ``ivp_feed`` and ``rate_snapshot`` are the
voting panel's feed, read by both hosts; ``watchdog_lines`` is the Trading Gate Activity
watchdog's tick over the sim bots, run by both hosts every
``WATCHDOG_INTERVAL_MS``. ``api_block`` and ``api_event_off_thread`` are the
two halves of Live's ``_on_api_event`` both hosts run over their own
``SimApiLog``: the block one entry draws on the API Interaction Log,
and the refusal of an entry recorded off the GUI thread. ``retrieval_api_entry``
and ``ytd_api_entry`` are the two entries that log accepts, one per venue
call of a Stone Tablet retrieval and one per Generate From YTD read.
"""

from __future__ import annotations

import logging
import math
import time
from datetime import datetime
from typing import Any, Optional, cast

from ...core.fmt import fmt_price_coerced
from ...core.log_paths import get_log_root
from ...simulator import portfolio_battery
from ...simulator.fleet_source import (
    BATTERY_ORIGIN,
    BOT_STATE_NAME,
    SEAT_BUILT_IN,
    SEAT_FROM_RECORD,
    SEAT_SAVED,
    SEAT_SAVED_MAJORITY,
    pushed_config,
)
from ...simulator.portfolios import is_crypto
from ...simulator.sim_api_log import TABLET_ACTION, YTD_ACTION
from ...simulator.sim_bus import fill_line
from ...simulator.validation import iso_stamp
from ...simulator.ytd_trade_source import ROOT_EMPTY, ROOT_MISSING
from ...trading.container.config import BotState, pushed_target_usd
from ...trading.scrumming.sizing import CLASS_CRYPTO
from ..main_tabs import indicator_panel_surface as panel
from ..main_tabs import simulator_tab_surface as sim
from ..main_tabs import trading_tab_surface as live
from ..main_tabs.asset_class_surface import venues_for_class
from ..main_tabs.main_window_surface import MAIN_THREAD_NAME, api_event_block
from . import sim_exchange_tab_surface as venue
from .sim_bot_status_table_surface import base_of, usd_rates

#: The Generate From YTD usage clause: ``YTD_SEAT_USAGE_LEAD``, then each seat source's count.
YTD_SEAT_USAGE_LEAD = "; settings: "
YTD_SEAT_USAGE_FORMATS = (
    (SEAT_FROM_RECORD, "{count} from the History data"),
    (SEAT_SAVED, "{count} from the bots' saved settings"),
    (SEAT_SAVED_MAJORITY, "{count} from the value most saved bots hold"),
    (SEAT_BUILT_IN, "{count} built in"),
)

logger = logging.getLogger("acervator.gui")

METHOD = "sim_trading.tab"

TAB_TITLE = sim.HEADING

#: The way-in buttons' height; they carry no glyph that would set it, so the
#: Qt fork names the height and the page reads it.
WAY_IN_BUTTON_HEIGHT_PX = 24

#: The text each way-in action draws, over every mode's two rows.
WAY_IN_TEXT = {
    row["action"]: row["text"] for rows in sim.ROWS_FOR_MODE.values() for row in rows
}

#: The Trading Gate Activity line for a way-in whose run has not landed.
WAY_IN_REFUSED_FORMAT = "{text} refused: {error}"

#: The way-in row above the exchange tab bar, at the corner's own margins and
#: spacing; the tab bar's corner holds nothing.
WAY_IN_ROW_LAYOUT = {"margins_px": [0, 0, 0, 0], "spacing_px": 2}

#: The Get Started card's children: the three mode buttons, then the run
#: mode's two way-ins where Live's card holds its add button.
PLACEHOLDER_ORDER = ["title", "mode_buttons", "way_in_buttons", "hint"]

#: The tab ask's key carrying a mode pressed on the card.
MODE_PARAM = "mode"

#: The replay layer's header row, at the panel header's own margins and the
#: panel column's spacing, read from ``indicator_panel_surface`` so the layer
#: buttons land at one corner under both layers.
REPLAY_HEADER_LAYOUT = {
    "margins_px": list(cast(list, panel.HEADER["margins_px"])),
    "spacing_px": int(cast(int, panel.CONTAINER["spacing_px"])),
}

#: The ask param carrying the pressed flip button's rect, in the layer stack's
#: coordinates, from either page module to the host.
FLIP_RECT_PARAM = "flip_rect"
FLIP_RECT_KEYS = ("x", "y", "width", "height")

LAYER_SPLITTER = {
    "orientation": "vertical",
    "handle_width_px": sim.HANDLE_WIDTH_PX,
    "children_collapsible": False,
    "children": ["vwap_view", "playback_view"],
    "sizes_px": list(sim.LAYER_SPLITTER_SIZES),
}

WAY_IN_PARAM = "way_in"
REPLAY_LAYER_PARAM = "replay_layer"

#: The Pause Console press on the page makes two asks: ``paused`` on the log
#: method through ``setPaused``, and ``activity_paused`` on this method.
LOG_PAUSED_PARAM = "paused"
ACTIVITY_PAUSED_PARAM = "activity_paused"

#: The Pause API Log press on the page asks ``api_paused`` on this method;
#: each block the API log writer pushes arrives as one of ``api_lines``.
API_PAUSED_PARAM = "api_paused"
API_LINES_PARAM = "api_lines"

#: The file under the runtime log directory an off-thread API entry is written
#: to instead of the pane, one file per day, as Live's writer names it.
THREAD_VIOLATION_FILE_FORMAT = "thread_violation_{day}.log"
THREAD_VIOLATION_LINE_FORMAT = (
    "[{now}] {handler} called on thread={current} (origin={origin}) "
    "— REFUSED to avoid Qt qFatal. Entry action={action}.\n"
)

ACTIONS = {
    "layer.way_in_button.clicked": "way_in",
    "layer.mode_button.clicked": "set_mode",
    "activity_pause_button.toggled": "toggle_activity_pause",
    "api_pause_button.toggled": "toggle_api_pause",
    "layer_button.clicked": "show_layer",
    "tablet_chooser.changed": "choose_tablet",
    "retrieve_button.clicked": "retrieve_tablet",
    "cycle_map_box.toggled": "toggle_cycle_map",
}

#: The replay layer's chooser change asks ``tablet`` with the chosen key; its
#: retrieval press asks ``retrieve_tablet``; the host pushes the layer's
#: state as ``replay``.
TABLET_PARAM = "tablet"
RETRIEVE_PARAM = "retrieve_tablet"
REPLAY_PARAM = "replay"
#: The Cycle Map box's press asks ``cycle_map`` with the box's new state.
CYCLE_MAP_PARAM = "cycle_map"

TABLET_LABEL_NAME = "sim-tablet-label"
TABLET_CHOOSER_NAME = "sim-tablet-chooser"
RETRIEVE_BUTTON_NAME = "sim-retrieve-button"
#: The replay layer's figures label, after the flip's seat, both hosts.
REPLAY_FIGURES_NAME = "sim-replay-figures"
#: The replay layer's line naming why its two windows draw nothing, both hosts.
REPLAY_REFUSAL_NAME = "sim-replay-refusal"
#: The figures label's one line; ``NO_RUN_TEXT`` with no fill held.
REPLAY_FIGURES_FORMAT = (
    "{bot_id} · {pairs} pair{plural} · distance mean {mean} · median {median} · "
    "improvement {improvement}"
)
PCT_FORMAT = "{value:+.2f}%"

#: The chooser's one width in both builds: the widest file key and the
#: no-tablet item fit, and the layer's header keeps room for the flip under a
#: monospace theme at the window's floor.
TABLET_CHOOSER_WIDTH_PX = 240

#: The Trading Gate Activity lines a tablet retrieval writes on both hosts.
RETRIEVAL_STARTED_FORMAT = (
    "Stone Tablet {key}: {verb} {asset}/{quote} {timeframe} candles on "
    "{exchange_id} from {since} to {until}."
)
RETRIEVAL_PROGRESS_FORMAT = (
    "Stone Tablet {key}: {rows} candles received, {first} to {last} ({ms:.0f} ms)."
)
RETRIEVAL_FINISHED_FORMAT = (
    "Stone Tablet {key}: {appended} candles appended over {chunks} chunk(s); "
    "{file} under {root}."
)
RETRIEVAL_REFUSED_FORMAT = (
    "Stone Tablet {key}: {exchange_id} refused after {chunks} chunk(s): {error}; "
    "{appended} candles appended, nothing more written."
)
RETRIEVAL_CURRENT_FORMAT = (
    "Stone Tablet {key} is current to {until}; nothing to retrieve."
)
RETRIEVAL_RUNNING_TEXT = "A Stone Tablet retrieval is in progress; wait for its line."
RETRIEVAL_NO_CHOICE_TEXT = "Choose a Stone Tablet on the replay layer first."
RETRIEVAL_VERB = {True: "Update", False: "Retrieve"}
RETRIEVAL_QUOTE = "USD"

#: The API Interaction Log entry one venue call records, in Live's fields.
RETRIEVAL_ACTION_FORMAT = TABLET_ACTION + " {key}"
RETRIEVAL_REASON_FORMAT = (
    "Get {limit} candles ({timeframe}) for {symbol} since {since} for the "
    "Stone Tablet {verb} of {key}; asked now because {cause}"
)
#: Why a retrieval's venue call is asked now: a press on the replay layer, or
#: the Portfolio Battery reading a tablet before its first walk.
RETRIEVAL_PRESS_CAUSE = (
    "a Retrieve or Update press on the replay layer started this walk"
)
RETRIEVAL_BATTERY_CAUSE = (
    "the Portfolio Battery reads this tablet before its first walk"
)
RETRIEVAL_RESULT_FORMAT = "{rows} candles received, latest close={close}"
RETRIEVAL_NO_DATA_TEXT = "No data"
RETRIEVAL_ERROR_RESULT_FORMAT = "refused: {error}"
RETRIEVAL_DATA_USAGE_FORMAT = (
    "Appended to Stone Tablet {file} under {root}; the VWAP window and the "
    "Replay chart redraw from it"
)
RETRIEVAL_ERROR_USAGE_TEXT = "Nothing written"

#: The API Interaction Log entry one Generate From YTD read records, in
#: Live's fields; ``YTD_ACTION`` is the whole action.
YTD_REASON_FORMAT = "Read the History data for {exchange} - Generate From YTD"
YTD_RESULT_FORMAT = "{fills} fills read from {files} file(s): {names}"
YTD_DATA_USAGE_FORMAT = "Generated {bots} bot(s) on the Scrumming Bots table"
YTD_NOTHING_GENERATED_TEXT = "Nothing generated"
YTD_MISSING_USAGE_FORMAT = "; {count} market file(s) could not be read"
YTD_KINDLESS_USAGE_FORMAT = "; {count} bot(s) with no gate row not generated"
YTD_UNBOOKED_USAGE_FORMAT = "; {count} market file(s) hold fills no bot booked"


def clear_fleet_button() -> dict:
    """The way-in row's Clear Fleet button, at the way-in buttons' size."""
    return {
        "action": sim.CLEAR_FLEET_ACTION,
        "text": sim.CLEAR_FLEET_TEXT,
        "tooltip": sim.ACTION_TOOLTIPS[sim.CLEAR_FLEET_ACTION],
        "accessible_name": sim.button_name(sim.CLEAR_FLEET_ACTION),
        "minimum_width_px": live.ADD_BUTTON_MIN_WIDTH_PX,
        "minimum_height_px": WAY_IN_BUTTON_HEIGHT_PX,
    }


def start_run_button() -> dict:
    """The way-in row's Start Run button, at the way-in buttons' size."""
    return {
        "action": sim.START_RUN_ACTION,
        "text": sim.START_RUN_TEXT,
        "tooltip": sim.ACTION_TOOLTIPS[sim.START_RUN_ACTION],
        "accessible_name": sim.button_name(sim.START_RUN_ACTION),
        "minimum_width_px": live.ADD_BUTTON_MIN_WIDTH_PX,
        "minimum_height_px": WAY_IN_BUTTON_HEIGHT_PX,
    }


#: The way-in action of Validation's Push to Back Test button.
PUSH_TO_BACK_TEST_ACTION = "push_to_back_test"
PUSH_TO_BACK_TEST_TOOLTIP = (
    "Runs one proposal of the finished Validation run as a Validation Directed "
    "Back Test."
)


def push_to_back_test_button() -> dict:
    """The way-in row's Push to Back Test button under ``PUSH_TO_BACK_TEST_ACTION``, at the way-in buttons' size."""
    from ...simulator.directed_back_test import PUSH_TEXT

    return {
        "action": PUSH_TO_BACK_TEST_ACTION,
        "text": PUSH_TEXT,
        "tooltip": PUSH_TO_BACK_TEST_TOOLTIP,
        "accessible_name": sim.button_name(PUSH_TO_BACK_TEST_ACTION),
        "minimum_width_px": live.ADD_BUTTON_MIN_WIDTH_PX,
        "minimum_height_px": WAY_IN_BUTTON_HEIGHT_PX,
    }


#: The way-in action of Back Test's Save Back Test Configuration button.
SAVE_CONFIGURATION_ACTION = "save_back_test_configuration"
SAVE_CONFIGURATION_TOOLTIP = (
    "Saves the bots on show, their Smart Wires, the price paths and the noise as "
    "a named Back Test Configuration that Start Run can run again."
)


def save_configuration_button() -> dict:
    """The way-in row's Save Back Test Configuration button under ``SAVE_CONFIGURATION_ACTION``, at the way-in buttons' size."""
    from ...simulator.back_test_configurations import SAVE_TEXT

    return {
        "action": SAVE_CONFIGURATION_ACTION,
        "text": SAVE_TEXT,
        "tooltip": SAVE_CONFIGURATION_TOOLTIP,
        "accessible_name": sim.button_name(SAVE_CONFIGURATION_ACTION),
        "minimum_width_px": live.ADD_BUTTON_MIN_WIDTH_PX,
        "minimum_height_px": WAY_IN_BUTTON_HEIGHT_PX,
    }


#: The buttons each mode's way-in row draws after ``start_run_button``.
AFTER_START_BUTTONS = {
    sim.MODE_VALIDATION: push_to_back_test_button,
    sim.MODE_BACK_TEST: save_configuration_button,
}


def way_in_buttons(mode: str = sim.MODES[0], held: int = 0) -> list:
    """The way-in row's buttons as the page draws them, while ``held``
    records are held: ``clear_fleet_button`` first, then the ways in
    ``mode`` offers from ``sim.reserved_rows``, then ``start_run_button``,
    then the ``AFTER_START_BUTTONS`` button ``mode`` names;
    an empty list with nothing held, so the row is absent and the card shows."""
    if int(held or 0) <= 0:
        return []
    after = AFTER_START_BUTTONS.get(mode)
    trailing = [after()] if after is not None else []
    return (
        [clear_fleet_button()]
        + [
            {
                "action": row["action"],
                "text": row["text"],
                "tooltip": sim.ACTION_TOOLTIPS[row["action"]],
                "accessible_name": row["button_name"],
                "minimum_width_px": live.ADD_BUTTON_MIN_WIDTH_PX,
                "minimum_height_px": WAY_IN_BUTTON_HEIGHT_PX,
            }
            for row in sim.reserved_rows(mode)
        ]
        + [start_run_button()]
        + trailing
    )


def way_in_refused_line(action: str, error: Any) -> str:
    """The Trading Gate Activity line for ``action`` refused with ``error``: the
    button's text over the ``SendRefused`` ``FleetSource`` raised."""
    return WAY_IN_REFUSED_FORMAT.format(
        text=WAY_IN_TEXT.get(action, action), error=error
    )


#: The Trading Gate Activity lines Import Live Fleet writes on both hosts.
IMPORTED_FORMAT = "Imported {count} bot(s) from {file} on {exchange}."
NO_STORED_BOT_FORMAT = "{file} holds no bot to import."
IMPORT_CANCELLED_TEXT = "Import Live Fleet cancelled."

#: The exchange chooser: Live's one-question dialog holding the bot wizard's
#: ``Exchange:`` row, at the dialog width Live gives Configure Profit Wire.
EXCHANGE_CHOICE_TITLE = sim.IMPORT_LIVE_FLEET_TEXT
EXCHANGE_CHOICE_ROW_LABEL = "Exchange:"
EXCHANGE_CHOICE_MIN_WIDTH_PX = 350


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


#: The Trading Gate Activity lines a Push to Sim writes on both hosts.
PUSH_NO_CANDIDATE_TEXT = "Push to Sim: the candidate names no asset; nothing pushed."
PUSH_NO_VENUE_TEXT = (
    "Push to Sim refused: the candidate names no venue its markets were read "
    "from, so no tape is chosen. The run mode is unchanged."
)
PUSH_NO_TABLET_FORMAT = (
    "Push to Sim refused: no Stone Tablet on {venue} names {assets}, so Back "
    "Test has no tape to walk. The run mode is unchanged."
)
PUSH_HELD_FORMAT = "Pushed {count} bot(s) to Back Test: {assets}."
PUSH_WIRED_FORMAT = "Wired {count} of them: {wires}."
PUSH_WIRE_FORMAT = "{source} to {target} at {pct:.1f}%"
PUSH_NO_SIM_TAB_TEXT = (
    "Push to Sim refused: the Sim tab did not build. The run mode is unchanged."
)
PUSH_IN_FLIGHT_TEXT = (
    "Push to Sim refused: a run is in flight, so the run mode did not move to "
    "Back Test. Nothing was pushed."
)

#: Why one market of a pushed candidate names no Target Balance a bot can
#: trade, and the refusal the whole push answers with. Both carry the wording
#: the Paper half of the same press writes.
PUSH_TARGET_FORMAT = "{asset}: {target} is not a Target Balance a bot can trade"
PUSH_TARGET_REFUSED_FORMAT = (
    "Push to Sim refused: {count} market(s) name no usable Target Balance: "
    "{reasons}. Nothing was pushed and the run mode is unchanged."
)

#: Why one wire of a pushed topology cannot be delivered, and the refusal the
#: whole push answers with. Each mirrors a check ``register_wire`` makes.
PUSH_WIRE_UNNAMED_TEXT = "a wire naming no source or no target"
PUSH_WIRE_UNHELD_FORMAT = "{source} to {target}: nothing was pushed for {asset}"
PUSH_WIRE_SELF_FORMAT = (
    "{source} to {target}: both ends are the one bot pushed for {source}"
)
PUSH_WIRE_TWICE_FORMAT = (
    "{source} to {target} is named twice, and one pair holds one rate"
)
PUSH_WIRE_RATE_FORMAT = "{source} to {target}: {pct} is not a rate in (0, 100]"
PUSH_WIRE_REFUSED_FORMAT = (
    "Push to Sim refused: {count} wire(s) of this topology cannot be "
    "delivered: {reasons}. Nothing was pushed and the run mode is unchanged."
)


def tablet_venues(entries: Any, venue: Any = "") -> dict[str, tuple]:
    """Per asset a Stone Tablet manifest names on ``venue``, its newest entry's
    ``(exchange_id, timeframe)``; an empty ``venue`` reads every venue's.

    One asset can hold several tablets, and the latest ``last_ts_ms`` wins.
    """
    named = str(venue or "")
    found: dict[str, tuple] = {}
    newest: dict[str, int] = {}
    for entry in entries or []:
        asset = str(getattr(entry, "asset", "") or "").upper()
        if not asset:
            continue
        if named and str(getattr(entry, "exchange_id", "") or "") != named:
            continue
        stamp = int(getattr(entry, "last_ts_ms", 0) or 0)
        if asset in newest and newest[asset] >= stamp:
            continue
        newest[asset] = stamp
        found[asset] = (
            str(getattr(entry, "exchange_id", "") or ""),
            str(getattr(entry, "timeframe", "") or ""),
        )
    return found


def push_payload(candidate: Any) -> tuple:
    """``(bots, wires)`` of one pushed candidate.

    Both producers answer ``{"bots", "wires"}``, and anything else reads as no
    bot and no wire, which ``push_configs`` refuses as naming no asset; a
    mapping under either key reads as no row through ``_row_list``, never as a
    list of its own keys.
    """
    held = candidate if isinstance(candidate, dict) else {}
    return _row_list(held.get("bots")), _row_list(held.get("wires"))


def _row_list(held: Any) -> list:
    """``held`` as a list of payload rows; a mapping, a string and anything
    outside a list or a tuple all read as no row."""
    return list(held) if isinstance(held, (list, tuple)) else []


def _row(held: Any) -> dict:
    """``held`` as one payload row; a row that is not a dict reads as an empty
    one, which names no asset and no wire end."""
    return held if isinstance(held, dict) else {}


def push_configs(candidates: Any, entries: Any, venue: Any = "") -> tuple:
    """``(configs, missing, refused)`` for one pushed candidate's symbols on
    ``venue``.

    Each candidate is ``{"symbol", "target_usd"}``; a symbol whose ``base_of``
    asset ``tablet_venues`` names becomes a ``pushed_config`` on that tablet's
    timeframe at its ``pushed_target_usd`` figure, an asset named twice is
    passed over, an asset whose Target Balance ``pushed_target_usd`` refuses is
    returned in ``refused``, and every other asset in ``missing``, each list
    refusing the push whole.
    """
    named = str(venue or "")
    venues = tablet_venues(entries, named) if named else {}
    configs: list[dict] = []
    missing: list[str] = []
    refused: list[str] = []
    seen: set[str] = set()
    for candidate in candidates or []:
        row = _row(candidate)
        asset = base_of(row.get("symbol"))
        if not asset or asset in seen:
            continue
        seen.add(asset)
        if not named:
            missing.append(asset)
            continue
        target_usd = pushed_target_usd(row.get("target_usd"))
        if target_usd is None:
            refused.append(
                PUSH_TARGET_FORMAT.format(asset=asset, target=row.get("target_usd"))
            )
            continue
        held = venues.get(asset)
        if held is None:
            missing.append(asset)
            continue
        exchange_id, timeframe = held
        configs.append(pushed_config(asset, exchange_id, timeframe, target_usd))
    return configs, missing, refused


def push_refused_line(missing: Any, venue: Any = "") -> str:
    """The Trading Gate Activity line for ``missing`` assets on ``venue``, or
    for no venue."""
    named = [str(one) for one in (missing or []) if str(one)]
    if not named:
        return PUSH_NO_CANDIDATE_TEXT
    if not str(venue or ""):
        return PUSH_NO_VENUE_TEXT
    return PUSH_NO_TABLET_FORMAT.format(venue=venue, assets=", ".join(sorted(named)))


def push_target_refused_line(reasons: Any) -> str:
    """The Trading Gate Activity line for a push whose markets ``push_configs`` refused
    a Target Balance for, listing each reason."""
    named = [str(one) for one in (reasons or []) if str(one)]
    return PUSH_TARGET_REFUSED_FORMAT.format(count=len(named), reasons="; ".join(named))


def push_held_line(configs: Any) -> str:
    """The Trading Gate Activity line for the bots a push held under Back Test."""
    held = [str((one or {}).get("symbol") or "") for one in (configs or [])]
    named = [one for one in held if one]
    return PUSH_HELD_FORMAT.format(count=len(named), assets=", ".join(named))


def undeliverable_wires(wires: Any, configs: Any) -> list:
    """One line per wire of a pushed topology that cannot be registered over
    ``configs``, and an empty list when every wire travels.

    A wire is undeliverable when ``push_configs`` built no config for one of
    its assets, when both its ends name the one asset, when ``wires`` names one
    pair twice, or when its ``pct`` is outside the ``0 < pct <= 100`` range
    ``SimWireManager.register_wire`` takes.
    """
    held = {str(_row(one).get("target_asset") or "").upper() for one in (configs or [])}
    out: list = []
    named: set = set()
    for wire in wires or []:
        row = _row(wire)
        source = str(row.get("source_asset") or "").upper()
        target = str(row.get("target_asset") or "").upper()
        if not source or not target:
            out.append(PUSH_WIRE_UNNAMED_TEXT)
            continue
        if source == target:
            out.append(PUSH_WIRE_SELF_FORMAT.format(source=source, target=target))
            continue
        if (source, target) in named:
            out.append(PUSH_WIRE_TWICE_FORMAT.format(source=source, target=target))
            continue
        named.add((source, target))
        absent = [one for one in (source, target) if one not in held]
        if absent:
            out.append(
                PUSH_WIRE_UNHELD_FORMAT.format(
                    source=source, target=target, asset=absent[0]
                )
            )
            continue
        pct = row.get("pct")
        if not _is_wire_rate(pct):
            out.append(
                PUSH_WIRE_RATE_FORMAT.format(source=source, target=target, pct=pct)
            )
    return out


def _is_wire_rate(pct: Any) -> bool:
    """Whether ``pct`` reads as a real number in ``0 < pct <= 100``, the range
    ``SimWireManager.register_wire`` accepts.

    A bool and any value outside ``int``, ``float`` and ``str`` read as no
    rate, so no ``__float__`` of a pushed wire's own is ever called by
    ``undeliverable_wires``.
    """
    if isinstance(pct, bool) or not isinstance(pct, (int, float, str)):
        return False
    try:
        rate = float(pct)
    except (TypeError, ValueError, OverflowError):
        return False
    return math.isfinite(rate) and 0.0 < rate <= 100.0


def push_wire_refused_line(reasons: Any) -> str:
    """The Trading Gate Activity line for a push whose wires ``undeliverable_wires``
    named, listing each reason."""
    named = [str(one) for one in (reasons or []) if str(one)]
    return PUSH_WIRE_REFUSED_FORMAT.format(count=len(named), reasons="; ".join(named))


def push_wired_line(registered: Any) -> str:
    """The Trading Gate Activity line for the wires a push registered between the bots
    it held, each as ``PUSH_WIRE_FORMAT``."""
    rows = [
        PUSH_WIRE_FORMAT.format(
            source=str((one or {}).get("source_asset") or ""),
            target=str((one or {}).get("target_asset") or ""),
            pct=float((one or {}).get("pct") or 0.0),
        )
        for one in (registered or [])
    ]
    return PUSH_WIRED_FORMAT.format(count=len(rows), wires=", ".join(rows))


def register_pushed_wires(manager: Any, wires: Any, bot_ids: Any) -> list:
    """Register each of ``wires`` on ``manager`` between the pushed bot ids
    ``bot_ids`` names per asset, and answer the wire rows that applied.

    ``undeliverable_wires`` has already refused every wire this cannot place,
    so a short answer says a wire ``register_wire`` was expected to take was
    declined and the count the push reports falls below the wire count.
    """
    ids = {str(key).upper(): str(value) for key, value in (bot_ids or {}).items()}
    out: list = []
    for wire in wires or []:
        row = _row(wire)
        source_asset = str(row.get("source_asset") or "").upper()
        target_asset = str(row.get("target_asset") or "").upper()
        source_id = ids.get(source_asset, "")
        target_id = ids.get(target_asset, "")
        if not source_id or not target_id:
            continue
        pct = float(row.get("pct") or 0.0)
        answer = manager.register_wire(source_id, target_id, pct)
        if not answer.get("applied"):
            logger.warning(
                "push to sim: %s to %s was declined: %s",
                source_asset,
                target_asset,
                answer.get("reason", ""),
            )
            continue
        out.append(
            {
                "source_asset": source_asset,
                "target_asset": target_asset,
                "pct": pct,
            }
        )
    return out


#: The Trading Gate Activity lines Generate From YTD writes on both hosts.
GENERATED_FORMAT = (
    "Generated {count} bot(s) from {files} History file(s) on {exchange}."
)
NO_TARGET_FORMAT = "{count} of them hold no Target Balance in the History data."
GENERATE_CANCELLED_TEXT = "Generate From YTD cancelled."
YTD_ROOT_MISSING_FORMAT = "No History data folder at {path}."
YTD_ROOT_EMPTY_FORMAT = "{path} holds no market file of the History data."
YTD_NO_PAIR_FORMAT = "The History data under {path} names no market."
YTD_FILE_MISSING_FORMAT = (
    "{file} of the History data could not be read; {symbol} on {exchange} "
    "not generated."
)

#: ``YtdTradeSource.root_state`` answers keyed to the line each one writes.
YTD_ROOT_LINE_FORMATS = {
    ROOT_MISSING: YTD_ROOT_MISSING_FORMAT,
    ROOT_EMPTY: YTD_ROOT_EMPTY_FORMAT,
}


def ytd_root_line(state: str, path: Any) -> str:
    """The Trading Gate Activity line for a ``root_state`` that is not ``ROOT_READY``,
    naming ``path``; empty for ``ROOT_READY``."""
    line_format = YTD_ROOT_LINE_FORMATS.get(str(state))
    if line_format is None:
        return ""
    return line_format.format(path=path)


def ytd_no_pair_line(path: Any) -> str:
    """The Trading Gate Activity line for History data under ``path`` naming no market."""
    return YTD_NO_PAIR_FORMAT.format(path=path)


def ytd_file_missing_line(entry: Any) -> str:
    """The Trading Gate Activity line for a market ``entry`` whose file could not be read."""
    return YTD_FILE_MISSING_FORMAT.format(
        file=entry.file,
        symbol=entry.symbol,
        exchange=entry.exchange_id,
    )


def generated_line(count: int, files: int, exchange_id: Any) -> str:
    """The Trading Gate Activity line for ``count`` records held from ``files`` History
    files on ``exchange_id``."""
    return GENERATED_FORMAT.format(
        count=int(count), files=int(files), exchange=exchange_id
    )


def no_target_line(count: int) -> str:
    """The Trading Gate Activity line for ``count`` generated records holding no Target
    Balance."""
    return NO_TARGET_FORMAT.format(count=int(count))


#: The portfolio chooser: ``Portfolio:``, ``Span:`` and ``Venue:`` rows in one dialog.
PORTFOLIO_CHOICE_TITLE = sim.RUN_PORTFOLIO_TEXT
EVERY_PORTFOLIO_CHOICE_TITLE = sim.RUN_EVERY_PORTFOLIO_TEXT
PORTFOLIO_CHOICE_ROW_LABEL = sim.PORTFOLIO_LABEL_TEXT
SPAN_CHOICE_ROW_LABEL = sim.SPAN_LABEL_TEXT
VENUE_CHOICE_ROW_LABEL = "Venue:"
NO_VENUE_CHOICE_TEXT = "No venue"
PORTFOLIO_PROMPT_TEXT = (
    "Choose the historical portfolio, the span and the crypto venue."
)
EVERY_PORTFOLIO_PROMPT_TEXT = (
    "Choose the span and the crypto venue every historical portfolio runs over."
)
PORTFOLIO_OPTION_FORMAT = "{name} — {count} symbols: {description}"

#: The Trading Gate Activity lines the Portfolio Battery writes on both hosts.
BATTERY_STARTED_FORMAT = (
    "Portfolio Battery: {subject} over {span}; {bots} bot(s) {origins}; "
    "budget ${budget:,.2f}, the sum of their Target Balances."
)
#: How a plan's per-portfolio origin, ``BATTERY_ORIGIN`` or ``HELD_FLEET``,
#: is spelled on the started line.
BATTERY_ORIGIN_TEXT = {
    BATTERY_ORIGIN: "generated at ${default:,.2f} times each portfolio's mix share",
    portfolio_battery.HELD_FLEET: (
        "loaded from the held fleet at their own Target Balances"
    ),
}
BATTERY_CANCELLED_TEXT = "Portfolio Battery cancelled."
BATTERY_RUNNING_TEXT = "A Portfolio Battery run is in progress; wait for its report."
BATTERY_FAILED_FORMAT = "Portfolio Battery failed: {error}"
EVERY_PORTFOLIO_SUBJECT = "every portfolio"


def portfolio_choice_options(portfolios: Any) -> list:
    """One ``{name, display_name}`` entry per name in ``portfolios``, captioned
    with its symbol count and description through ``PORTFOLIO_OPTION_FORMAT``."""
    return [
        {
            "name": str(name),
            "display_name": PORTFOLIO_OPTION_FORMAT.format(
                name=name,
                count=len(portfolios[name].symbols),
                description=portfolios[name].description or "no description",
            ),
        }
        for name in sorted(portfolios)
    ]


def span_choice_options(spans: Any) -> list:
    """One ``{span, display_name}`` entry per label in ``spans``, in order."""
    return [{"span": str(one), "display_name": str(one)} for one in spans]


def battery_venue_options() -> list:
    """``NO_VENUE_CHOICE_TEXT`` under an empty ``exchange_id``, then
    ``exchange_choice_options`` over each venue ``venues_for_class`` names for
    ``CLASS_CRYPTO``, sorted."""
    offered = sorted(str(one) for one in venues_for_class(CLASS_CRYPTO) if one)
    return [
        {"exchange_id": "", "display_name": NO_VENUE_CHOICE_TEXT},
        *exchange_choice_options(offered),
    ]


def held_venue(bots: Any) -> str:
    """The venue most ``bots`` whose asset ``is_crypto`` sit on, the lowest id on a
    tie, else empty."""
    counts: dict[str, int] = {}
    for bot in bots or ():
        venue_id = str(getattr(bot, "exchange_id", "") or "")
        if venue_id and is_crypto(str(getattr(bot, "asset", "") or "")):
            counts[venue_id] = counts.get(venue_id, 0) + 1
    if not counts:
        return ""
    return min(counts, key=lambda one: (-counts[one], one))


def battery_started_line(
    subject: str, span: str, bots: int, origins: Any, budget_usd: float
) -> str:
    """The Trading Gate Activity line for a Battery press: ``subject`` over ``span``,
    ``bots`` counted, each origin word in ``origins`` spelled through
    ``BATTERY_ORIGIN_TEXT`` and ``budget_usd``."""
    spelled = " and ".join(
        BATTERY_ORIGIN_TEXT.get(str(one), str(one)).format(
            default=portfolio_battery.DEFAULT_TARGET_USD
        )
        for one in origins
    )
    return BATTERY_STARTED_FORMAT.format(
        subject=subject,
        span=span,
        bots=int(bots),
        origins=spelled or "none",
        budget=float(budget_usd),
    )


def battery_failed_line(error: Any) -> str:
    """The Trading Gate Activity line for a Battery run that raised ``error``."""
    return BATTERY_FAILED_FORMAT.format(error=error)


#: The lines the Battery's per-portfolio slots and its Stop write.
BATTERY_LOADED_FORMAT = (
    "Portfolio {name} loaded: {bots} bot(s) on {venues}, budget ${budget:,.2f}, "
    "the sum of their Target Balances; the walk starts."
)
BATTERY_CLEARED_FORMAT = "Portfolio {name} cleared; the next portfolio loads."
BATTERY_STOPPING_FORMAT = (
    "Portfolio Battery stopping at Stop on bot {bot_id}; the partial report follows."
)


def battery_loaded_line(name: str, bots: Any, budget_usd: float = 0.0) -> str:
    """The Trading Gate Activity line ``_battery_portfolio_started`` writes: ``name``,
    how many of ``bots`` were held, the venues they sit on and ``budget_usd``,
    the sum of their Target Balances."""
    venues = sorted({str(bot.exchange_id) for bot in bots})
    return BATTERY_LOADED_FORMAT.format(
        name=name,
        bots=len(list(bots)),
        venues=", ".join(venues) or "no venue",
        budget=float(budget_usd),
    )


def battery_cleared_line(name: str) -> str:
    """The Trading Gate Activity line ``_battery_portfolio_finished`` writes when it
    clears ``name``'s fleet before the next portfolio."""
    return BATTERY_CLEARED_FORMAT.format(name=name)


def battery_stopping_line(bot_id: Any) -> str:
    """The Trading Gate Activity line written when Stop on ``bot_id`` asks the Battery
    to end."""
    return BATTERY_STOPPING_FORMAT.format(bot_id=bot_id)


#: The lines Start Run and Stop write in Validation, whose run covers the venue page's
#: scrumming bots, and in Back Test, whose run covers every bot of the page.
RUN_MODES = (sim.MODE_VALIDATION, sim.MODE_BACK_TEST)
RUN_STARTED_FORMAT = "{mode} started on {exchange} over {bots} bot(s); {funding}."
RUN_FUNDING_TEXT = {
    sim.MODE_VALIDATION: (
        "budget ${budget:,.2f}, the sum of the held Target Balances; each bot "
        "opens at its first recorded fill holding its Target Balance in units"
    ),
    sim.MODE_BACK_TEST: "each fold spends its own scrum proceeds",
}
RUN_NO_BOT_FORMAT = "{mode}: no {kind}bot is held on {exchange}; nothing started."
#: The kind of bot ``RUN_NO_BOT_FORMAT`` names for a mode whose run covers one kind only.
RUN_BOT_KIND = {sim.MODE_VALIDATION: "scrumming "}
RUN_IN_FLIGHT_FORMAT = (
    "A {mode} run is in flight over {bots} bot(s); Stop on one of its rows ends "
    "it, and {command} waits for it."
)
RUN_STOPPING_FORMAT = (
    "{mode} run stopping at Stop on bot {bot_id}; the partial report follows."
)
RUN_FAILED_FORMAT = "{mode} failed: {error}"

#: How often the rows redraw while a walk writes the held records: Live's
#: dashboard interval, ``MainWindow._timer.start(2000)``.
STATS_REDRAW_MS = 2000

#: The Trading Gate Activity lines a walk's opening and closing snapshots write.
WALK_STARTED_FORMAT = (
    "{bot_id} walking {symbol} {timeframe} from {candle}: target ${target:,.2f}, "
    "{units} units at ${price}."
)
WALK_ENDED_FORMAT = (
    "{bot_id} walk ended at {candle}: {trades} fill(s), target ${target_open:,.2f} "
    "to ${target_end:,.2f}, position ${position:,.2f}, {tranches} fold tranche(s) queued."
)

#: The signal a Start Run press emits through ``signal_contract``: the press,
#: whose count of the venue's run rows reading ``running`` after must
#: equal the run's bot count on ``START_OUTCOME_STARTED`` under Validation and
#: the count before otherwise; a Back Test row moves when its bot's first figures arrive.
START_PRESSED_SIGNAL = "sim.run.start_pressed"
START_OUTCOME_STARTED = "started"
START_OUTCOME_IN_FLIGHT = "refused_in_flight"
START_OUTCOME_NO_BOT = "no_bot"
START_OUTCOME_CANCELLED = "cancelled"


def rows_running(bots: Any) -> int:
    """How many of ``bots`` carry ``BotState.RUNNING`` as their ``state``."""
    return sum(1 for one in bots if one.state == BotState.RUNNING.value)


#: The sentence the Back Test's started line adds from ``user_back_test.tape_cost``:
#: the seated bots, their tablets' candles and files, the Extractors, then each bot
#: with no 5-minute tablet, by name.
BACK_TEST_COST_FORMAT = (
    " {seated} bot(s) read {candles:,} 5-minute candle(s) in {files} Stone Tablet "
    "file(s){extractors}{absent}."
)
BACK_TEST_EXTRACTORS_FORMAT = (
    "; {count} Extractor bot(s) read the tablet of each market quoted in their "
    "base currency"
)
BACK_TEST_ABSENT_FORMAT = "; {count} bot(s) with no 5-minute tablet: {names}"


def back_test_cost_text(cost: Any) -> str:
    """``BACK_TEST_COST_FORMAT`` over a ``TapeCost``, with its
    ``BACK_TEST_EXTRACTORS_FORMAT`` and ``BACK_TEST_ABSENT_FORMAT`` clauses where
    ``cost.extractors`` and ``cost.absent`` hold a bot."""
    absent = list(cost.absent)
    return BACK_TEST_COST_FORMAT.format(
        seated=int(cost.seated),
        candles=int(cost.candles),
        files=int(cost.files),
        extractors=(
            BACK_TEST_EXTRACTORS_FORMAT.format(count=int(cost.extractors))
            if cost.extractors
            else ""
        ),
        absent=(
            BACK_TEST_ABSENT_FORMAT.format(count=len(absent), names=", ".join(absent))
            if absent
            else ""
        ),
    )


def run_started_line(
    mode: str, exchange_id: Any, bots: int, budget_usd: float, cost: Any = None
) -> str:
    """The Trading Gate Activity line for a Start in ``mode``: the exchange, the bot
    count and the mode's funding through ``RUN_FUNDING_TEXT``, the Validation
    text carrying ``budget_usd``, and ``back_test_cost_text`` over ``cost``
    when one is handed."""
    line = RUN_STARTED_FORMAT.format(
        mode=sim.MODE_TEXT.get(mode, mode),
        exchange=exchange_id,
        bots=int(bots),
        funding=RUN_FUNDING_TEXT.get(mode, "").format(budget=float(budget_usd)),
    )
    if cost is not None:
        line += back_test_cost_text(cost)
    return line


def wire_manager_of(rows: Any) -> Any:
    """A ``SimWireManager`` of a run's ``WireRows``: ``rows.wires`` through ``import_wires``, then ``rows.ledgers`` through ``import_ledgers``."""
    from ...simulator.sim_wire import SimWireManager

    manager = SimWireManager()
    manager.import_wires([dict(one) for one in rows.wires])
    manager.import_ledgers([dict(one) for one in rows.ledgers])
    return manager


def run_no_bot_line(mode: str, exchange_id: Any) -> str:
    """The Trading Gate Activity line for a Start in ``mode`` on a page holding no
    bot the mode's run covers, named through ``RUN_BOT_KIND``."""
    return RUN_NO_BOT_FORMAT.format(
        mode=sim.MODE_TEXT.get(mode, mode),
        kind=RUN_BOT_KIND.get(mode, ""),
        exchange=exchange_id,
    )


def run_in_flight_line(mode: str, bots: int, command: str) -> str:
    """The Trading Gate Activity line for a bar press other than Stop on a run row
    while a run in ``mode`` is in flight."""
    return RUN_IN_FLIGHT_FORMAT.format(
        mode=sim.MODE_TEXT.get(mode, mode), bots=int(bots), command=str(command)
    )


def walk_started_line(snapshot: Any) -> str:
    """``WALK_STARTED_FORMAT`` over a walk's opening ``BotStatsSnapshot``: the
    bot, the pair, the timeframe, the opening candle, the target, the units
    and the price it opened at."""
    stats = snapshot.stats
    saved = snapshot.scrumming_state
    units = sum(float(lot.get("units", 0) or 0) for lot in saved.get("main_lots") or [])
    return WALK_STARTED_FORMAT.format(
        bot_id=snapshot.bot_id,
        symbol=snapshot.symbol,
        timeframe=snapshot.timeframe or "",
        candle=iso_stamp(snapshot.ts_ms),
        target=float(saved.get("target_balance", 0.0) or 0.0),
        units=f"{units:.6f}",
        price=fmt_price_coerced(stats.get("current_price", 0.0)),
    )


def walk_ended_line(snapshot: Any) -> str:
    """``WALK_ENDED_FORMAT`` over a walk's closing ``BotStatsSnapshot``: the
    bot, the last candle, the fills, the target's path, the position and the
    tranches left queued."""
    stats = snapshot.stats
    saved = snapshot.scrumming_state
    return WALK_ENDED_FORMAT.format(
        bot_id=snapshot.bot_id,
        candle=iso_stamp(snapshot.ts_ms),
        trades=int(stats.get("total_trades", 0) or 0),
        target_open=float(saved.get("anchor_target_balance", 0.0) or 0.0),
        target_end=float(saved.get("target_balance", 0.0) or 0.0),
        position=float(stats.get("position_value", 0.0) or 0.0),
        tranches=len(saved.get("fold_tranches") or []),
    )


def run_stopping_line(mode: str, bot_id: Any) -> str:
    """The Trading Gate Activity line written when Stop on ``bot_id`` asks a run in
    ``mode`` to end."""
    return RUN_STOPPING_FORMAT.format(mode=sim.MODE_TEXT.get(mode, mode), bot_id=bot_id)


def run_failed_line(mode: str, error: Any) -> str:
    """The Trading Gate Activity line for a run in ``mode`` that raised ``error``."""
    return RUN_FAILED_FORMAT.format(mode=sim.MODE_TEXT.get(mode, mode), error=error)


#: Clear Fleet's box, in Live's ``Delete Bot`` shape, and its Trading Gate Activity
#: lines on both hosts.
CLEAR_FLEET_BOX_TITLE = sim.CLEAR_FLEET_TEXT
CLEAR_FLEET_QUESTION_FORMAT = (
    "Clear the {mode} fleet of {count} bot(s) on {venues}? This cannot be undone."
)
CLEARED_FORMAT = "Cleared {count} bot(s) on {venues}; the {mode} fleet is empty."
CLEAR_CANCELLED_TEXT = "Clear Fleet cancelled."
NOTHING_HELD_TEXT = "No fleet is held; nothing to clear."
FLEET_CLEARED_NOTICE = "Fleet cleared"

#: The two signals a Clear Fleet press emits through ``signal_contract``: the
#: press, whose held count after must move only on ``CLEAR_OUTCOME_CLEARED``,
#: and the clear, after which nothing is held and no venue is seated.
CLEAR_PRESSED_SIGNAL = "sim.fleet.clear_pressed"
CLEARED_SIGNAL = "sim.fleet.cleared"
CLEAR_OUTCOME_CLEARED = "cleared"
CLEAR_OUTCOME_CANCELLED = "cancelled"
CLEAR_OUTCOME_NOTHING_HELD = "nothing_held"
CLEAR_OUTCOME_IN_FLIGHT = "refused_in_flight"

#: The signal a mode press emits through ``signal_contract``: the mode in
#: force with its held count and venues, against the pressed mode's own.
MODE_SHOWN_SIGNAL = "sim.fleet.mode_shown"
MODE_OUTCOME_SHOWN = "shown"
MODE_OUTCOME_IN_FLIGHT = "refused_in_flight"
MODE_OUTCOME_UNKNOWN = "unknown_mode"
MODE_SHOWN_FORMAT = "{mode} fleet shown: {count} bot(s) on {venues}."


def mode_shown_line(mode: str, count: int, venues: Any) -> str:
    """The Trading Gate Activity line for the fleet of ``mode`` drawn with ``count``
    records on ``venues``."""
    return MODE_SHOWN_FORMAT.format(
        mode=sim.MODE_TEXT.get(mode, mode), count=int(count), venues=venues_text(venues)
    )


def mode_shown_expected(mode: str, held_by_mode: Any) -> dict:
    """The ``MODE_SHOWN_SIGNAL`` row's ``expected`` for a press on ``mode``:
    the mode with its ``held`` count and ``venues`` off ``held_by_mode``."""
    entry = held_by_mode.get(mode) if isinstance(held_by_mode, dict) else None
    entry = entry if isinstance(entry, dict) else {}
    return {
        "mode": mode,
        "held": int(entry.get("held") or 0),
        "venues": list(entry.get("venues") or []),
    }


#: The signal a flip press emits through ``signal_contract``: the pressed
#: button's rect against the previous press's rect, so the way back reads at
#: the way in's position.
LAYER_FLIPPED_SIGNAL = "sim.layer.flipped"

#: The signal each replay draw emits through ``signal_contract``: the marks
#: and figures the view holds against the ones the feed built.
MARKS_DRAWN_SIGNAL = "sim.replay.marks_drawn"


def pct_text(value: Any) -> str:
    """``PCT_FORMAT`` over ``value``, ``NO_IMPROVEMENT_TEXT`` for None."""
    if value is None:
        return sim.NO_IMPROVEMENT_TEXT
    return PCT_FORMAT.format(value=float(value))


#: The figures line beside a run's candle, and the line while the shown bot has no fill yet.
RUN_AT_FORMAT = "{figures} · run at {when}"
RUN_NO_FILL_FORMAT = "{bot_id} · run at {when} · no fill yet"


def replay_figures_text(figures: Any) -> str:
    """The header's one line over ``replay_figures``: ``REPLAY_FIGURES_FORMAT``
    while ``held``, else ``NO_RUN_TEXT``; a held ``clock_ms`` adds the run's candle."""
    held = dict(figures or {})
    clock_ms = held.get("clock_ms")
    when = iso_stamp(int(clock_ms)) if clock_ms else ""
    bot_id = str(held.get("bot_id") or "")
    if not held.get("held"):
        if when:
            return RUN_NO_FILL_FORMAT.format(bot_id=bot_id, when=when)
        return sim.NO_RUN_TEXT
    pairs = int(held.get("pairs") or 0)
    text = REPLAY_FIGURES_FORMAT.format(
        bot_id=bot_id,
        pairs=pairs,
        plural="" if pairs == 1 else "s",
        mean=pct_text(held.get("mean_pct")),
        median=pct_text(held.get("median_pct")),
        improvement=pct_text(held.get("improvement_pct")),
    )
    return RUN_AT_FORMAT.format(figures=text, when=when) if when else text


def marks_reading(key: str, playback: Any, figures: Any) -> dict:
    """The eight figures ``MARKS_DRAWN_SIGNAL`` carries on each side: the
    tablet ``key``, the bot, the marks drawn, the fills handed, the pairs and
    the three percentages, read off one ``playback`` payload and its
    ``figures``."""
    shapes = dict(playback or {})
    held = dict(figures or {})
    return {
        "tablet": str(key or ""),
        "bot": str(held.get("bot_id") or ""),
        "marks": int(shapes.get("mark_count") or 0),
        "fills": int(shapes.get("fills") or 0),
        "pairs": int(held.get("pairs") or 0),
        "mean_pct": held.get("mean_pct"),
        "median_pct": held.get("median_pct"),
        "improvement_pct": held.get("improvement_pct"),
    }


def flip_rect(value: Any) -> Optional[dict]:
    """``value`` as the four integer ``FLIP_RECT_KEYS``, or None when it does
    not carry all four as numbers."""
    if not isinstance(value, dict):
        return None
    try:
        return {key: int(round(float(value[key]))) for key in FLIP_RECT_KEYS}
    except (KeyError, TypeError, ValueError):
        return None


def flipped_pin(leaving: str, shown: str, pressed: Any, previous: Any) -> dict:
    """The ``LAYER_FLIPPED_SIGNAL`` row for one press: ``actual`` the pressed
    rect, ``expected`` the previous press's rect, ``ok`` their equality or
    None on the first press, ``context`` the layer left and the layer shown."""
    return {
        "actual": pressed,
        "expected": previous,
        "ok": None if previous is None or pressed is None else pressed == previous,
        "context": {"from": leaving, "to": shown},
    }


def venues_text(venues: Any) -> str:
    """The venue ids in ``venues`` joined for a line, ``no venue`` for none."""
    joined = ", ".join(str(one) for one in venues if one)
    return joined or "no venue"


def clear_fleet_question(count: int, venues: Any, mode: str = sim.MODES[0]) -> str:
    """The box's question for ``count`` held records on ``venues`` in the
    fleet of ``mode``."""
    return CLEAR_FLEET_QUESTION_FORMAT.format(
        count=int(count),
        venues=venues_text(venues),
        mode=sim.MODE_TEXT.get(mode, mode),
    )


def cleared_line(count: int, venues: Any, mode: str = sim.MODES[0]) -> str:
    """The Trading Gate Activity line for ``count`` records removed from ``venues`` in
    the fleet of ``mode``."""
    return CLEARED_FORMAT.format(
        count=int(count),
        venues=venues_text(venues),
        mode=sim.MODE_TEXT.get(mode, mode),
    )


#: The trade line one ``SimTrade`` writes on both hosts: Live's ``SELL FILLED``
#: and ``BUY FILLED`` bot line under the ``[asset/id tail]`` prefix
#: ``MainWindow._on_bot_log`` gives every bot line, at the level it writes at.
TRADE_LINE_LEVEL = "info"
BOT_PREFIX_FORMAT = "[{asset}/{tail}] "
BOT_ID_TAIL_CHARS = 4
TRADE_LINE_FORMAT = "{prefix}{line}"


def bot_prefix(asset: str, bot_id: str) -> str:
    """``[{asset}/{tail}] `` over the last ``BOT_ID_TAIL_CHARS`` of ``bot_id``, as
    ``MainWindow._on_bot_log`` prefixes a bot's line."""
    tail = bot_id[-BOT_ID_TAIL_CHARS:] if len(bot_id) >= BOT_ID_TAIL_CHARS else bot_id
    return BOT_PREFIX_FORMAT.format(asset=asset, tail=tail)


def trade_stamp(trade: Any) -> str:
    """The stamp a trade line carries: ``iso_stamp`` of the trade's ``ts_ms``,
    the candle's time rather than the clock."""
    return iso_stamp(trade.ts_ms)


def trade_line(trade: Any) -> str:
    """``TRADE_LINE_FORMAT`` over one ``SimTrade``: ``bot_prefix`` before
    ``fill_line``, the message the same trade's ``bot.log`` row carries."""
    asset = str(trade.symbol).split("/")[0]
    return TRADE_LINE_FORMAT.format(
        prefix=bot_prefix(asset, str(trade.bot_id)), line=fill_line(trade)
    )


#: The pair of layer buttons, and each button's name by its layer, in both hosts.
LAYER_BUTTONS_NAME = "sim-layer-buttons"
LAYER_BUTTON_NAME_FORMAT = "sim-layer-button-{layer}"


def layer_buttons(layer: Any) -> list[dict]:
    """One button per layer of ``sim.LAYERS``, each naming the layer it shows, ``checked`` on ``layer``."""
    shown = layer if layer in sim.LAYERS else sim.LAYER_INDICATORS
    return [
        {
            "layer": one,
            "text": sim.LAYER_BUTTON_TEXT[one],
            "tooltip": sim.LAYER_BUTTON_TOOLTIPS[one],
            "name": LAYER_BUTTON_NAME_FORMAT.format(layer=one),
            "checked": one == shown,
        }
        for one in sim.LAYERS
    ]


def replay_model(feed: Any, choices: Any = (), running: bool = False) -> dict:
    """The replay layer as the page draws it: the ``Tablet:`` label, the
    chooser over ``choices`` with ``feed["key"]`` chosen, the retrieval button
    reading ``feed["button_text"]`` and disabled while ``running``, the
    ``figures`` line through ``replay_figures_text``, and the two windows'
    payloads and colours out of ``feed``."""
    held = dict(feed or {})
    figures = dict(held.get("figures") or {})
    return {
        "tablet_label": {"text": sim.TABLET_LABEL_TEXT, "name": TABLET_LABEL_NAME},
        "figures": {
            "name": REPLAY_FIGURES_NAME,
            "text": replay_figures_text(figures),
            "bot_id": str(figures.get("bot_id") or ""),
            "held": bool(figures.get("held")),
            "fills": int(figures.get("fills") or 0),
            "pairs": int(figures.get("pairs") or 0),
            "mean_pct": figures.get("mean_pct"),
            "median_pct": figures.get("median_pct"),
            "improvement_pct": figures.get("improvement_pct"),
            "clock_ms": figures.get("clock_ms"),
        },
        "chooser": {
            "name": TABLET_CHOOSER_NAME,
            "tooltip": sim.TABLET_CHOOSER_TOOLTIP,
            "width_px": TABLET_CHOOSER_WIDTH_PX,
            "options": [
                {
                    "key": str(one["key"]),
                    "text": str(one["text"]),
                    "group": str(one.get("group") or ""),
                }
                for one in choices
            ],
            "chosen": str(held.get("key") or ""),
        },
        "retrieve_button": {
            "text": str(held.get("button_text") or sim.RETRIEVE_TABLET_TEXT),
            "tooltip": sim.retrieve_tooltip(held.get("button_text")),
            "name": RETRIEVE_BUTTON_NAME,
            "enabled": not bool(running),
        },
        "refusal": str(held.get("refusal") or ""),
        "vwap": dict(held.get("vwap") or sim.vwap_payload([])),
        "playback": dict(held.get("playback") or sim.playback_payload([])),
        "colours": dict(held.get("colours") or sim.replay_colours()),
    }


def retrieval_started_line(
    key: str,
    asset: str,
    exchange_id: str,
    on_disk: bool,
    since_ms: int,
    until_ms: int,
    timeframe: str,
) -> str:
    """The Trading Gate Activity line for one retrieval press."""
    return RETRIEVAL_STARTED_FORMAT.format(
        key=key,
        verb=RETRIEVAL_VERB[bool(on_disk)],
        asset=str(asset).upper(),
        quote=RETRIEVAL_QUOTE,
        timeframe=timeframe,
        exchange_id=exchange_id,
        since=iso_stamp(since_ms),
        until=iso_stamp(until_ms),
    )


def retrieval_current_line(key: str, until_ms: int) -> str:
    """The Trading Gate Activity line for a press on a tablet that already holds the
    newest closed candle."""
    return RETRIEVAL_CURRENT_FORMAT.format(key=key, until=iso_stamp(until_ms))


def retrieval_progress_line(key: str, call: Any) -> str:
    """The Trading Gate Activity line for one venue call that answered rows."""
    rows = list(getattr(call, "rows", None) or [])
    first = iso_stamp(rows[0][0]) if rows else ""
    last = iso_stamp(rows[-1][0]) if rows else ""
    return RETRIEVAL_PROGRESS_FORMAT.format(
        key=key, rows=len(rows), first=first, last=last, ms=float(call.elapsed_ms)
    )


def retrieval_finished_line(key: str, outcome: Any, file: str, root: Any) -> str:
    """The Trading Gate Activity line for a walk that ended, refused or whole."""
    if outcome.refused:
        return RETRIEVAL_REFUSED_FORMAT.format(
            key=key,
            exchange_id=outcome.exchange_id,
            chunks=int(outcome.chunks),
            error=outcome.error,
            appended=int(outcome.candles_appended),
        )
    return RETRIEVAL_FINISHED_FORMAT.format(
        key=key,
        appended=int(outcome.candles_appended),
        chunks=int(outcome.chunks),
        file=file,
        root=root,
    )


def retrieval_api_entry(
    call: Any, key: str, file: str, root: Any, on_disk: bool, replay: bool
) -> dict:
    """One ``APIInteractionLog.record`` call's fields for the venue call
    ``call`` made for the tablet ``key``, in Live's ``get_ohlcv`` phrasing, its
    reason naming ``RETRIEVAL_PRESS_CAUSE`` where ``replay`` and
    ``RETRIEVAL_BATTERY_CAUSE`` otherwise."""
    rows = list(getattr(call, "rows", None) or [])
    error = str(getattr(call, "error", "") or "")
    if error:
        result = RETRIEVAL_ERROR_RESULT_FORMAT.format(error=error)
    elif rows:
        result = RETRIEVAL_RESULT_FORMAT.format(
            rows=len(rows), close=fmt_price_coerced(rows[-1][4])
        )
    else:
        result = RETRIEVAL_NO_DATA_TEXT
    return {
        "exchange": str(getattr(call, "venue", "") or ""),
        "action": RETRIEVAL_ACTION_FORMAT.format(key=key),
        "reason": RETRIEVAL_REASON_FORMAT.format(
            limit=int(call.limit),
            timeframe=call.timeframe,
            symbol=call.symbol,
            since=iso_stamp(call.since_ms),
            verb=RETRIEVAL_VERB[bool(on_disk)].lower(),
            key=key,
            cause=RETRIEVAL_PRESS_CAUSE if replay else RETRIEVAL_BATTERY_CAUSE,
        ),
        "endpoint": str(call.endpoint),
        "params": {
            "symbol": call.symbol,
            "timeframe": call.timeframe,
            "limit": int(call.limit),
            "since": int(call.since_ms),
        },
        "result": result,
        "elapsed_ms": float(call.elapsed_ms),
        "level": "error" if error else "success",
        "data_usage": (
            RETRIEVAL_ERROR_USAGE_TEXT
            if error
            else RETRIEVAL_DATA_USAGE_FORMAT.format(file=file, root=root)
        ),
    }


def ytd_api_entry(made: Any, exchange_id: Any, root: Any, elapsed_ms: float) -> dict:
    """One ``APIInteractionLog.record`` call's fields for the Generate From YTD
    read ``made``, a ``YtdGeneration``, on ``exchange_id`` under ``root``."""
    names = [str(name) for name in (getattr(made, "files", None) or ())]
    fills = int(getattr(made, "trades_read", 0) or 0)
    bots = len(getattr(made, "bots", None) or ())
    seats = {
        str(source): int(count)
        for source, count in (getattr(made, "seat_counts", None) or ())
    }
    if names:
        result = YTD_RESULT_FORMAT.format(
            fills=fills, files=len(names), names=", ".join(names)
        )
    else:
        result = RETRIEVAL_NO_DATA_TEXT
    usage = (
        YTD_DATA_USAGE_FORMAT.format(bots=bots) if bots else YTD_NOTHING_GENERATED_TEXT
    )
    if bots:
        usage += YTD_SEAT_USAGE_LEAD + ", ".join(
            usage_format.format(count=seats.get(source, 0))
            for source, usage_format in YTD_SEAT_USAGE_FORMATS
        )
    for usage_format, key in (
        (YTD_MISSING_USAGE_FORMAT, "missing"),
        (YTD_KINDLESS_USAGE_FORMAT, "kindless"),
        (YTD_UNBOOKED_USAGE_FORMAT, "unbooked"),
    ):
        count = len(getattr(made, key, None) or ())
        if count:
            usage += usage_format.format(count=count)
    return {
        "exchange": str(exchange_id),
        "action": YTD_ACTION,
        "reason": YTD_REASON_FORMAT.format(exchange=exchange_id),
        "endpoint": str(root),
        "params": {"exchange": str(exchange_id), "files": names, "settings": seats},
        "result": result,
        "elapsed_ms": float(elapsed_ms),
        "level": "success" if names else "warning",
        "data_usage": usage,
    }


PLACEHOLDER_TAB_TOOLTIP = (
    "Shown until a simulated fleet is held. Its buttons choose a mode and build "
    "the fleet."
)


def placeholder_title_text(label: Any) -> str:
    """The Get Started card's heading for one layer: the first step is a fleet."""
    return f"No {label} Fleet Loaded"


def placeholder_hint_text(label: Any, mode: str) -> str:
    """The line under the Get Started card's buttons for one layer, empty under ``MODE_VALIDATION``."""
    if mode == sim.MODE_VALIDATION:
        return ""
    return f"Load a {label} fleet to begin a run"


#: The prefix ``_NotifyStub.notify`` puts on the line it writes.
NOTIFICATION_PREFIX = "[notification] "


def notification_line(*parts: Any) -> str:
    """The Trading Gate Activity line ``_NotifyStub.notify`` writes for a window
    notification, ``NOTIFICATION_PREFIX`` over ``parts`` joined by ``" | "``;
    both Sim hosts hand it to their log's ``notice``."""
    return NOTIFICATION_PREFIX + " | ".join(
        str(one) for one in parts if one is not None
    )


def watchdog_lines(
    state: live.WatchdogState, stats: Any, bots: Any, now: float
) -> list:
    """Live's ``watchdog_tick`` over the sim bots ``bots``: the ``(text, level)``
    lines one tick force-logs, the silence lines needing a running sim bot."""
    running = live.running_bots(bot.state for bot in bots)
    return live.watchdog_tick(state, stats, now, running, running > 0)


def api_block(entry: dict) -> str:
    """Live's ``api_event_block`` over ``entry``, stamped ``hh:mm:ss`` from
    ``entry["timestamp"]`` in local time."""
    stamp = time.strftime("%H:%M:%S", time.localtime(entry["timestamp"]))
    return api_event_block(entry, stamp)


def api_event_off_thread(entry: dict, handler: str, current: str) -> bool:
    """Whether ``current`` is not ``MAIN_THREAD_NAME``; when it is not, one
    ``THREAD_VIOLATION_LINE_FORMAT`` line naming ``handler`` is appended to
    the day's ``THREAD_VIOLATION_FILE_FORMAT`` file under the runtime log
    directory, or logged when that write fails."""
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


def card_button_name(action: str) -> str:
    """The accessible name of the Get Started card's button that sends ``action``."""
    return sim.button_name(action) + "-card"


def card_mode_name(mode: str) -> str:
    """The accessible name of the Get Started card's button that sends ``mode``."""
    return f"sim-mode-{mode}-card"


def placeholder_mode_buttons(active: str = sim.MODES[0]) -> list:
    """The card's three mode buttons, ``venue.mode_buttons`` over ``active``
    under ``card_mode_name``, so the card offers the mode choice the venue
    header offers."""
    return [
        {**button, "accessible_name": card_mode_name(button["key"])}
        for button in venue.mode_buttons(active)
    ]


def placeholder_way_in_buttons(
    accent: Any, mode: str = sim.MODES[0], held: int = 0
) -> list:
    """The card's buttons at Live's card-button size and sheet: Clear Fleet
    first while ``held`` records are held, then the ways in ``mode`` offers."""
    rows = list(sim.reserved_rows(mode))
    if int(held or 0) > 0:
        rows.insert(0, {"action": sim.CLEAR_FLEET_ACTION, "text": sim.CLEAR_FLEET_TEXT})
    return [
        {
            "action": row["action"],
            "text": row["text"],
            "tooltip": sim.ACTION_TOOLTIPS[row["action"]],
            "accessible_name": card_button_name(row["action"]),
            "minimum_size_px": list(live.PLACEHOLDER_ADD_MIN_SIZE_PX),
            "style_sheet": live.placeholder_add_style(accent),
            "align": "center",
        }
        for row in rows
    ]


def layer_card(
    key: Any,
    exchanges: Any = None,
    current: Any = None,
    mode: str = sim.MODES[0],
    held: int = 0,
) -> dict:
    """Live's ``layer_card`` with ``way_in_buttons`` and ``way_in_row_layout``
    added, and the Get Started card asking for a fleet.

    The card's ``placeholder`` keeps Live's frame and geometry; its title, its
    hint and its button position carry the Simulator's contents, the three
    mode buttons under ``mode_buttons`` with ``mode`` active, the button
    position Clear Fleet while ``held`` records are held and the ways in
    ``mode`` offers. The way-in row's list holds Clear Fleet, the ways in
    and Start Run while ``held`` records are held, and nothing otherwise.
    """
    card = live.layer_card(key, exchanges, current)
    card["way_in_buttons"] = way_in_buttons(mode, held)
    card["way_in_row_layout"] = dict(WAY_IN_ROW_LAYOUT)
    placeholder = card["placeholder"]
    placeholder["order"] = list(PLACEHOLDER_ORDER)
    placeholder["title"]["text"] = placeholder_title_text(card["label"])
    placeholder["hint"]["text"] = placeholder_hint_text(card["label"], mode)
    placeholder["mode_buttons"] = placeholder_mode_buttons(mode)
    placeholder["mode_row_layout"] = dict(WAY_IN_ROW_LAYOUT)
    placeholder["way_in_buttons"] = placeholder_way_in_buttons(
        card["accent"], mode, held
    )
    del placeholder["add_button"]
    return card


def build_view_model(
    layer: Any = "crypto",
    activity_paused: bool = False,
    api_buffer: Optional[live.ApiPauseBuffer] = None,
    api_pane: Optional[live.ApiLogPane] = None,
    exchanges: Any = None,
    current_exchange: Any = None,
    replay_layer: Any = sim.LAYER_INDICATORS,
    mode: str = sim.MODES[0],
    replay: Optional[dict] = None,
    held: int = 0,
) -> dict:
    """Return the whole Simulator tab state as one serialisable dict.

    ``layer`` names the stack page on show, ``exchanges`` the venues seated,
    ``replay_layer`` which of the panel and the replay layer shows, ``mode``
    the run mode whose ways in the corner and the card draw, ``replay``
    the layer's chooser, button and two windows as ``replay_model`` builds
    them, and ``held`` how many records the fleet holds, which puts Clear
    Fleet on the card.
    """
    key = live.layer_named(layer)
    order = live.layer_order()
    buffer = live.ApiPauseBuffer() if api_buffer is None else api_buffer
    pane = live.ApiLogPane() if api_pane is None else api_pane
    routed = live.layer_exchanges(exchanges)
    shown = replay_layer if replay_layer in sim.LAYERS else sim.LAYER_INDICATORS
    active = mode if mode in sim.MODES else sim.MODES[0]
    return {
        "tab_title": TAB_TITLE,
        "container": dict(live.CONTAINER),
        "main_splitter": dict(live.MAIN_SPLITTER),
        "top_splitter": dict(live.TOP_SPLITTER),
        "bottom_splitter": dict(live.BOTTOM_SPLITTER),
        "log_splitter": dict(live.LOG_SPLITTER),
        "layer_splitter": dict(LAYER_SPLITTER),
        "equity_exchange_ids": list(live.EQUITY_EXCHANGE_IDS),
        "trading_stack": {
            "pages": list(order),
            "current_index": order.index(key),
        },
        "mode": active,
        "held": int(held or 0),
        "layers": [
            layer_card(name, routed[name], current_exchange, active, held)
            for name in order
        ],
        "alias_layer": live.ALIAS_LAYER,
        "chart_present": live.CHART_PRESENT,
        "replay_layer": shown,
        "replay_header": dict(REPLAY_HEADER_LAYOUT),
        "layer_buttons": layer_buttons(shown),
        "replay": dict(replay) if replay else replay_model(None),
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


class SimTradingTabState:
    """The page state one Simulator tab host owns between asks.

    ``api_buffer`` and ``api_pane`` persist across ``view_model`` calls, which
    reads ``replay_layer`` beside the fields Live's handler reads. ``mode`` is
    the run mode, the first of ``sim.MODES`` at open, written by the host from
    ``FleetSource.mode`` before each ``view_model``; ``set_mode`` moves it and
    answers what it became. ``replay``
    is the replay layer's last ``replay_model``, replaced when a request
    carries ``REPLAY_PARAM``. ``held`` is how many records the fleet holds,
    written by the host before each ``view_model``.
    """

    def __init__(self) -> None:
        self.api_buffer = live.ApiPauseBuffer()
        self.api_pane = live.ApiLogPane()
        self.layer = "crypto"
        self.activity_paused = False
        self.replay_layer = sim.LAYER_INDICATORS
        self.replay: dict = replay_model(None)
        self.exchanges: list = []
        self.current_exchange = ""
        self.mode = sim.MODES[0]
        self.held = 0

    def set_mode(self, mode: Any) -> str:
        """Make ``mode`` the run mode when it is one of ``sim.MODES``; answer
        the run mode in force afterwards."""
        if mode in sim.MODES:
            self.mode = str(mode)
        return self.mode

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
        if asked.get("activity_paused") is not None:
            self.activity_paused = bool(asked.get("activity_paused"))
        if asked.get("layer") is not None:
            self.layer = str(asked.get("layer"))
        if asked.get(REPLAY_LAYER_PARAM) in sim.LAYERS:
            self.replay_layer = str(asked.get(REPLAY_LAYER_PARAM))
        if isinstance(asked.get(REPLAY_PARAM), dict):
            self.replay = dict(asked[REPLAY_PARAM])
        if asked.get(live.EXCHANGE_PARAM) is not None:
            self.current_exchange = str(asked.get(live.EXCHANGE_PARAM))
        return build_view_model(
            layer=self.layer,
            activity_paused=self.activity_paused,
            api_buffer=self.api_buffer,
            api_pane=self.api_pane,
            exchanges=self.exchanges,
            current_exchange=self.current_exchange,
            replay_layer=self.replay_layer,
            mode=self.mode,
            replay=self.replay,
            held=self.held,
        )


# -- the voting panel's feed, one definition for both hosts ------------------

#: The panel page's ask when a layer button is pressed, carrying ``REPLAY_LAYER_PARAM``.
SHOW_LAYER_ACTION = "show_layer"
#: The page's ask when the bot selector changes.
SELECT_BOT_ACTION = "select_bot"
BOT_ID_PARAM = "bot_id"

#: The states the window's ``_ivp_empty_state_cause`` names ``not_running``.
NOT_RUNNING_STATES = (BotState.IDLE.value, BotState.STOPPED.value)
ERROR_STATE = BotState.ERROR.value

#: ``when`` on the staleness banner, as ``_render_stored_reading`` prints it.
STALENESS_WHEN_FORMAT = "%H:%M:%S"

#: The logger line for a phantom timeframe the tablet root does not hold.
PHANTOM_SKIPPED_FORMAT = (
    "Simulator: no Stone Tablet for %s %s on %s; phantom timeframe skipped"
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


def _tablet_reading(
    source: Any, entry: Any, timeframe: str, mode: str, bot_id: str
) -> tuple:
    """``multi_tf_summary`` over ``window_of`` the tablet at ``mode_weighting`` for its newest row; the window rows; that weighting."""
    held = source.candles(entry)
    rows = sim.window_of(held)
    weighting = sim.mode_weighting(mode, bot_id, int(rows[-1][0]) if rows else None)
    summary = sim.multi_tf_summary(rows, timeframe, held, weights=weighting["weights"])
    return summary, rows, weighting


def _empty_feed(bot: Any, cause: str, detail: dict, reason: str = "") -> dict:
    """The empty-state answer of ``ivp_feed``: ``cause`` with ``detail``, or ``reason``."""
    return {
        "bot_id": "" if bot is None else bot.bot_id,
        "symbol": "" if bot is None else str(bot.symbol or ""),
        "cause": cause,
        "detail": detail,
        "reason": reason,
    }


def merged_reading(timeframe: str, parent: dict, phantoms: dict) -> dict:
    """``parent`` under ``timeframe`` with each row of ``phantoms``, ``composite_net`` over those ranked above it."""
    from ...trading.ata_gate_scan import composite_net
    from ...trading.phantom_balance import tf_rank

    row = dict(parent)
    merged: dict = {timeframe: row}
    higher: dict = {}
    skipped: list = []
    for phantom_tf, phantom_row in phantoms.items():
        if phantom_tf == timeframe:
            continue
        merged[phantom_tf] = phantom_row
        if tf_rank(phantom_tf) <= tf_rank(timeframe):
            skipped.append(phantom_tf)
        else:
            higher[phantom_tf] = phantom_row
    row["composite_net"] = composite_net(higher, timeframe, row["net_score"])
    row["composite_skipped"] = skipped
    return merged


#: The panel's run line: a run's votes, its last votes once it ended, and none yet.
RUN_VOTES_FORMAT = "{mode} run: this bot's votes at {when} on the run's clock."
RUN_ENDED_VOTES_FORMAT = (
    "{mode} run ended: this bot's last votes, at {when} on the run's clock."
)
RUN_NO_VOTE_FORMAT = "{mode} run: this bot's run has sent no votes yet."


def run_panel_feed(votes: Any, mode: str, ended: bool) -> dict:
    """The panel's reading of one ``RunVotes`` through ``merged_reading``, with its run ``line``; the line alone with none."""
    label = sim.MODE_TEXT.get(mode, mode)
    rows = dict(getattr(votes, "rows", None) or {})
    parent = rows.pop(getattr(votes, "timeframe", ""), None)
    if votes is None or not isinstance(parent, dict):
        return {
            "summary": {},
            "symbol": str(getattr(votes, "symbol", "") or ""),
            "line": RUN_NO_VOTE_FORMAT.format(mode=label),
        }
    form = RUN_ENDED_VOTES_FORMAT if ended else RUN_VOTES_FORMAT
    return {
        "summary": merged_reading(votes.timeframe, parent, rows),
        "symbol": str(votes.symbol),
        "line": form.format(mode=label, when=iso_stamp(votes.at_ms)),
    }


#: Each YTD mark's label by its History side, which ``ChartPainter`` paints in its SCRUM and FOLD colours.
YTD_MARK_LABELS = {"SELL": "SCRUM", "BUY": "FOLD"}
MS_PER_S = 1000


def ytd_trades(fleet: Any, bot_id: str) -> list:
    """The orders the History data books to ``bot_id``'s held record, through ``bot_trades``; none with no record."""
    from ...simulator.validation import bot_trades
    from ...simulator.ytd_trade_source import YtdTradeSource

    record = fleet.record_for(bot_id) if bot_id else None
    if record is None:
        return []
    return list(bot_trades(YtdTradeSource(), [record]).get(str(bot_id), []))


def chart_payload(feed: dict, booked: Any, cycle_map: bool = False) -> dict:
    """The Replay chart over ``feed``'s ``chart_rows``, its YTD and run marks, its zone, and ``cycle_map``."""
    from ...simulator.back_test import SCRUM

    rows = [list(row) for row in feed.get("chart_rows") or []]
    first_ms = int(rows[0][0]) if rows else 0
    gap_ms = int(rows[-1][0]) - int(rows[-2][0]) if len(rows) > 1 else 0
    end_ms = int(rows[-1][0]) + gap_ms if rows else 0
    entry = feed.get("entry")
    return {
        "symbol": "" if entry is None else sim.tablet_key(entry),
        "timeframe": "" if entry is None else str(entry.timeframe),
        "candles": [
            [int(row[0]) // MS_PER_S, *(float(one) for one in row[1:6])] for row in rows
        ],
        "ytd_marks": [
            {
                "ts": int(one.ts_ms) // MS_PER_S,
                "side": str(one.side).lower(),
                "price": float(one.price),
                "role": YTD_MARK_LABELS.get(str(one.side).upper(), ""),
            }
            for one in booked or ()
            if first_ms <= int(one.ts_ms) < end_ms
        ],
        "run_marks": [
            {
                "time": int(one.ts_ms) // MS_PER_S,
                "side": "sell" if one.side == SCRUM else "buy",
                "price": float(one.price),
            }
            for one in feed.get("shown") or ()
        ],
        "zone_pct": feed.get("zone_pct"),
        "cycle_map": bool(cycle_map),
        "refusal": str(feed.get("refusal") or ""),
    }


def chart_reading(chart: dict) -> dict:
    """``chart``'s run marks as ``mark_count`` and its YTD marks as ``fills``, the keys ``marks_reading`` reads."""
    return {
        "mark_count": len(chart.get("run_marks") or []),
        "fills": len(chart.get("ytd_marks") or []),
    }


def copy_trade(fill: Any) -> Any:
    """``fill``, one ``CopyFill``, as the ``SimTrade`` both hosts log and mark, at its 5-minute candle's open."""
    from ...simulator.back_test import FOLD, SCRUM, SimTrade
    from ...trading.stone_tablets.registry import NATIVE_TIMEFRAME, step_ms

    at_ms = int(fill.at_ms)
    return SimTrade(
        bot_id=str(fill.bot_id),
        symbol=str(fill.symbol),
        side=SCRUM if fill.is_sale else FOLD,
        ts_ms=at_ms - at_ms % step_ms(NATIVE_TIMEFRAME),
        price=float(fill.price),
        units=float(fill.units),
        usd=float(fill.usd),
        fee_usd=float(fill.fee_usd),
        timeframe=NATIVE_TIMEFRAME,
    )


def ivp_feed(source: Any, bot: Any, now: Optional[float] = None, *, mode: str) -> dict:
    """The voting panel's reading for ``bot`` over the tablet ``tablet_for``
    finds, at ``mode``'s TA Weights, with each phantom timeframe merged and
    ``composite_net`` over the phantom rows, or the one empty-state cause; a
    reading carries ``summary``, ``stored``, ``when``, ``age`` and ``message``.

    ``message`` carries the tablet's last day and the ``mode_weighting`` line."""
    import time

    from ...trading.phantom_balance import (
        default_phantom_timeframes,
        one_active_phantom_timeframe,
    )
    from ..indicator_panel import age_phrase

    if bot is None:
        return _empty_feed(bot, "bot_missing", {})
    detail = {"bot_id": str(bot.bot_id)}
    state = str(bot.state or "").lower()
    if state in NOT_RUNNING_STATES:
        detail["state"] = state
        return _empty_feed(bot, "not_running", detail)
    if state == ERROR_STATE:
        detail["error"] = str(bot.last_error or "")
        return _empty_feed(bot, "bot_error", detail)
    timeframe = str(bot.ta_timeframe or "")
    entry = sim.tablet_for(source, bot.exchange_id, bot.asset, timeframe)
    if entry is None:
        return _empty_feed(bot, "", detail, sim.NO_TABLET_TEXT)
    summary, rows, weighting = _tablet_reading(
        source, entry, timeframe, mode, str(bot.bot_id)
    )
    if len(rows) < sim.MIN_CANDLES:
        reason = sim.SHORT_TABLET_FORMAT.format(
            asset=entry.asset, year=entry.year, count=len(rows), need=sim.MIN_CANDLES
        )
        return _empty_feed(bot, "", detail, reason)
    if not summary:
        return _empty_feed(bot, "", detail, sim.NO_TABLET_TEXT)
    phantoms: dict = {}
    if bot.phantoms_enabled:
        phantom_tfs, _set_aside = one_active_phantom_timeframe(
            list(bot.phantom_timeframes)
        )
        phantom_tfs = phantom_tfs or default_phantom_timeframes(timeframe)
        for phantom_tf in phantom_tfs:
            if phantom_tf == timeframe:
                continue
            phantom_entry = sim.tablet_for(
                source, bot.exchange_id, bot.asset, phantom_tf
            )
            if phantom_entry is None:
                logger.info(
                    PHANTOM_SKIPPED_FORMAT, bot.asset, phantom_tf, bot.exchange_id
                )
                continue
            phantom_summary, _rows, _weighting = _tablet_reading(
                source, phantom_entry, phantom_tf, mode, str(bot.bot_id)
            )
            if not phantom_summary:
                continue
            phantoms[phantom_tf] = phantom_summary[phantom_tf]
    merged = merged_reading(timeframe, summary[timeframe], phantoms)
    skipped = merged[timeframe]["composite_skipped"]
    taken_at = float(rows[-1][0]) / 1000.0
    moment = time.time() if now is None else float(now)
    symbol = str(bot.symbol or "")
    return {
        "bot_id": bot.bot_id,
        "symbol": symbol,
        "summary": merged,
        "stored": {
            "bot_id": bot.bot_id,
            "symbol": symbol,
            "timeframes": merged,
            "taken_at": taken_at,
        },
        "when": time.strftime(STALENESS_WHEN_FORMAT, time.localtime(taken_at)),
        "age": age_phrase(max(0.0, moment - taken_at)),
        "message": (
            sim.TABLET_ENDS_FORMAT.format(day=sim.iso_day(rows[-1][0]))
            + " "
            + weighting["line"]
        ),
        "tablet": entry.file,
        "skipped_phantoms": skipped,
    }
