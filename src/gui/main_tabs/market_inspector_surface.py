"""market_inspector_surface.py -- the Market Inspector screen, without Qt.

Describes the fleet-wide Market Inspector tab and the per-bot view the
Live Bot Settings window shows. The screen holds a Refresh button, a status
line, the opposing-pair rows each scan holds, and a right pane carrying the
topology proposals. ``left_module_rows`` describes the three regions
above them: ATA-SPM, Opposing Trades and Multi-Exchange Arbitrage, each
carrying the state its own source answers with.
``build_per_bot_model`` describes the per-bot
screen: the bot's own asset card, the higher-scoring markets and the
opposing pairs that feature the asset.

The analyzer both screens read is process-wide, and the shipped screen
writes its scan results into it. ``MarketInspectorScreenModel`` reaches
that analyzer through the same accessor, resolved on the call rather
than at import, and takes an injected stand-in when one is given.

``src.core.desktop_bridge`` registers ``view_model`` as the handler for
the ``market_inspector.state`` method, which is how the Electron
renderer reaches it. Every value below is written out here rather than
read from ``src.gui.market_inspector``, and nothing compares the two
copies. Nothing here imports Qt.
"""

from __future__ import annotations

import base64
import logging
import math
import struct
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Optional

from ...core import encryption
from ...core.log_paths import resolve_fleet_path
from ...exchange.base import MarketRules
from ...exchange.market_inspector_fetcher import DEFAULT_MIN_REFRESH_S, DEFAULT_QUOTES
from ...trading import (
    ata_asset_maps,
    ata_gate_scan,
    ata_post_paths,
    ata_spm,
    ata_spm_push,
    ata_spm_send,
    ata_spm_signin,
)
from ...trading.gate_vocabulary import (
    FOLD_BANK,
    LIGHT_LABEL_COLOR,
    SCRUM_BANK,
    gate_for_blocker,
)
from ...trading.phantom_balance import one_active_phantom_timeframe, summary_row
from ...trading.scrumming import sizing
from ...trading.scrumming.snapshots import bank_text, state_reading
from .. import design_system as ds
from . import indicator_panel_surface as ivp
from . import phantom_bots_tab_surface as phantom_page
from .trade_charts_tab_surface import GATE_STATE_ATTRIBUTE

logger = logging.getLogger("acervator.market_inspector_gui")

METHOD = "market_inspector.state"

LOGGER_NAME = "acervator.market_inspector_gui"

ACCESSIBLE_NAME = ""
STYLE_SHEET = ""
SKIN: dict = {}

REFRESH_LABEL = "Refresh"
REFRESH_TOOLTIP = (
    "Fetches higher-timeframe candles for top-volume USD markets on connected "
    "venues. Active bot targets are included. Takes 10 to 30 seconds."
)

STATUS_INITIAL_TEXT = "No data yet — press Refresh."
STATUS_STYLE = "color: #aaa; font-size: 11px;"
#: The Refresh button and the status line, named as both hosts name them.
REFRESH_PART = "refresh-button"
STATUS_PART = "status-line"
#: The least width a zone's Refresh button keeps, in Opposing Trades and Bot Swarm Topologies.
REFRESH_BUTTON_WIDTH_PX = 96

PAIR_COLUMNS = (
    "Long side",
    "Short side",
    "Method",
    "Window",
    "Statistic",
    "Correlation",
    "Score (Long+Short)",
)
NO_METHOD_TEXT = "—"

STEP_BACK_TEXT = "◀"
STEP_NEXT_TEXT = "▶"
STEP_BACK_TOOLTIP = "Show the previous entry in this zone."
STEP_NEXT_TOOLTIP = "Show the next entry in this zone."
STEP_BUTTON_WIDTH_PX = 26
# The themed QPushButton pads 20 px each side, which leaves no room for a glyph.
STEP_BUTTON_STYLE = "padding: 2px;"
POSITION_FORMAT = "{at} of {total}"
POSITION_EMPTY_TEXT = "0 of 0"
POSITION_STYLE = "color: #aaa; font-size: 11px;"
#: The least width the position line keeps, room for ``POSITION_FORMAT`` at three digits a side.
POSITION_WIDTH_PX = 64
#: The running scan's counter, at the right end of the position row, just
#: above the entry; both hosts name it so.
COUNTER_PART = "zone-counter"

ENTRY_CLASS = "_ZoneEntry"
ENTRY_STYLE = "_ZoneEntry { border: 1px solid #333; border-radius: 6px; padding: 4px; }"
ENTRY_MARGINS_PX = (8, 6, 8, 6)
ENTRY_SPACING_PX = 4
ENTRY_HEADLINE_STYLE = "font-weight: bold;"
ENTRY_META_STYLE = "color: #888; font-size: 11px;"
ENTRY_METHOD_STYLE = "color: #00cccc; font-size: 11px;"
ENTRY_ACCESSIBLE_NAME = "Zone entry"
STEPPER_ACCESSIBLE_NAME = "Zone stepper"
ENTRY_HINT_TEXT = "Click the entry for how and why it is here."
ENTRY_HINT_STYLE = "color: #666; font-size: 10px;"

DETAIL_STYLE = "color: #ccc; font-size: 11px;"
DETAIL_FORMAT = "{name}: {value}"
DETAIL_TEST_NAME = "Test"
DETAIL_WINDOW_NAME = "Window"
DETAIL_RESULT_NAME = "Result"
DETAIL_REASON_NAME = "Why it is here"
DETAIL_TEST_FORMAT = "{label} — {test}"
DETAIL_WINDOW_BARS_FORMAT = "{observations} daily closes"
DETAIL_WINDOW_LIVE_TEXT = "the live bot state"
LIVE_WINDOW_KEY = "live"
NO_DETAIL_TEXT = "This entry records no test."

METHOD_LINE_FORMAT = "{label}  •  {window}  •  {statistic}"
METHOD_LINE_NONE_TEXT = "no method"

ATA_SPM_MODULE = "ata_spm"
OPPOSING_TRADES_MODULE = "opposing_trades"
ARBITRAGE_MODULE = "arbitrage"

ATA_SPM_GROUP_TITLE = "ATA-SPM"
OPPOSING_TRADES_GROUP_TITLE = "Opposing Trades"
ARBITRAGE_GROUP_TITLE = "Multi-Exchange Arbitrage"

ATA_SPM_UNWIRED_TEXT = "Phase source not wired."
ATA_SPM_NO_RUN_TEXT = "No run yet. Ready to Send holds 0."
ATA_SPM_RUN_FORMAT = "{phase}. Ready to Send holds {count}."
ATA_SPM_PHASE_KEY = "phase"
ATA_SPM_READY_KEY = "ready_to_send"

ATA_SPM_NO_SECTOR_TEXT = (
    "No sector scanned yet. Light a Sector button or name a ticker, then press "
    "Scan Now."
)
TICKER_FIELD_PLACEHOLDER = "Ticker"
TICKER_FIELD_TOOLTIP = (
    "Name one market to read on demand. Typing offers the tickers every "
    "Sector holds, the Sector lit last first."
)
#: The ticker field takes the row's slack, so no other control's position
#: follows from the width its own text happens to take.
TICKER_FIELD_MIN_WIDTH_PX = 72

#: The most matches one typed value offers, so a one-letter entry cannot fill
#: the row with names.
TICKER_MATCH_LIMIT = 8
#: What one offer reads on the completer and the page's list: the symbol
#: and the class that lists it.
TICKER_OFFER_FORMAT = "{symbol}  ({asset_class} · {form} · {deploy} · {tradeable})"
#: The sentence the note carries for the markets kept off the offered list
#: because no built variant can size a scrum on them.
TICKER_UNTRADEABLE_FORMAT = (
    "{count} market(s) left off, the smallest order costs more than a scrum's "
    "excess: {names}"
)
#: The same sentence with the excess the drop was measured against named, so
#: the figure behind the drop is on the screen.
TICKER_UNTRADEABLE_MEASURED_FORMAT = (
    "{count} market(s) left off, the smallest order costs more than a scrum's "
    "excess, measured {note}: {names}"
)
UNTRADEABLE_JOIN = ", "

#: The four keys ``fleet_scrum_excess`` reads per saved fleet record. Nothing
#: here writes that file.
FLEET_BOTS_KEY = "bots"
FLEET_CONFIG_KEY = "config"
FLEET_TARGET_KEY = "target_balance"
FLEET_INTERVAL_KEY = "scrumming_interval_pct"
FLEET_STATE_UNREADABLE_LOG = "market_inspector: the saved fleet is unreadable: %s"

#: Why ``fleet_excess_at`` answers the assumed excess rather than a measured one.
FLEET_STATE_SEALED_LOG = "market_inspector: %s"
#: How many ``bot_state.json`` stamps ``fleet_excess_at`` holds an answer for.
#: The ticker field asks on every keystroke and the file is half a megabyte.
FLEET_EXCESS_CACHE = 4
#: The characters a typed ticker may carry between its base and its quote.
TICKER_SEPARATORS = ("-", "_", " ")
TICKER_JOIN = "/"

#: What the field carries for a sector the tree lists no tickers for. The
#: field still takes a typed name.
TICKER_NO_LIST_FORMAT = "No ticker list for {sector}. A typed name still scans."
#: What the field carries for a sector whose list the venue answers at press
#: time, before its first press has read one.
TICKER_PRESS_LIST_FORMAT = (
    "Scan Now reads the {sector} list from {source}. A typed name still scans."
)
#: The classes ``ata_asset_maps.futures_placement`` can answer: crypto and every
#: ``NON_CRYPTO_ROOTS`` class, each filed by ``ata_spm.contract_class``.
FUTURES_CLASSES = tuple(
    sorted(
        {
            ata_spm.contract_class(one)
            for one in (
                ata_spm.CLASS_CRYPTO,
                *(row[0] for row in ata_asset_maps.NON_CRYPTO_ROOTS.values()),
            )
        }
    )
)

#: The list ``futures_listings`` reads, as the note under the field names it.
FUTURES_PRESS_SOURCE = "the contract markets of every connected venue"
#: The lists ``ata_asset_maps.index_list`` and ``futures_listings`` read for indices, as the note names them.
INDEX_PRESS_SOURCE = (
    "the St. Louis Fed's FRED API, the Wikipedia list of stock market indices "
    "and the contract markets of every connected venue"
)

#: The classes whose list a press reads off a venue or a source, and what the note names.
CLASS_PRESS_SOURCES = {
    one: (INDEX_PRESS_SOURCE if one == ata_spm.CLASS_INDICES else FUTURES_PRESS_SOURCE)
    for one in FUTURES_CLASSES
}
#: What the field carries for the sectors a class declares and lists no market
#: for. The count is drawn under the field rather than the sector left out of
#: the menu with no word said about it.
TICKER_EMPTY_SECTORS_FORMAT = "{sectors}: 0 market(s) listed, {reason}."
EMPTY_SECTOR_JOIN = ", "
TICKER_FIELD_PART = "ticker-field"
TICKER_NOTE_PART = "ticker-note"
TICKER_MATCH_PART = "ticker-match"

#: The note's own colour and size, published so the window's style sheet and
#: the page's style read one source.
TICKER_NOTE_COLOUR = "#ccc"
TICKER_NOTE_SIZE_PX = 11
TICKER_NOTE_STYLE = f"color: {TICKER_NOTE_COLOUR}; font-size: {TICKER_NOTE_SIZE_PX}px;"
SCAN_NOW_LABEL = "Scan Now"
SCAN_NOW_TOOLTIP = (
    "Scan the ticked timeframes now. The field reads one market; empty, it "
    "reads the lit Sectors and Sub-sectors."
)
SCAN_ALL_LABEL = "Scan All"
SCAN_ALL_TOOLTIP = (
    "Scan every market of the lit Sectors and Sub-sectors on every timeframe, "
    "with no hit target. It takes minutes."
)
#: The Scan All button, named so a reader can find it beside Scan Now.
SCAN_ALL_PART = "scan-all"
#: The Sector toggle row across the top of the ATA-SPM zone, and its three kinds of cell.
SECTOR_TOGGLES_PART = "sector-toggles"
SECTOR_TOGGLES_NAME = "Sectors and Sub-sectors"
SECTOR_TOGGLE_PART = "sector-toggle"
SUB_SECTOR_TOGGLE_PART = "sub-sector-toggle"
TOGGLE_ARROW_PART = "toggle-arrow"
SECTOR_TOGGLE_TOOLTIP = "Light {name} to scan it. Press it again to leave it out."
SUB_SECTOR_TOGGLE_TOOLTIP = (
    "Light {group} to scan only the lit groups of {name}. With none lit, all of "
    "{name} is scanned."
)
#: A toggle's label longer than this breaks at its middle space, in both builds.
TOGGLE_LABEL_CHARS = 14
TOGGLE_LABEL_BREAK = "\n"

#: The confirmation timer tiles, right of the Timeframe row: one per watched
#: call, its pair line over its countdown, wrapped by the region's width.
TIMER_TILES_PART = "timer-tiles"
TIMER_TILE_PART = "timer-tile"
TIMER_PAIR_PART = "timer-pair"
TIMER_COUNTDOWN_PART = "timer-countdown"
TIMER_TILE_WIDTH_PX = 132
TIMER_TILE_SPACING_PX = 4
#: The region's greatest height, three tile rows; past that the region scrolls.
TIMER_REGION_HEIGHT_PX = 110
#: The region paints no ground of its own, the page's region has none; the
#: tiles carry their own.
TIMER_REGION_STYLE = (
    "QScrollArea { background: transparent; border: none; } "
    "QScrollArea > QWidget > QWidget { background: transparent; }"
)
TIMER_TILES_EMPTY_TEXT = "No confirmation timer running."
TIMER_TILE_STYLE = (
    f"background: {ds.SURFACE_INPUT}; border: 1px solid {ds.OUTLINE}; "
    "border-radius: 4px; padding: 2px 6px;"
)
TIMER_PAIR_STYLE = (
    f"color: {ds.TEXT_HIGH}; font-size: {ds.TYPE_CAPTION}px; font-weight: bold;"
)
TIMER_COUNTDOWN_STYLE = f"color: {ds.PRIMARY}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_READING_STYLE = f"color: {ds.WARNING}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_CONFIRMED_STYLE = f"color: {ds.SUCCESS}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_FAILED_STYLE = f"color: {ds.ERROR}; font-size: {ds.TYPE_CAPTION}px;"
TIMER_EMPTY_STYLE = f"color: {ds.TEXT_LOW}; font-size: {ds.TYPE_CAPTION}px;"

#: The small red x at each tile's top right, and the pop-up its press opens.
#: ``TIMER_CLOSE_VALUE_FORMAT`` is what the page's press carries back, so one
#: press names one market and one timeframe.
TIMER_CLOSE_PART = "timer-close"
TIMER_CLOSE_TEXT = "×"
TIMER_CLOSE_SIZE_PX = 14
TIMER_CLOSE_TOOLTIP = "Delete this confirmation timer."
TIMER_CLOSE_STYLE = (
    f"color: {ds.ERROR}; background: transparent; border: none; padding: 0px; "
    f"font-size: {ds.TYPE_CAPTION}px; font-weight: bold;"
)
TIMER_CLOSE_VALUE_FORMAT = "{symbol}|{timeframe}"
TIMER_CLOSE_VALUE_SPLIT = "|"
TIMER_DROP_TITLE = "Delete confirmation timer"
TIMER_DROP_QUESTION_FORMAT = (
    "Delete the confirmation timer for {pair}?\n\n"
    "The call keeps its entry in Ready to Send."
)
#: The countdown line's style by the tile's state; ``reading`` overrides ``open``.
TIMER_STATE_STYLES = {
    ata_spm_push.OUTCOME_OPEN: TIMER_COUNTDOWN_STYLE,
    ata_spm_push.TIMER_READING_TEXT: TIMER_READING_STYLE,
    ata_spm_push.OUTCOME_CONFIRMED: TIMER_CONFIRMED_STYLE,
    ata_spm_push.OUTCOME_FAILED: TIMER_FAILED_STYLE,
}


def timer_line_style(row: Any) -> str:
    """The second line's style for one tile row, from ``TIMER_STATE_STYLES``."""
    if row.get("reading"):
        return TIMER_STATE_STYLES[ata_spm_push.TIMER_READING_TEXT]
    return TIMER_STATE_STYLES.get(str(row.get("state")), TIMER_COUNTDOWN_STYLE)


TIMEFRAME_TITLE = "Timeframe"
TIMEFRAME_BOX_TOOLTIP_FORMAT = "Scan this sector on {label}."
TIMEFRAME_BOX_WIDTH_PX = 64

#: The scan row: the timeframe buttons, Scan Now, Scan All and Settings, one
#: Qt ``WrapRow`` and one page row.
TIMEFRAME_ROW_PART = "timeframe-row"

#: The ticker line, and the Qt Scan Now button, named so a reader can find each.
SECTOR_ROW_PART = "sector-row"
SCAN_ROW_PART = "scan-row"
ATA_ROW_SPACING_PX = 6

#: The expanded ATA-SPM entry's line names, one per phase readback.
PHASE_ONE_NAME = "Phase 1 Evaluate"
PHASE_TWO_NAME = "Phase 2 Identify"
PHASE_THREE_NAME = "Phase 3 Pull"
PHASE_SEVEN_NAME = "Phase 7 Follow-Up"
PHASE_EIGHT_NAME = "Phase 8 Timeframes"
PHASE_NOTE_NAME = "Waiting on"
NO_FOLLOW_UP_TEXT = "No call is being followed up yet."
DEFERRED_TAG = "deferred"
UNLISTED_TAG = "unlisted"
UNSERVED_TAG = "unserved"
ORDER_TAG = "order"
PHASE_ROW_NAME_FORMAT = "{phase} {tag}"
CALL_TAG_FORMAT = "{symbol} {label}"
BAND_TAG_FORMAT = "{symbol} bands"
MESSAGE_ROW_NAME_FORMAT = "{symbol} {label}"
NO_CALL_TEXT = "No chart carried a reversal vote."
NO_CANDLE_TEXT = "No candles came back for {symbols}."
#: The zone's sentence after ``NO_CANDLE_TEXT`` when a venue named its refusal.
REFUSAL_SAID_FORMAT = "{text} {venue} said: {refusal}"
#: The venue name on that sentence when the scan names none.
UNNAMED_VENUE_TEXT = "The venue"
UNREAD_SYMBOL_CAP = 6
UNREAD_MORE_FORMAT = "{symbols} and {count} more"
METHOD_SENTENCE_JOIN = " "

#: The age past which a scan refetches rather than reading the universe scan's
#: candles; ``fetch_htf_universe`` serves its own cache over the same window.
CANDLES_FRESH_SECONDS = DEFAULT_MIN_REFRESH_S

#: The age ``inspector_scan_age`` answers when no universe scan has ever run.
NO_SCAN_AGE = float("inf")

#: The source name ``sector_candle_read`` answers for candles the universe
#: scan already holds.
CANDLES_FROM_SCAN = "universe scan"

#: The pins one Scan Now press leaves on the signal handler, in order;
#: ``ata_spm.HIT_PIN`` sits between the order and the end.
SCAN_PRESSED_PIN = "inspector.ata.scan_pressed"
SCAN_STARTED_PIN = "inspector.ata.scan_started"
VOLUME_ORDER_PIN = "inspector.ata.volume_order"
MARKET_READ_PIN = "inspector.ata.market_read"
SCAN_FINISHED_PIN = "inspector.ata.scan_finished"
#: The pin the running walk leaves every ``PROGRESS_PIN_EVERY`` markets and
#: at its end: class, read, total, hits.
SCAN_PROGRESS_PIN = "inspector.scan.progress"
PROGRESS_PIN_EVERY = 10
#: The pin one class list read leaves: class, source, count, dead.
LIST_SOURCE_PIN = "inspector.scan.list_source"

#: What ``class_markets`` names as the source of each class's order.
CRYPTO_LIST_FORMAT = (
    "{markets} market(s) the venues' product lists trade less stablecoins, "
    "{sectors} sector(s)"
)
CRYPTO_ORDER_SOURCE_FORMAT = "24 h quote volume on {venue}, {listed}"
CRYPTO_NO_FIGURE_SOURCE_FORMAT = "name, {venue} sent no volume figure, {listed}"
CRYPTO_REFUSED_SOURCE_FORMAT = "no market list: {refusal}"
CRYPTO_NO_MARKET_FORMAT = "{venue} lists no market against {quotes}"
VENUE_ORDER_SOURCE_FORMAT = "last complete daily bar volume x close on {venue}"
COMMODITY_ORDER_SOURCE_FORMAT = (
    "{bars}, and the screener's volume x price for its funds"
)
STOCKS_SCREENER_SOURCE_FORMAT = "{source}, {sectors} sector(s)"
#: What an order line names for a Sector's list: each source's row count, then each refusal.
LIST_ORDER_FORMAT = "{order}; {listed}"
LIST_SOURCES_FORMAT = "{total} market(s) from {counts}"
LIST_SOURCE_COUNT_FORMAT = "{source} {count}"
LIST_REFUSED_FORMAT = "{source} refused: {refusal}"
LIST_UNSCANNED_FORMAT = "cannot scan {total}: {counts}"
LIST_NO_SOURCE_TEXT = "no source"
LIST_PART_JOIN = ", "
LIST_TAIL_JOIN = "; "
#: The meta a walked Sector whose list holds no market carries, never ``SECTOR_EXHAUSTED_TEXT``.
EMPTY_ORDER_META_FORMAT = "no market listed: {source}"
#: What one walked market's activity line adds: the list its row came from.
MARKET_SOURCE_FORMAT = "{line} · listed by {source}"
GROUP_SOURCE_FORMAT = "{source}, kept to {group}"
GROUP_NAME_JOIN = ", "
FUTURES_ORDER_SOURCE_FORMAT = "{source}, {expiring} expiring, {perpetual} perpetual"
FUTURES_REFUSED_SOURCE_FORMAT = "no contract list: {refusal}"
FUTURES_NONE_IN_CLASS_FORMAT = "{venue} lists no contract market in {asset_class}"
FUTURES_UNFIGURED_SOURCE_FORMAT = (
    "{venue} contract markets in list order, no volume figure"
)
#: What the order line adds for the futures products one class took on, and
#: for the products the venue's own record placed in no class at all.
FUTURES_JOINED_SOURCE_FORMAT = "{source}; {count} futures product(s) joined: {joined}"
FUTURES_UNJOINED_SOURCE_FORMAT = "{source}; {joined}"
ORDER_VENUE_JOIN = ", "
ORDER_LOG_FORMAT = "ATA-SPM order for {asset_class}: {line}"
VOLUME_FIGURE_REFUSED_LOG = "volume figure refused for %s: %s"

#: The share a bullish bot feeds to the bot on the opposite market condition.
OPPOSING_TRADES_PROFIT_SHARE_PCT = 50
OPPOSING_TRADES_NOUN = "opposing trades"
OPPOSING_TRADES_FOUND_FORMAT = (
    "{count} {noun}. {share}% of profit goes to the opposite side."
)
#: A pair needs one long market against one short one, so a finished scan that
#: kept none names where its funnel closed rather than only that it is empty.
OPPOSING_TRADES_FUNNEL_FORMAT = (
    "Scan finished. {covered} market(s) read, {directed} with a direction, "
    "{tested} pair(s) tested, none held equilibrium."
)

READY_TO_SEND_ZONE = "ready_to_send"
TOPOLOGIES_ZONE = "topologies"
PHANTOM_HTF_ZONE = "phantom_htf"

READY_TO_SEND_GROUP_TITLE = "ATA-SPM Ready to Send"
TOPOLOGIES_GROUP_TITLE = "Bot Swarm Topologies"
PHANTOM_HTF_GROUP_TITLE = "Phantom Bot HTF Signals"

PHANTOM_HTF_UNWIRED_TEXT = "Phantom Bot source not wired."
PHANTOM_HTF_NONE_FORMAT = "No bot runs a phantom timeframe. {count} bot(s) read."

#: One Phantom Bot HTF Signals entry: the bot's market and its two timeframes.
PHANTOM_HEADLINE_FORMAT = "{symbol} {primary} with phantom {phantom}"
PHANTOM_PANEL_LABEL_FORMAT = "{primary} with phantom {phantom}"
PHANTOM_PANEL_TOOLTIP_FORMAT = (
    "The Indicator Voting Panel of {symbol}, at the bot's timeframe and at its "
    "phantom's."
)
PHANTOM_READ_FORMAT = "{timeframe} Comp {comp} Conf {conf}"
PHANTOM_CONF_FORMAT = "{value:.0%}"
PHANTOM_PART_JOIN = " · "
PHANTOM_GATES_NAME_FORMAT = "{timeframe} gates"
PHANTOM_POSITION_NAME_FORMAT = "{timeframe} position"
PHANTOM_NOT_READ_TEXT = "the phantom has not read yet."
PHANTOM_NOT_RUN_FORMAT = (
    "Scrum {scrum} and Fold {fold} did not run. They read the bot's position, "
    "at {primary}."
)
PHANTOM_LABEL_JOIN = ", "
PHANTOM_TEST_FORMAT = (
    "The bot's own scrum and fold gate chains, at {primary} and at the phantom "
    "{phantom}."
)
PHANTOM_WINDOW_FORMAT = (
    "{primary}: the bot's last tick. {phantom}: the phantom's last read."
)
PHANTOM_WHY_FORMAT = (
    "Phantom bots are on, and {phantom} is the one phantom timeframe this bot runs."
)
#: The bot attribute ``ScrummingBot.tick`` writes its ``VotingSummary`` to.
SUMMARY_ATTRIBUTE = "_last_summary"
#: The key one fleet status names its bot under.
BOT_ID_KEY = "bot_id"
#: The request parameter ``live_view_model`` hands the fleet's bot lookup under.
PHANTOM_LOOKUP_PARAM = "phantom_lookup"

#: The gate-light grid an open Phantom Bot HTF Signals entry draws.
LIGHTS_PART = "gate-lights"
LIGHTS_TITLE_FORMAT = "{symbol} gate lights"
LIGHTS_TOOLTIP = "Each light is one gate, at the bot's timeframe and at its phantom's."
LIGHT_CELL_WIDTH_PX = 54
LIGHT_STYLE_FORMAT = "background-color: {color};"
LIGHT_TOOLTIP_FORMAT = "{timeframe} {side} {label}: {state}"
LIGHT_STATE_SPLIT = "_"
LIGHT_STATE_JOIN = " "

READY_TO_SEND_UNWIRED_TEXT = "Phase source not wired. Nothing to approve."
READY_TO_SEND_NO_RUN_TEXT = "No run yet. Nothing to approve."
READY_TO_SEND_NONE_TEXT = "The last scan left no post. Nothing to approve."
READY_TO_SEND_HOLDS_FORMAT = "{count} post(s) waiting. Approve or decline each."
NO_POSTS = 0


APPROVE_LABEL = "Approve"
DECLINE_LABEL = "Decline"
POST_SELECTED_LABEL = "Post Selected"
POST_ALL_LABEL = "Post All"
FULL_AUTO_LABEL = "Send Bucket Full Auto"
CHART_FOLDER_LABEL = "Chart Folder"
SETTINGS_LABEL = "Settings"

APPROVE_PART = "approve-button"
DECLINE_PART = "decline-button"
POST_SELECTED_PART = "post-selected"
POST_ALL_PART = "post-all"
FULL_AUTO_PART = "full-auto"
CHART_FOLDER_PART = "chart-folder"
SETTINGS_PART = "settings-button"
SETTING_FIELD_PART = "setting-field"
THUMBNAIL_PART = "post-thumbnail"
CONNECT_PART = "connect-button"
BACK_PART = "back-button"
ZONES_PART = "zones-button"

#: Every press ``MarketInspectorScreenModel.push_action`` answers, which is
#: how the Electron host knows which key to send as one.
PUSH_PARTS = (
    APPROVE_PART,
    DECLINE_PART,
    POST_SELECTED_PART,
    POST_ALL_PART,
    FULL_AUTO_PART,
    CHART_FOLDER_PART,
    SETTINGS_PART,
    THUMBNAIL_PART,
    CONNECT_PART,
    BACK_PART,
    ZONES_PART,
)

#: Sized here rather than by their own text, so the Qt widget and the page
#: report one box.
PUSH_BUTTON_HEIGHT_PX = 36
FIELD_HEIGHT_PX = 37
APPROVE_WIDTH_PX = 100
DECLINE_WIDTH_PX = 92
#: Each Ready to Send button's least width, its own label's width and padding.
POST_SELECTED_WIDTH_PX = 144
POST_ALL_WIDTH_PX = 104
FULL_AUTO_WIDTH_PX = 184
CHART_FOLDER_WIDTH_PX = 136
SETTINGS_WIDTH_PX = 96
SCAN_NOW_WIDTH_PX = 108

#: Every credential box's part name, which is what a page reports back when
#: the operator types into one.
CREDENTIAL_FIELD_KEYS = ata_spm_push.CREDENTIAL_FIELD_KEYS

#: The two pages the ATA-SPM zone shows in place of its stepper. Level 1 is
#: the accounts, categories and settings; Level 1A is one venue's sign-in.
LEVEL_ONE = "level-1"
LEVEL_ONE_A = "level-1a"

SM_ACCOUNTS_TITLE = "SM Accounts"
ASSET_CATEGORY_TITLE = "Asset Category"
ATA_SETTINGS_TITLE = "Settings"

VENUE_BUTTON_PART = "venue-button"
ASSET_CATEGORY_PART = "asset-category"
CREDENTIAL_PAGE_PART = "credential-page"
CREDENTIAL_MESSAGE_PART = "credential-message"
SECTION_TITLE_PART = "section-title"
ENDPOINT_LINE_PART = "endpoint-line"
SCOPES_LINE_PART = "scopes-line"
REGISTRATION_LINE_PART = "registration-line"
SIGN_IN_LINE_PART = "sign-in-line"
REDIRECT_LINE_PART = "redirect-line"
PREREQUISITE_LINE_PART = "prerequisite-line"

VENUE_BUTTON_WIDTH_PX = 108
ASSET_CATEGORY_WIDTH_PX = 108
CONNECT_WIDTH_PX = 96
BACK_WIDTH_PX = 76

#: The pressed look every checkable button on this screen draws: a venue whose
#: credential is held, a lit Sector or Sub-sector, and a ticked timeframe.
#: The page paints the same two tokens through its ``data-scan-state`` rule,
#: so neither side leaves the state to the platform's own default.
CHECKED_BUTTON_STYLE = (
    f"QPushButton:checked{{background:{ds.PRIMARY};color:{ds.ON_PRIMARY};"
    f"border:1px solid {ds.PRIMARY};}}"
)

CONNECT_LABEL = "Connect"
BACK_LABEL = "Back"
VENUE_TOOLTIP_FORMAT = "{target} credentials · {state}"
#: What one credential box carries, naming the field and the venue it belongs to.
CREDENTIAL_FIELD_TOOLTIP_FORMAT = (
    "{label} for {target}. Held in the vault when you leave the box."
)
CATEGORY_TOOLTIP_FORMAT = "Light {name} to scan it, as its Sector button does."
CONNECT_TOOLTIP = "Sign in to this venue and hold the credential in the vault."
BACK_TOOLTIP = "Leave this venue's page without signing in."
ZONES_TOOLTIP = "Leave the accounts page for the three scan zones."
ENDPOINT_LINE_FORMAT = "Posts to {endpoint}"
SCOPES_LINE_FORMAT = "Scopes {scopes}"
REGISTRATION_LINE_FORMAT = "Register first: {registration}"
SIGN_IN_LINE_FORMAT = "Connect opens your browser on {address}"
#: What a venue answering at its own desktop redirect carries instead. Its
#: sign-in opens inside the program, and no system browser is involved.
SIGN_IN_VIEW_LINE_FORMAT = "Connect opens a sign-in window in Acervator on {address}"
#: What a venue with typed fields and no authorize address carries: the
#: boxes are held as they are left, and Connect checks their form.
SIGN_IN_TYPED_TEXT = (
    "Connect checks what you typed and holds it. No browser opens and no "
    "venue is reached."
)
#: What a venue whose row names no field carries.
SIGN_IN_NONE_TEXT = (
    "No sign-in. The post goes through the venue folder and the compose address."
)
REDIRECT_LINE_FORMAT = "Redirect address to register: {redirect}"
NO_REDIRECT_TEXT = "Redirect address to register: none, this venue issues no token"
NO_SCOPES_TEXT = "Scopes none"
PREREQUISITE_LINE_FORMAT = "Before it works: {prerequisite}"
SCOPE_SEPARATOR = " · "
NO_MESSAGE_TEXT = ""

APPROVE_TOOLTIP = "Approve this post so Post All and Full Auto release it."
DECLINE_TOOLTIP = "Decline this post. No button sends a declined post."
POST_SELECTED_TOOLTIP = "Send the post on screen, at no more than the configured rate."
POST_ALL_TOOLTIP = "Send every approved post, at no more than the configured rate."
FULL_AUTO_TOOLTIP = "Release approved posts without a click, at the configured rate."
CHART_FOLDER_TOOLTIP = (
    "Open the chart image folder in the file browser. One folder per venue, "
    "each holding its image and message."
)
SETTINGS_TOOLTIP = "Show the ATA-SPM accounts page, or the scan page."
CREDENTIAL_FIELD_WIDTH_PX = 160
SETTING_FIELD_WIDTH_PX = 160
SETTINGS_ROW_SPACING_PX = 6
SETTINGS_LABEL_WIDTH_PX = 150


def columns_for(
    available: int, cell: int, spacing: int = SETTINGS_ROW_SPACING_PX
) -> int:
    """How many ``cell`` wide cells a pane of ``available`` holds on one line.

    Every Level 1 and Level 1A group breaks at this count in both builds, and
    one ``spacing`` is left clear past the last cell so the Qt grid and the
    page's own ``calc(100% - gap)`` wrap at the same pane width.
    """
    step = cell + spacing
    if available < step:
        return 1
    return available // step


def wrap_lines(widths: Any, available: Any, spacing: Any) -> list:
    """How many ``widths`` each line of ``available`` holds with ``spacing`` between, as a page's flex wrap breaks."""
    counts: list = []
    used = 0
    held = 0
    for width in [int(one) for one in widths]:
        grown = used + (int(spacing) if held else 0) + width
        if held and grown > int(available):
            counts.append(held)
            used, held = width, 1
            continue
        used, held = grown, held + 1
    if held:
        counts.append(held)
    return counts


def line_widths(widths: Any, grows: Any, available: Any, spacing: Any) -> list:
    """Each item's width on one line: its ``widths`` entry plus an equal share of the spare among the ``grows`` items."""
    least = [int(one) for one in widths]
    flags = [bool(one) for one in grows]
    if not any(flags):
        flags = [True] * len(least)
    spare = int(available) - sum(least) - int(spacing) * max(0, len(least) - 1)
    if spare <= 0:
        return [min(one, max(0, int(available))) for one in least]
    takers = [at for at, flag in enumerate(flags) if flag]
    share, odd = divmod(spare, len(takers))
    held = list(least)
    for rank, at in enumerate(takers):
        held[at] += share + (1 if rank < odd else 0)
    return held


CREDENTIAL_ROW_WIDTH_PX = (
    SETTINGS_LABEL_WIDTH_PX + SETTINGS_ROW_SPACING_PX + CREDENTIAL_FIELD_WIDTH_PX
)
SETTING_ROW_WIDTH_PX = (
    SETTINGS_LABEL_WIDTH_PX + SETTINGS_ROW_SPACING_PX + SETTING_FIELD_WIDTH_PX
)

#: Every ATA-SPM setting a phase reads, with the wording its row carries.
SETTING_MAX_POSTS = "max_posts_per_hour"
SETTING_MAX_INDICATORS = "max_supporting_indicators"
SETTING_CONFIRMATION_SHARE = "confirmation_share_pct"
SETTING_CONFIRMATION_CANDLES = "confirmation_candles"
SETTING_MESSAGE_FORMAT = "message_format"
SETTING_HITS_PER_SCAN = "hits_per_scan"
SETTING_ROWS = (
    (SETTING_MAX_POSTS, "Max posts per hour"),
    (SETTING_MAX_INDICATORS, "Max supporting indicators"),
    (SETTING_CONFIRMATION_SHARE, "Confirmation share %"),
    (SETTING_CONFIRMATION_CANDLES, "Confirmation read candles"),
    (SETTING_MESSAGE_FORMAT, "Standardised message text"),
    (SETTING_HITS_PER_SCAN, "Hits per scan"),
)
#: The description each setting box carries, keyed as ``SETTING_ROWS`` keys it.
SETTING_TOOLTIPS = {
    SETTING_MAX_POSTS: "The ceiling on posts sent in one hour, which SendRate obeys.",
    SETTING_MAX_INDICATORS: (
        "How many supporting indicators a post's message may draw under."
    ),
    SETTING_CONFIRMATION_SHARE: (
        "The share of the run to the Bollinger midline a confirmation reads."
    ),
    SETTING_CONFIRMATION_CANDLES: (
        "The closed candles a confirmation waits for after the first read."
    ),
    SETTING_MESSAGE_FORMAT: (
        "The standardised text every post carries, with its own value slots."
    ),
    SETTING_HITS_PER_SCAN: "The hits an empty-field Scan Now stops at.",
}
COUNT_SETTINGS = (
    SETTING_MAX_POSTS,
    SETTING_MAX_INDICATORS,
    SETTING_CONFIRMATION_SHARE,
    SETTING_CONFIRMATION_CANDLES,
    SETTING_HITS_PER_SCAN,
)

#: The chart one bucket post carries, at its thumbnail and its larger size.
THUMBNAIL_WIDTH_PX = 120
THUMBNAIL_HEIGHT_PX = 36
PREVIEW_WIDTH_PX = 320
PREVIEW_HEIGHT_PX = 160

#: The PNG ``post_chart`` carries: a data address the page's ``img`` and the Qt
#: ``_PostChart`` both decode, and the header ``png_size`` reads the size from.
IMAGE_DATA_PREFIX = "data:image/png;base64,"
IMAGE_FORMAT = "PNG"
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"
PNG_SIZE_OFFSET = 16
PNG_SIZE_FORMAT = ">II"
NO_IMAGE_SIZE = (0, 0)
IMAGE_CACHE_ENTRIES = 64
THUMBNAIL_COLUMNS = 40
PREVIEW_COLUMNS = 80
CHART_BORDER_PX = 1
CHART_PAD_PX = 2
CHART_LINE_PX = 1
CHART_CLOSE_PX = 4
PREVIEW_PART = "post-preview"
CHART_COLUMN_PART = "chart-column"
CHART_BAND_PART = "chart-band"
CHART_CLOSE_PART = "chart-close"
CHART_BOX_STYLE_FORMAT = "border: {border}px solid {color};"
CHART_TOOLTIP_FORMAT = "{symbol} {label} · {vote} · press for the larger chart."
STRIP_TEXT_FORMAT = (
    "lower {lower:g} · middle {middle:g} · upper {upper:g} "
    "· last close {close:g} · band position {band:.4f}"
)
STRIP_TEXT_PART = "strip-text"
CHART_LOW_FLOOR = 0.0
CHART_FLAT_SPAN = 1.0

#: The Indicator Voting Panel an open ATA-SMP or Phantom Bot entry draws.
PANEL_PART = "ata-voting-panel"
PANEL_CELL_PART = "ata-voting-cell"
PANEL_TABLE_ROW_PART = "ata-voting-row"
PANEL_GROUP_PART = "ata-voting-group"
PANEL_LINE_PART = "ata-voting-line"
PANEL_TF_WIDTH_PX = 44
PANEL_CELL_WIDTH_PX = 58
PANEL_NET_WIDTH_PX = 52
PANEL_CONF_WIDTH_PX = 96
PANEL_ROW_HEIGHT_PX = 18
PANEL_TABLE_GAP_PX = 6
PANEL_PLAIN_COLOR = "#cccccc"
PANEL_BOX_STYLE = "border: 1px solid #333;"
#: The tint's alpha is a percentage, which Qt and CSS read alike; a byte
#: alpha reads as a different colour on one of the two.
PANEL_CELL_STYLE_FORMAT = (
    "color: {color}; background-color: rgba({red}, {green}, {blue}, {alpha:.1f}%); "
    "font-size: 11px;"
)
PANEL_HEADER_STYLE_FORMAT = "color: {color}; font-size: 11px; font-weight: bold;"
PANEL_TITLE_FORMAT = "{symbol} {label}   {summary}"
PANEL_SUMMARY_FORMAT = "▲ {bullish}  ▼ {bearish}  ─ {neutral}"
PANEL_TOOLTIP_FORMAT = "The Indicator Voting Panel ATA-SMP read for {symbol}."

#: What ``scan_panel`` writes where a called panel writes its call timeframe.
#: The market under read has no call, and its rows name every timeframe.
SCAN_PANEL_LABEL = "reading"

#: The gate chain result the same open entry draws beside the panel.
GATE_NAME = "Gate chain"
GATE_DISTANCE_TAG = "distance"
GATE_ROW_TAG_FORMAT = "{side} {name}"
GATE_ROW_FORMAT = "{state} {detail}"
GATE_COUNT_FORMAT = (
    "{ran} of {total} gate(s) ran · {latched} latched · {blocked} blocked "
    "· {stood_down} did not run"
)
GATE_DISTANCE_FORMAT = "opposing trade distance {pct:.2f}% · landing strip {strip}"
NO_GATE_TEXT = "No gate ran. The chart carried too few candles."
NO_STRIP_TEXT = "none"

#: The ticker and the bull or bear word the bucket draws beside its thumbnail.
VOTE_PART = "post-vote"
VOTE_STYLE_FORMAT = "color: {color}; font-weight: bold; font-size: 13px;"

#: The ticker line is sized here, not by the width its own text takes, so
#: the vote word beside it sits in one place in every host.
BUCKET_HEADLINE_WIDTH_PX = 96

BUCKET_HEADLINE_FORMAT = "{symbol} {label}"
BUCKET_DETAIL_NAME_FORMAT = "{target} {symbol} line {at}"
BUCKET_FOLLOW_UP_FORMAT = "{phase} · {target} · follow-up on {follows}"
BUCKET_METHOD_FORMAT = (
    "{phase} · {target} · {bars} candles, last close {close:g} "
    "· band position {band:.4f}"
)

PUSH_ACTION_SET = "push.action"
CREDENTIAL_STORED = "credential.stored"
CREDENTIAL_REFUSED = "credential.refused"
CREDENTIAL_PAGE_OPENED = "credential.opened"
CREDENTIAL_PAGE_CLOSED = "credential.closed"
CREDENTIAL_PAGE_REFUSED = "credential.unknown_target"
SETTING_WRITTEN = "setting.written"
SETTINGS_PAGE_TOGGLED = "settings.toggled"

#: The Bot Swarm Topologies zone carries the proposal pane, not a status line.
NO_TEXT_LINE = ""

RIGHT_ZONE_KEYS = (READY_TO_SEND_ZONE, TOPOLOGIES_ZONE, PHANTOM_HTF_ZONE)
RIGHT_ZONE_TITLES = (
    READY_TO_SEND_GROUP_TITLE,
    TOPOLOGIES_GROUP_TITLE,
    PHANTOM_HTF_GROUP_TITLE,
)

ARBITRAGE_UNWIRED_TEXT = "Exchange source not wired."
ARBITRAGE_NO_VENUE_TEXT = "No exchange connected."
ARBITRAGE_ONE_VENUE_FORMAT = (
    "1 venue connected: {names}. A second venue is needed to compare."
)
ARBITRAGE_VENUES_FORMAT = "{count} venues connected: {names}."
VENUE_SEPARATOR = ", "
ONE_VENUE = 1

#: The frame a themed ``QGroupBox`` draws round one left module. Measured
#: 1 px on the running widget, whose ``contentsRect`` starts at x 1.
MODULE_FRAME_PX = 1

#: A page zone's margins inside its frame; the top holds the 24 px legend and
#: the 6 px ``GROUP_SPACING_PX`` under it.
MODULE_MARGINS_PX = (9, 30, 9, 9)

#: A Qt zone's own group rule: no padding under the title, for the theme's 24 px.
ZONE_GROUP_STYLE = "QGroupBox { padding-top: 0px; }"

#: A Qt zone layout's margins inside its frame; the top is its 6 px row spacing.
ZONE_LAYOUT_MARGINS_PX = (9, 6, 9, 9)

#: The spacing between the controls of a zone's stepper row.
STEP_ROW_SPACING_PX = ATA_ROW_SPACING_PX

#: The least width of the stepper's arrows, their spacing and the position line.
STEP_GROUP_WIDTH_PX = (
    2 * STEP_BUTTON_WIDTH_PX + 2 * ENTRY_SPACING_PX + POSITION_WIDTH_PX
)

#: The flex grow a page control taking its line's spare width carries, against 1.
SPARE_WIDTH_WEIGHT = 1000

#: Each zone's controls before its stepper's arrows: part, least width, and
#: whether it takes the row's spare width.
STEP_ROW_LEADS = {
    OPPOSING_TRADES_MODULE: (
        (REFRESH_PART, REFRESH_BUTTON_WIDTH_PX, False),
        (STATUS_PART, 0, True),
    ),
    READY_TO_SEND_ZONE: (
        (POST_SELECTED_PART, POST_SELECTED_WIDTH_PX, False),
        (POST_ALL_PART, POST_ALL_WIDTH_PX, False),
        (FULL_AUTO_PART, FULL_AUTO_WIDTH_PX, False),
        (CHART_FOLDER_PART, CHART_FOLDER_WIDTH_PX, False),
    ),
}


def step_row_lead(key: Any) -> list:
    """The ``STEP_ROW_LEADS`` rows of zone ``key``, as published lists; empty for a zone with none."""
    return [list(one) for one in STEP_ROW_LEADS.get(str(key), ())]


def step_group_grows(lead: Any) -> bool:
    """Whether the stepper's own group takes its row's spare width, which it does when no ``lead`` row does."""
    return not any(bool(list(one)[2]) for one in lead)


#: The padding the theme gives ``QGroupBox::title``, as left, top, right and
#: bottom. The title is drawn in the group's own margin, so it takes no row.
MODULE_TITLE_PADDING_PX = (12, 4, 12, 4)

# The themed QPushButton, measured off the running Refresh button.
BUTTON_PADDING_PX = (20, 8, 20, 8)
BUTTON_FONT_WEIGHT = "bold"

#: The padding and border the theme gives ``QLineEdit`` and ``QComboBox``,
#: as left, top, right and bottom.
FIELD_PADDING_PX = (12, 8, 12, 8)
FIELD_BORDER_PX = 1

LEFT_MODULE_KEYS = (ATA_SPM_MODULE, OPPOSING_TRADES_MODULE, ARBITRAGE_MODULE)
LEFT_MODULE_TITLES = (
    ATA_SPM_GROUP_TITLE,
    OPPOSING_TRADES_GROUP_TITLE,
    ARBITRAGE_GROUP_TITLE,
)
#: The share of the left pane's height each ``LEFT_MODULE_KEYS`` zone takes.
#: ATA-SPM takes two, so its control rows and its entry both stay in view.
LEFT_MODULE_SHARES = (2, 1, 1)

SPLITTER_ORIENTATION = "Horizontal"
SPLITTER_STRETCH = (1, 1)
SPLITTER_SIZES_PX = (800, 800)
SPLITTER_PANES = 2

#: The drag handle between the two panes. Both builds set it: the window calls
#: ``setHandleWidth`` and the page draws it as the split row's gap, so the two
#: panes are the same width in either build and a group wraps at the same count.
SPLITTER_HANDLE_PX = 7

OUTER_MARGINS_PX = (0, 0, 0, 0)
OUTER_SPACING_PX = 0
LEFT_MARGINS_PX = (6, 6, 6, 6)
LEFT_SPACING_PX = 6
PER_BOT_SPACING_PX = 8

PER_BOT_MARGINS_PX = (11, 11, 11, 11)
GROUP_MARGINS_PX = (11, 11, 11, 11)
GROUP_SPACING_PX = 6

SIGNAL_ENTRY_LONG_HIGH = "ENTRY_LONG_HIGH"
SIGNAL_ENTRY_LONG = "ENTRY_LONG"
SIGNAL_ENTRY_SHORT_HIGH = "ENTRY_SHORT_HIGH"
SIGNAL_ENTRY_SHORT = "ENTRY_SHORT"
SIGNAL_WATCHLIST = "WATCHLIST"

COLOR_ENTRY_LONG_HIGH = "#00ff88"
COLOR_ENTRY_LONG = "#66cc99"
COLOR_ENTRY_SHORT_HIGH = "#ff3366"
COLOR_ENTRY_SHORT = "#ff9966"
COLOR_WATCHLIST = "#ffcc00"
COLOR_OTHER = "#888"
COLOR_ACTIVE = "#00ccff"
COLOR_CORRELATION = "#ffcc66"
COLOR_METHOD = "#00cccc"
NO_COLOR = ""
NO_CELL = None

#: What Level 1A draws its message in. Every other line on that page is plain
#: body text, so a message in body text reads as more of the page's own prose.
MESSAGE_REFUSED_COLOUR = ds.ERROR
MESSAGE_ACCEPTED_COLOUR = ds.SUCCESS

#: The strip marker colour each bucket vote draws in, and the fill behind it.
VOTE_COLORS = {
    ata_spm_push.VOTE_BULL: COLOR_ENTRY_LONG_HIGH,
    ata_spm_push.VOTE_BEAR: COLOR_ENTRY_SHORT_HIGH,
}
VOTE_FILL_COLORS = {
    ata_spm_push.VOTE_BULL: COLOR_ENTRY_LONG,
    ata_spm_push.VOTE_BEAR: COLOR_ENTRY_SHORT,
}

TAG_UPPER = "▲"
TAG_LOWER = "▼"
TAG_MIDDLE = "·"
TIGHT_SUFFIX = " T"
NO_TIGHT_SUFFIX = ""
EMPTY_TIMEFRAME = "—"
TIMEFRAME_FORMAT = "{tag} bb={bb_position:.2f} z={z_score:+.2f}{tight}"

ACTIVE_YES = "yes"
ACTIVE_NO = "—"
SCORE_FORMAT = "{score:.2f}"
CORRELATION_FORMAT = "{correlation:+.3f}"
PAIR_SIDE_FORMAT = "{symbol} ({signal})"

#: The Push to Sim button, on an open Opposing Trades entry and in the topology
#: preview, and the one part name both report.
PUSH_TO_SIM_PART = "push-to-sim-button"
PUSH_TO_SIM_LABEL = "Push to Sim"
PUSH_TO_SIM_TOOLTIP = (
    "Hold this candidate's bots under the Simulator's Back Test mode and leave "
    "the Sim tab in that mode."
)
PUSH_TO_SIM_WIDTH_PX = 108

#: The Trading Gate Activity lines a Push to Sim press leaves on both Inspector hosts.
PUSH_NO_CANDIDATE_TEXT = "Push to Sim: nothing is on show to push."
PUSH_UNWIRED_TEXT = (
    "Push to Sim: no Simulator is wired, so nothing was pushed and no mode moved."
)
PUSH_FAILED_FORMAT = "Push to Sim failed: {error}. No mode moved."
PUSH_PUSHED_FORMAT = "Pushed {held} bot(s) to the Simulator; its run mode is {mode}."


#: The Push to Paper button, drawn beside Push to Sim on an open Opposing
#: Trades entry and in the topology preview, and the one part name both report.
PUSH_TO_PAPER_PART = "push-to-paper-button"
PUSH_TO_PAPER_LABEL = "Push to Paper"
PUSH_TO_PAPER_TOOLTIP = (
    "Spawn this candidate's bots on the Paper Trader, which trades the "
    "venue's own data."
)
PUSH_TO_PAPER_WIDTH_PX = 120

#: The Trading Gate Activity lines a Push to Paper press leaves on both Inspector hosts.
PUSH_PAPER_NO_CANDIDATE_TEXT = "Push to Paper: nothing is on show to push."
PUSH_PAPER_UNWIRED_TEXT = (
    "Push to Paper: no Paper Trader is wired, so nothing was pushed and no "
    "paper bot was spawned."
)
PUSH_PAPER_FAILED_FORMAT = "Push to Paper failed: {error}. No paper bot was spawned."
PUSH_PAPER_PUSHED_FORMAT = (
    "Pushed {held} bot(s) to the Paper Trader on {venue}; {wires} wire(s) "
    "travelled with them."
)


def push_failed_line(error: Any) -> str:
    """The Trading Gate Activity line for a Push to Sim whose handler raised."""
    return PUSH_FAILED_FORMAT.format(error=error)


def push_paper_failed_line(error: Any) -> str:
    """``PUSH_PAPER_FAILED_FORMAT`` over the ``error`` a Push to Paper handler
    raised."""
    return PUSH_PAPER_FAILED_FORMAT.format(error=error)


def push_paper_outcome_line(answered: Any) -> str:
    """The Trading Gate Activity line for what the Push to Paper handler answered.

    A ``refused`` text is echoed as it stands, and otherwise
    ``PUSH_PAPER_PUSHED_FORMAT`` reports the spawned count, the venue and the
    wire count, with no run mode named.
    """
    held = answered if isinstance(answered, dict) else {}
    refusal = str(held.get("refused") or "")
    if refusal:
        return refusal
    return PUSH_PAPER_PUSHED_FORMAT.format(
        held=int(held.get("held") or 0),
        venue=str(held.get("venue") or ""),
        wires=int(held.get("wires") or 0),
    )


def push_outcome_line(answered: Any) -> str:
    """The Trading Gate Activity line for what the Push to Sim handler answered.

    A ``refused`` text is echoed as it stands, so the Inspector reports the
    refusal the Simulator wrote; otherwise the held count and the mode in force
    are reported.
    """
    held = answered if isinstance(answered, dict) else {}
    refusal = str(held.get("refused") or "")
    if refusal:
        return refusal
    return PUSH_PUSHED_FORMAT.format(
        held=int(held.get("held") or 0), mode=str(held.get("mode") or "")
    )


PAIR_SCORE_FORMAT = "{score:.2f}"

MINUTE_S = 60
HOUR_S = 3600
DAY_S = 86400
NO_AGE_S = 0.0
AGE_SECONDS_FORMAT = "{count}s"
AGE_MINUTES_FORMAT = "{count} min"
AGE_HOURS_FORMAT = "{hours}h"
AGE_HOURS_MINUTES_FORMAT = "{hours}h {minutes}m"
AGE_DAYS_FORMAT = "{count} days"

#: The fetch report sources ``fetch_htf_universe`` writes for a venue read
#: and for a press naming no venue.
SOURCE_EXCHANGE = "exchange"
SOURCE_NO_VENUE = "no-venue"
SOURCE_CACHE = "cache"
SOURCE_ERROR = "error"
SOURCE_NETWORK_PARTIAL = "network-partial"
SOURCE_UNKNOWN = "?"

STATUS_VENUE_FORMAT = "Live from {venue}  ·  {count} markets  ·  just now"
STATUS_NO_VENUE_TEXT = (
    "Refresh read nothing: no connected venue lists crypto markets. Connect one."
)
STATUS_CACHE_FORMAT = "Snapshot {age} old  ·  {count} markets"
STATUS_CACHE_FALLBACK_FORMAT = "  ·  fallback: {error}"
STATUS_ERROR_FORMAT = "Fetch failed: {error}"
STATUS_PARTIAL_FORMAT = "Network partial: {error}"
UNKNOWN_ERROR_TEXT = "unknown"
NO_CANDLES_TEXT = "no OHLC"

NOT_WIRED_TEXT = (
    "Exchange source not wired — restart the app " "after connecting an exchange."
)
FETCHING_TEXT = "Fetching…"
SCHEDULER_ERROR_FORMAT = "Scheduler error: {error}"
ANALYZER_ERROR_FORMAT = "Analyzer error: {error}"
#: A scan that stopped on an absent package names the package, not the traceback.
ANALYZER_MISSING_PACKAGE_FORMAT = (
    "Opposing Pairs needs {package}, which this build left out"
)
ANALYZER_UNAVAILABLE_TEXT = "Analyzer unavailable."

FETCH_FAILED_LOG = "market inspector fetch failed: %s"
SCAN_FAILED_LOG = "market inspector scan failed: %s"
TOPOLOGIES_MISSING_LOG = "topologies pane unavailable: %s"
ATA_RUN_FAILED_LOG = "ATA-SPM run read failed: %s"
SECTOR_MAP_FAILED_LOG = "sector map read failed: %s"
CHART_FOLDER_OPENED_LOG = "ATA chart folder opened: %s"
CHART_FOLDER_FAILED_LOG = "ATA chart folder %s not opened: %s"
HANDLER_REFUSED_TEXT = "the operating system's handler refused"
CANDLE_READ_FAILED_LOG = "scanned candle read failed on %s %s: %s"
VOLUME_READ_FAILED_LOG = "quote volume read failed for %s: %s"
CONNECTORS_READ_FAILED_LOG = "exchange connector read failed: %s"
MARKET_RULES_FAILED_LOG = "market rule read failed: %s"

SCAN_NOT_ASKED = "not_asked"
SCAN_RUNNING = "running"
SCAN_FINISHED = "finished"
SCAN_PHASES = (SCAN_NOT_ASKED, SCAN_RUNNING, SCAN_FINISHED)

SCAN_STARTED_TOPIC = "market_inspector.scan_started"
SCAN_FINISHED_TOPIC = "market_inspector.scan_finished"

SIGNALS_NOUN = "markets"
PAIRS_NOUN = "opposing pairs"

SCANNING_FORMAT = "Scanning for {noun}…"
SCAN_EMPTY_FORMAT = "Scan finished. No {noun} found."
NO_SCAN_FORMAT = "No scan yet. Press Refresh to look for {noun}."

UNKNOWN_SOURCE = "?"
NO_DURATION_S = 0.0
SCAN_STARTED_LOG = (
    "market inspector scan started: forced=%s connectors=%d active_symbols=%d"
)
SCAN_FINISHED_LOG = (
    "market inspector scan finished: %d market(s), %d signal(s), "
    "%d pair(s) in %.2fs source=%s%s"
)
SCAN_ERROR_SUFFIX = " error={error}"
COUNT_READ_FAILED_LOG = "market inspector count read failed: %s"

ERROR_META_SOURCE = SOURCE_ERROR
ERROR_META_AGE_S = 0.0
ERROR_META_COUNT = 0

PER_BOT_UNAVAILABLE_TEXT = "Market Inspector analyzer unavailable."

STRONG_OPEN = "<b>"
STRONG_CLOSE = "</b>"
BREAK_TAG = "<br>"
STRONG_WEIGHT = "bold"
NO_BREAKS = 0
NO_PIECE = ""

NO_SCAN_HEADLINE = "No Market Inspector scan yet."
NO_SCAN_BREAKS = 2
NO_SCAN_BODY = (
    "Open the Market Inspector top-level tab and press "
    "Refresh to populate. The scan runs across the top-50 "
    "CoinGecko markets on daily and weekly candles; results "
    "are shared between the top-level tab and this per-bot "
    "view."
)


def marked_text(lead: str, strong: str, breaks: int, tail: str) -> str:
    """One label's text with its emphasis and line breaks as Qt markup."""
    return lead + STRONG_OPEN + strong + STRONG_CLOSE + BREAK_TAG * breaks + tail


NO_SCAN_TEXT = marked_text(NO_PIECE, NO_SCAN_HEADLINE, NO_SCAN_BREAKS, NO_SCAN_BODY)
NO_SCAN_STYLE = "color: #aaa; padding: 12px;"
NO_SCAN_WORD_WRAP = True

OWN_CARD_TITLE_FORMAT = "This Bot's Asset — {asset}"
UNKNOWN_ASSET_MARK = "?"
THIS_ASSET_TEXT = "this asset"
NO_SIGNAL_FORMAT = (
    "No signal for {asset} in the current "
    "scan. The universe covers CoinGecko top-50; markets "
    "outside that set are not tracked."
)
SIGNAL_LINE_LEAD = "Signal: "
SIGNAL_LINE_MARK = "{signal}"
SIGNAL_LINE_TAIL_FORMAT = "  |  Score: {score:.2f}  |  Direction: {direction}"
SIGNAL_LINE_FORMAT = marked_text(
    SIGNAL_LINE_LEAD, SIGNAL_LINE_MARK, NO_BREAKS, SIGNAL_LINE_TAIL_FORMAT
)
SIGNAL_LINE_STYLE_FORMAT = "color: {color}; font-size: 13px;"
NO_DIRECTION_MARK = "—"
TIMEFRAME_KEYS = ("1d", "1w")
TIMEFRAME_LINE_FORMAT = "{key}: {reading}"

HIGHER_GROUP_TITLE = "Higher-Scoring Markets (top-5)"
HIGHER_LIMIT = 5
NO_SCORE = 0.0
HIGHER_ROW_FORMAT = "{symbol}  ·  {signal}  ·  score {score:.2f}"
HIGHER_ROW_ACTIVE_SUFFIX = "  ·  ACTIVE"
HIGHER_ROW_QUIET_SUFFIX = ""
HIGHER_ROW_STYLE_FORMAT = "color: {color}; font-family: monospace;"

PER_BOT_PAIRS_GROUP_TITLE = "Opposing Pairs Featuring This Asset"
PER_BOT_PAIR_FORMAT = (
    "{long_symbol} (long) ⇄ " "{short_symbol} (short)  ·  " "corr {correlation:+.3f}"
)

NO_STYLE = ""
NO_WORD_WRAP = False
LABEL_ELEMENT = "label"
GROUP_ELEMENT = "group"
STRETCH_ELEMENT = "stretch"

SYMBOL_SEPARATOR = "/"
NO_SYMBOL = ""
NO_ASSET = ""

TIMERS: dict = {}
TIMER_DELAYS_MS: tuple = ()
BUS_TOPICS: tuple = ()

ACTIONS = {
    "refresh_clicked": "start_fetch",
    "adopt_requested": "set_adopt_handler",
    "zone_stepped": "step_zone",
    "zone_toggled": "toggle_zone",
    "push_pressed": "push_action",
    "venue_pressed": "open_credentials",
    "credential_typed": "set_credential_text",
    "credential_held": "hold_credential",
    "setting_written": "set_setting",
}

SCREEN_BUILT = "screen.built"
ACTIVE_SYMBOLS_SET = "active.set"
STATUS_WRITTEN = "status.written"
ANALYZER_UNREACHABLE = "analyzer.unreachable"
PAIRS_DRAWN = "pairs.drawn"
FETCH_BLOCKED = "fetch.blocked"
FETCH_UNWIRED = "fetch.unwired"
FETCH_NO_VENUE = "fetch.no_venue"
FETCH_SCHEDULED = "fetch.scheduled"
FETCH_SCHEDULER_FAILED = "fetch.scheduler_failed"
FETCH_FAILED = "fetch.failed"
FETCH_ANSWERED = "fetch.answered"
SCAN_FAILED = "scan.failed"
SCAN_DONE = "scan.done"
SCAN_STARTED = "scan.started"
SCAN_RECORDED = "scan.recorded"
PROGRESS_WRITTEN = "progress.written"
STORE_HANDED = "store.handed"
STORE_UNREACHABLE = "store.unreachable"
SOURCE_HANDED = "source.handed"
SOURCE_UNREACHABLE = "source.unreachable"
ADOPT_WIRED = "adopt.wired"
ADOPT_UNREACHABLE = "adopt.unreachable"
EXCHANGE_SOURCE_SET = "exchange.set"
ATA_SOURCE_SET = "ata_run.set"
ATA_SOURCES_SET = "ata_sources.set"
SECTOR_TEXT_SET = "sector.text"
TOGGLE_PRESSED = "sector.toggle"
SCAN_HELD = "scan.held"
TIMEFRAME_TOGGLED = "sector.timeframe"
SCAN_NOW_RUN = "scan_now.run"
SCAN_NOW_UNNAMED = "scan_now.unnamed"
SCAN_NOW_REFUSED = "scan_now.refused"
SCAN_ALL_RUN = "scan_all.run"
ZONE_STEPPED = "zone.stepped"
ZONE_TOGGLED = "zone.toggled"
PHANTOM_SOURCE_SET = "phantom.set"

CALL_NAMES = (
    SCREEN_BUILT,
    ACTIVE_SYMBOLS_SET,
    STATUS_WRITTEN,
    ANALYZER_UNREACHABLE,
    PAIRS_DRAWN,
    FETCH_BLOCKED,
    FETCH_UNWIRED,
    FETCH_NO_VENUE,
    FETCH_SCHEDULED,
    FETCH_SCHEDULER_FAILED,
    FETCH_FAILED,
    FETCH_ANSWERED,
    SCAN_FAILED,
    SCAN_DONE,
    SCAN_STARTED,
    SCAN_RECORDED,
    PROGRESS_WRITTEN,
    STORE_HANDED,
    STORE_UNREACHABLE,
    SOURCE_HANDED,
    SOURCE_UNREACHABLE,
    ADOPT_WIRED,
    ADOPT_UNREACHABLE,
    EXCHANGE_SOURCE_SET,
    ATA_SOURCE_SET,
    ATA_SOURCES_SET,
    SECTOR_TEXT_SET,
    TOGGLE_PRESSED,
    SCAN_HELD,
    TIMEFRAME_TOGGLED,
    SCAN_NOW_RUN,
    SCAN_NOW_UNNAMED,
    SCAN_ALL_RUN,
    ZONE_STEPPED,
    ZONE_TOGGLED,
    PUSH_ACTION_SET,
    CREDENTIAL_STORED,
    CREDENTIAL_REFUSED,
    CREDENTIAL_PAGE_OPENED,
    CREDENTIAL_PAGE_CLOSED,
    CREDENTIAL_PAGE_REFUSED,
    SETTING_WRITTEN,
    SETTINGS_PAGE_TOGGLED,
    PHANTOM_SOURCE_SET,
)


def age_text(seconds: Any) -> str:
    """How old a snapshot is, in the words the status line uses."""
    span = max(NO_AGE_S, float(seconds))
    if span < MINUTE_S:
        return AGE_SECONDS_FORMAT.format(count=int(span))
    if span < HOUR_S:
        return AGE_MINUTES_FORMAT.format(count=int(span / MINUTE_S))
    if span < DAY_S:
        hours = int(span / HOUR_S)
        minutes = int((span % HOUR_S) / MINUTE_S)
        if minutes:
            return AGE_HOURS_MINUTES_FORMAT.format(hours=hours, minutes=minutes)
        return AGE_HOURS_FORMAT.format(hours=hours)
    return AGE_DAYS_FORMAT.format(count=int(span / DAY_S))


def signal_color(signal: Any) -> str:
    """The colour one signal name is drawn in."""
    if signal.startswith(SIGNAL_ENTRY_LONG_HIGH):
        return COLOR_ENTRY_LONG_HIGH
    if signal.startswith(SIGNAL_ENTRY_LONG):
        return COLOR_ENTRY_LONG
    if signal.startswith(SIGNAL_ENTRY_SHORT_HIGH):
        return COLOR_ENTRY_SHORT_HIGH
    if signal.startswith(SIGNAL_ENTRY_SHORT):
        return COLOR_ENTRY_SHORT
    if signal == SIGNAL_WATCHLIST:
        return COLOR_WATCHLIST
    return COLOR_OTHER


def timeframe_text(reading: Any) -> str:
    """One timeframe cell: the extreme mark, the band position and the z."""
    if reading is None:
        return EMPTY_TIMEFRAME
    if reading.at_upper_extreme:
        tag = TAG_UPPER
    elif reading.at_lower_extreme:
        tag = TAG_LOWER
    else:
        tag = TAG_MIDDLE
    tight = TIGHT_SUFFIX if reading.tightening else NO_TIGHT_SUFFIX
    return TIMEFRAME_FORMAT.format(
        tag=tag,
        bb_position=reading.bb_position,
        z_score=reading.z_score,
        tight=tight,
    )


def status_text(meta: Any) -> str:
    """The status line for one fetch report."""
    found = meta or {}
    source = found.get("source", SOURCE_UNKNOWN)
    age = float(found.get("age_seconds", NO_AGE_S) or NO_AGE_S)
    count = int(found.get("symbol_count", 0) or 0)
    error = found.get("error")
    if source == SOURCE_EXCHANGE:
        venue = found.get("venue") or SOURCE_UNKNOWN
        return STATUS_VENUE_FORMAT.format(venue=venue, count=count)
    if source == SOURCE_NO_VENUE:
        return STATUS_NO_VENUE_TEXT
    if source == SOURCE_CACHE:
        line = STATUS_CACHE_FORMAT.format(age=age_text(age), count=count)
        if error:
            line += STATUS_CACHE_FALLBACK_FORMAT.format(error=error)
        return line
    if source == SOURCE_ERROR:
        return STATUS_ERROR_FORMAT.format(error=error or UNKNOWN_ERROR_TEXT)
    if source == SOURCE_NETWORK_PARTIAL:
        return STATUS_PARTIAL_FORMAT.format(error=error or NO_CANDLES_TEXT)
    return STATUS_INITIAL_TEXT


def active_symbols_from(bot_statuses: Any) -> set:
    """The base assets the running fleet already trades."""
    found: set = set()
    for status in bot_statuses or []:
        symbol = status.get("symbol", NO_SYMBOL)
        if SYMBOL_SEPARATOR in symbol:
            found.add(symbol.split(SYMBOL_SEPARATOR)[0].upper())
        elif symbol:
            found.add(symbol.upper())
    return found


def asset_of(bot: Any) -> str:
    """One bot's base asset, or nothing when the symbol cannot be read."""
    try:
        symbol = getattr(bot.config, "symbol", NO_SYMBOL)
        if SYMBOL_SEPARATOR in symbol:
            return symbol.split(SYMBOL_SEPARATOR)[0].upper()
        return symbol.upper()
    except Exception:
        return NO_ASSET


def set_row_count(rows: list, count: int, columns: int) -> list:
    """Grow `rows` with blank rows, or drop the rows past `count`.

    A row that survives keeps the cells it already holds, which is what
    a table does when it is told how many rows it now has.
    """
    while len(rows) > count:
        rows.pop()
    while len(rows) < count:
        rows.append([[NO_CELL, NO_CELL] for _ in range(columns)])
    return rows


def fill_pair_row(cells: list, pair: Any) -> None:
    """Write the seven Opposing Pairs cells of one row, left to right."""
    method = getattr(pair, "method", None)
    cells[0] = [
        PAIR_SIDE_FORMAT.format(
            symbol=pair.long_side.symbol, signal=pair.long_side.signal
        ),
        NO_COLOR,
    ]
    cells[1] = [
        PAIR_SIDE_FORMAT.format(
            symbol=pair.short_side.symbol, signal=pair.short_side.signal
        ),
        NO_COLOR,
    ]
    cells[2] = [method.label if method else NO_METHOD_TEXT, COLOR_METHOD]
    cells[3] = [method.window_text if method else NO_METHOD_TEXT, NO_COLOR]
    cells[4] = [method.statistic_text if method else NO_METHOD_TEXT, NO_COLOR]
    cells[5] = [
        CORRELATION_FORMAT.format(correlation=pair.correlation_30d),
        COLOR_CORRELATION,
    ]
    cells[6] = [
        PAIR_SCORE_FORMAT.format(score=pair.long_side.score + pair.short_side.score),
        NO_COLOR,
    ]


def empty_table_text(scan_state: Any, noun: Any) -> str:
    """The sentence an empty table carries for one scan state.

    ``SCAN_NOT_ASKED``, ``SCAN_RUNNING`` and ``SCAN_FINISHED`` each get
    their own wording, so the three never read alike.
    """
    if scan_state == SCAN_RUNNING:
        return SCANNING_FORMAT.format(noun=noun)
    if scan_state == SCAN_FINISHED:
        return SCAN_EMPTY_FORMAT.format(noun=noun)
    return NO_SCAN_FORMAT.format(noun=noun)


def ata_spm_text(run: Any) -> str:
    """The ATA-SPM region's line for what the phase source reports.

    ``None`` says no source is wired, an empty report says no run has
    been made, and a report carrying a phase names it beside the count
    the Ready to Send bucket holds.
    """
    if run is None:
        return ATA_SPM_UNWIRED_TEXT
    phase = str(run.get(ATA_SPM_PHASE_KEY) or "")
    if not phase:
        return ATA_SPM_NO_RUN_TEXT
    return ATA_SPM_RUN_FORMAT.format(
        phase=phase, count=int(run.get(ATA_SPM_READY_KEY) or 0)
    )


def ata_spm_zone_text(run: Any, sector_count: Any, note: Any = "") -> str:
    """The ATA-SPM zone's line for the run it holds and the scans added.

    A ``note`` the last press left is what the zone says, and a zone holding
    no scan reads ``ATA_SPM_NO_SECTOR_TEXT``.
    """
    if note:
        return str(note)
    if not int(sector_count or 0):
        return ATA_SPM_NO_SECTOR_TEXT
    return ata_spm_text(run)


def phase_row(phase: Any, tag: Any, value: Any) -> list:
    """One expanded line, named for the phase and the thing it reports on.

    The name carries ``tag`` so two rows of one phase never share a name.
    """
    return detail_row(PHASE_ROW_NAME_FORMAT.format(phase=phase, tag=tag), value)


def market_timeframe_reading(scan: Any, frame: Any) -> str:
    """One timeframe's verdict for a one-market scan: ``MARKET_HIT_READING``,
    ``MARKET_REFUSED_READING`` or ``MARKET_NO_VOTE_READING``."""
    vote = next((one for one in frame.votes if one.symbol == scan.ticker), None)
    if vote is None:
        return ata_spm.MARKET_NO_VOTE_READING
    if scan.hit_on(frame.timeframe) is not None:
        return ata_spm.MARKET_HIT_READING.format(direction=vote.direction_text)
    return ata_spm.MARKET_REFUSED_READING.format(direction=vote.direction_text)


def market_timeframe_rows(scan: Any) -> list:
    """One ``phase_row`` per timeframe of a one-market scan, carrying the
    candle count ``TimeframeScan.read`` holds and ``market_timeframe_reading``."""
    return [
        phase_row(
            PHASE_ONE_NAME,
            ata_spm.timeframe_label(frame.timeframe),
            ata_spm.MARKET_TIMEFRAME_FORMAT.format(
                candles=int(frame.read.get(scan.ticker, ata_spm.NO_CANDLES)),
                reading=market_timeframe_reading(scan, frame),
            ),
        )
        for frame in scan.timeframes
    ]


def order_holds_back(scan: Any) -> bool:
    """Whether one scan's order names products it kept off ``listings``.

    ``MarketOrder.dead`` and ``MarketOrder.unplaced`` are the two it keeps
    back, and a scan with no order holds nothing back.
    """
    order = getattr(scan, "order", None)
    if order is None:
        return False
    return bool(getattr(order, "dead", ()) or getattr(order, "unplaced", ()))


def phase_one_rows(scan: Any) -> list:
    """The expanded lines phase one leaves: one per timeframe scanned.

    ``scan.unlisted`` and ``scan.unserved`` each take a line of their own, so a
    venue gap never reads as a timeframe that voted nothing; a by-volume scan
    opens with ``ata_spm.order_line`` under ``ORDER_TAG``, and a one-market
    scan's rows come from ``market_timeframe_rows``.

    A scan whose ``note`` stands still carries that order line while its order
    kept products off the list, so a list emptied by the admission reports its
    count rather than reading as nothing found.
    """
    if scan.note:
        rows = [detail_row(PHASE_NOTE_NAME, scan.note)]
        if order_holds_back(scan):
            rows.append(
                phase_row(
                    PHASE_ONE_NAME,
                    ORDER_TAG,
                    ata_spm.order_line(scan.order, scan.markets_read),
                )
            )
    elif not scan.timeframes:
        rows = [detail_row(PHASE_NOTE_NAME, ata_spm.NO_TIMEFRAME_TEXT)]
    elif scan.ticker:
        rows = market_timeframe_rows(scan)
    else:
        rows = [
            phase_row(
                PHASE_ONE_NAME,
                ata_spm.timeframe_label(one.timeframe),
                ata_spm.TIMEFRAME_VOTE_FORMAT.format(
                    votes=len(one.votes),
                    unread=len(one.unread),
                    short=len(getattr(one, "short", ()) or ()),
                    floor=ata_spm.MIN_CANDLES_TO_VOTE,
                ),
            )
            for one in scan.timeframes
        ]
        if ata_spm.walks_order(scan):
            rows.insert(
                0,
                phase_row(
                    PHASE_ONE_NAME,
                    ORDER_TAG,
                    ata_spm.order_line(scan.order, scan.markets_read),
                ),
            )
    unlisted = tuple(getattr(scan, "unlisted", ()) or ())
    if unlisted and not scan.note:
        rows.append(
            phase_row(
                PHASE_ONE_NAME,
                UNLISTED_TAG,
                ata_spm.UNLISTED_TEXT.format(
                    symbols=ata_spm.SYMBOL_SEPARATOR.join(unlisted)
                ),
            )
        )
    unserved = tuple(getattr(scan, "unserved", ()) or ())
    if unserved:
        labels = ata_spm.AGREEMENT_LABEL_SEPARATOR.join(
            ata_spm.timeframe_label(one) for one in unserved
        )
        venue = str(getattr(scan, "venue", "") or "")
        rows.append(
            phase_row(
                PHASE_ONE_NAME,
                UNSERVED_TAG,
                (
                    ata_spm.UNSERVED_VENUE_TEXT.format(venue=venue, labels=labels)
                    if venue
                    else ata_spm.UNSERVED_TEXT.format(labels=labels)
                ),
            )
        )
    return rows


def phase_two_rows(calls: Any) -> list:
    """The expanded lines phase two leaves: one per reversal call."""
    if not calls:
        return [detail_row(PHASE_TWO_NAME, NO_CALL_TEXT)]
    return [
        phase_row(
            PHASE_TWO_NAME,
            CALL_TAG_FORMAT.format(
                symbol=one.symbol, label=ata_spm.timeframe_label(one.timeframe)
            ),
            ata_spm.CALL_META_FORMAT.format(
                direction=one.direction_text,
                net=one.net_score,
                confidence=ata_spm.confidence_pct(one.confidence),
                band=one.band_position,
            ),
        )
        for one in calls
    ]


def phase_three_rows(pulls: Any) -> list:
    """The expanded lines phase three leaves: the chart, its bands and each message.

    An ``ata_spm.IndicatorMessage`` is the whole line, so ``phase_row``
    writes nothing in front of it.
    """
    rows: list = []
    for one in pulls:
        tag = CALL_TAG_FORMAT.format(
            symbol=one.symbol, label=ata_spm.timeframe_label(one.timeframe)
        )
        rows.append(
            phase_row(
                PHASE_THREE_NAME,
                tag,
                ata_spm.CHART_LINE_FORMAT.format(bars=one.bars, close=one.last_close),
            )
        )
        rows.append(
            phase_row(
                PHASE_THREE_NAME,
                BAND_TAG_FORMAT.format(symbol=one.symbol),
                ata_spm.BAND_LINE_FORMAT.format(
                    lower=one.band_lower,
                    middle=one.band_middle,
                    upper=one.band_upper,
                ),
            )
        )
        rows.extend(
            [
                MESSAGE_ROW_NAME_FORMAT.format(symbol=one.symbol, label=msg.label),
                msg.message,
            ]
            for msg in one.messages
        )
    return rows


def phase_seven_rows(outcomes: Any) -> list:
    """The expanded lines phase seven leaves: one per call it followed up.

    Each line carries the original call, the outcome and its evidence.
    """
    held = list(outcomes or [])
    if not held:
        return [detail_row(PHASE_SEVEN_NAME, NO_FOLLOW_UP_TEXT)]
    return [
        phase_row(
            PHASE_SEVEN_NAME,
            CALL_TAG_FORMAT.format(
                symbol=one.call.symbol,
                label=ata_spm.timeframe_label(one.call.timeframe),
            ),
            one.line,
        )
        for one in held
    ]


def phase_eight_rows(scan: Any, pulls: Any) -> list:
    """The expanded lines phase eight leaves: the count measured, then each vote.

    The first line names the timeframes scanned against the round the
    machine measured, and each later line is one call's agreement.
    """
    available = len(ata_spm.timeframes_for(scan.asset_class))
    rows = [
        phase_row(
            PHASE_EIGHT_NAME,
            scan.sector,
            ata_spm.TIMEFRAME_COUNT_FORMAT.format(
                scanned=len(scan.timeframes),
                available=available,
                seconds=scan.round_seconds,
            ),
        )
    ]
    if scan.deferred:
        rows.append(
            phase_row(
                PHASE_EIGHT_NAME,
                DEFERRED_TAG,
                ata_spm.TIMEFRAME_DEFERRED_FORMAT.format(
                    scanned=len(scan.timeframes),
                    available=available,
                    labels=ata_spm.AGREEMENT_LABEL_SEPARATOR.join(
                        ata_spm.timeframe_label(one) for one in scan.deferred
                    ),
                ),
            )
        )
    rows.extend(
        phase_row(
            PHASE_EIGHT_NAME,
            CALL_TAG_FORMAT.format(
                symbol=one.symbol, label=ata_spm.timeframe_label(one.timeframe)
            ),
            one.agreement.text,
        )
        for one in pulls
        if one.agreement is not None
    )
    return rows


def unread_symbols(scan: Any) -> tuple:
    """Every symbol one scan read no candles for, on every timeframe it ran.

    A symbol that voted on one timeframe is not named, so the sentence only
    carries the assets nothing at all came back for.
    """
    frames = list(getattr(scan, "timeframes", ()) or ())
    if not frames:
        return ()
    unread = set(frames[0].unread)
    for one in frames[1:]:
        unread &= set(one.unread)
    return tuple(sorted(unread))


def no_call_text(scan: Any) -> str:
    """The method line one sector with no reversal call carries.

    A scan that read no candles names the symbols outright rather than
    reporting a vote that never happened.
    """
    names = unread_symbols(scan)
    if not names:
        return NO_CALL_TEXT
    listed = ata_spm.SYMBOL_SEPARATOR.join(names[:UNREAD_SYMBOL_CAP])
    if len(names) > UNREAD_SYMBOL_CAP:
        listed = UNREAD_MORE_FORMAT.format(
            symbols=listed, count=len(names) - UNREAD_SYMBOL_CAP
        )
    missing = NO_CANDLE_TEXT.format(symbols=listed)
    if scan.refusal:
        missing = REFUSAL_SAID_FORMAT.format(
            text=missing, venue=scan.venue or UNNAMED_VENUE_TEXT, refusal=scan.refusal
        )
    if not scan.votes:
        return missing
    return METHOD_SENTENCE_JOIN.join((NO_CALL_TEXT, missing))


def entry_headline(scan: Any) -> str:
    """The line one scan's zone entry is named by: market, by-volume, map-order
    or sector; ``MarketOrder.by_volume`` tells the middle two apart."""
    if scan.ticker:
        return ata_spm.MARKET_LINE_FORMAT.format(
            ticker=scan.ticker, asset_class=scan.asset_class
        )
    if ata_spm.walks_order(scan):
        if scan.order.by_volume:
            return ata_spm.VOLUME_LINE_FORMAT.format(asset_class=scan.asset_class)
        return ata_spm.MAP_ORDER_LINE_FORMAT.format(asset_class=scan.asset_class)
    return ata_spm.SECTOR_LINE_FORMAT.format(
        sector=scan.sector, asset_class=scan.asset_class
    )


def entry_meta(scan: Any, calls: Any) -> str:
    """The counts one scan's zone entry carries: market, by-volume or sector.

    A by-volume scan counts the markets it read and says what stopped it,
    ``ata_spm.STOPPED_AT_TARGET_TEXT`` or ``ata_spm.SECTOR_EXHAUSTED_TEXT``;
    one whose list held no market carries ``EMPTY_ORDER_META_FORMAT`` instead.
    """
    if scan.ticker:
        return ata_spm.MARKET_META_FORMAT.format(
            venue=scan.venue or ata_spm.NO_VENUE_NAME,
            votes=len(scan.votes),
            hits=len(calls),
        )
    if ata_spm.walks_order(scan) and not scan.order.listings:
        return EMPTY_ORDER_META_FORMAT.format(source=scan.order.source_line)
    if ata_spm.walks_order(scan):
        return ata_spm.VOLUME_META_FORMAT.format(
            read=scan.markets_read,
            hits=len(calls),
            stop=(
                ata_spm.STOPPED_AT_TARGET_TEXT
                if scan.stopped_at_target
                else ata_spm.SECTOR_EXHAUSTED_TEXT
            ),
        )
    return ata_spm.SECTOR_META_FORMAT.format(
        assets=len(scan.assets), votes=len(scan.votes), calls=len(calls)
    )


def sector_entry(scan: Any, pulls: Any, follow_ups: Any = ()) -> dict:
    """One scan as the entry the ATA-SPM zone steps through.

    ``entry_headline`` and ``entry_meta`` say whether the scan read one market
    or a whole sector, and ``held`` narrows ``pulls`` to this scan's assets.
    """
    calls = scan.calls
    assets = set(scan.assets)
    held = [one for one in pulls if one.symbol in assets]
    strongest = calls[0] if calls else None
    return zone_entry(
        entry_headline(scan),
        entry_meta(scan, calls),
        detail=(
            phase_one_rows(scan)
            + phase_two_rows(calls)
            + phase_three_rows(held)
            + phase_seven_rows(follow_ups)
            + phase_eight_rows(scan, held)
        ),
        panels=[
            drawn for drawn in (voting_panel(one) for one in held) if drawn is not None
        ],
        method_text=(
            ata_spm.CALL_LINE_FORMAT.format(
                symbol=strongest.symbol,
                label=ata_spm.timeframe_label(strongest.timeframe),
                direction=strongest.direction_text,
            )
            if strongest is not None
            else scan.note or no_call_text(scan)
        ),
    )


def sector_row(sector: Any) -> list:
    """One sector as the control row reads it: name, class and its check boxes."""
    return [sector.name, sector.asset_class, sector.boxes()]


def vote_color(vote: Any) -> str:
    """The colour one bull or bear vote draws its ticker and last close in."""
    return VOTE_COLORS.get(str(vote), COLOR_OTHER)


def vote_fill_color(vote: Any) -> str:
    """The colour one bull or bear vote fills its chart columns in."""
    return VOTE_FILL_COLORS.get(str(vote), COLOR_OTHER)


def chart_closes(closes: Any, columns: Any) -> list:
    """``columns`` closes sampled evenly, the last close always kept."""
    held = [float(one) for one in closes or ()]
    wanted = int(columns)
    if not held or wanted <= 0:
        return []
    if wanted == 1 or len(held) <= wanted:
        return held[-1:] if wanted == 1 else held
    last = len(held) - 1
    return [held[round(one * last / (wanted - 1))] for one in range(wanted)]


def chart_range(prices: Any) -> tuple:
    """The lowest and highest price one chart draws between, never equal."""
    held = [float(one) for one in prices]
    if not held:
        return (CHART_LOW_FLOOR, CHART_LOW_FLOOR + CHART_FLAT_SPAN)
    low = min(held)
    high = max(held)
    if high <= low:
        return (low, low + CHART_FLAT_SPAN)
    return (low, high)


def chart_row_px(price: Any, low: Any, high: Any, height_px: Any) -> int:
    """The row one price sits on inside ``height_px``, the highest on top."""
    tall = max(1, int(height_px))
    span = float(high) - float(low)
    across = (float(price) - float(low)) / span if span else 0.0
    return max(0, min(tall - 1, round((1.0 - across) * (tall - 1))))


def chart_band_prices(post: Any) -> list:
    """The Bollinger band prices this post's chart draws a rule for."""
    return [
        float(one)
        for one in (post.band_lower, post.band_middle, post.band_upper)
        if float(one) != ata_spm.NO_BAND_VALUE
    ]


def chart_marks(post: Any, width_px: Any, height_px: Any, columns: Any) -> list:
    """Every rectangle one post's chart draws, each as part, box and colour.

    The close columns are drawn first, the band rules over them, and the
    last close last, so nothing the vote turns on is painted over.
    """
    wide = max(1, int(width_px) - 2 * CHART_PAD_PX)
    tall = max(1, int(height_px) - 2 * CHART_PAD_PX)
    drawn = chart_closes(post.closes, columns)
    bands = chart_band_prices(post)
    low, high = chart_range(drawn + bands)
    step = wide / len(drawn) if drawn else wide
    fill = vote_fill_color(post.vote)
    marks = []
    for column, price in enumerate(drawn):
        row = chart_row_px(price, low, high, tall)
        marks.append(
            [
                CHART_COLUMN_PART,
                CHART_PAD_PX + round(column * step),
                CHART_PAD_PX + row,
                max(1, round(step)),
                max(CHART_LINE_PX, tall - row),
                fill,
            ]
        )
    for price in bands:
        marks.append(
            [
                CHART_BAND_PART,
                CHART_PAD_PX,
                CHART_PAD_PX + chart_row_px(price, low, high, tall),
                wide,
                CHART_LINE_PX,
                COLOR_OTHER,
            ]
        )
    if drawn:
        marks.append(
            [
                CHART_CLOSE_PART,
                CHART_PAD_PX + max(0, wide - CHART_CLOSE_PX),
                CHART_PAD_PX
                + max(
                    0, chart_row_px(drawn[-1], low, high, tall) - CHART_CLOSE_PX // 2
                ),
                CHART_CLOSE_PX,
                CHART_CLOSE_PX,
                vote_color(post.vote),
            ]
        )
    return marks


def png_size(raw: bytes) -> tuple:
    """The width and height a PNG header declares, or ``NO_IMAGE_SIZE``."""
    if not raw.startswith(PNG_SIGNATURE) or len(raw) < PNG_SIZE_OFFSET + 8:
        return NO_IMAGE_SIZE
    width, height = struct.unpack_from(PNG_SIZE_FORMAT, raw, PNG_SIZE_OFFSET)
    return (int(width), int(height))


@lru_cache(maxsize=IMAGE_CACHE_ENTRIES)
def _image_data(path: str, stamp: int, size: int) -> tuple:
    """The PNG at ``path`` as its data address and its size; ``stamp`` and
    ``size`` key the cache so a rewritten file is read again."""
    del stamp, size
    raw = Path(path).read_bytes()
    width, height = png_size(raw)
    if (width, height) == NO_IMAGE_SIZE:
        return ("", NO_IMAGE_SIZE)
    return (IMAGE_DATA_PREFIX + base64.b64encode(raw).decode("ascii"), (width, height))


def chart_image(path: Any) -> tuple:
    """The painter's PNG one post names, as a data address with its size.

    A post naming no file, or a file that is gone, answers an empty address
    and ``NO_IMAGE_SIZE``, and the entry draws its rectangle strip instead.
    """
    if not path:
        return ("", NO_IMAGE_SIZE)
    try:
        held = Path(str(path)).stat()
    except OSError:
        return ("", NO_IMAGE_SIZE)
    return _image_data(str(path), int(held.st_mtime_ns), int(held.st_size))


def scaled_height(width_px: Any, image_size: Any, fallback_px: Any) -> int:
    """The height ``width_px`` takes at the image's own aspect, or the fallback."""
    width, height = image_size
    if width <= 0 or height <= 0:
        return int(fallback_px)
    return max(1, int(round(int(width_px) * height / width)))


def post_chart(post: Any, wide: Any = False) -> dict:
    """The chart one bucket post carries, as its thumbnail or its larger view.

    ``wide`` picks ``PREVIEW_WIDTH_PX`` over ``THUMBNAIL_WIDTH_PX``. ``image``
    is the painter's PNG the post's ``image_path`` names, which both hosts
    draw at the box's width; ``chart_marks`` answers the rectangles drawn
    while the post names no file.
    """
    width_px = PREVIEW_WIDTH_PX if wide else THUMBNAIL_WIDTH_PX
    image, image_size = chart_image(getattr(post, "image_path", ""))
    height_px = scaled_height(
        width_px, image_size, PREVIEW_HEIGHT_PX if wide else THUMBNAIL_HEIGHT_PX
    )
    columns = PREVIEW_COLUMNS if wide else THUMBNAIL_COLUMNS
    return {
        "part": PREVIEW_PART if wide else THUMBNAIL_PART,
        "width_px": width_px,
        "height_px": height_px,
        "image": image,
        "image_path": str(getattr(post, "image_path", "") or ""),
        "image_width_px": image_size[0],
        "image_height_px": image_size[1],
        "border_px": CHART_BORDER_PX,
        "column_part": CHART_COLUMN_PART,
        "band_part": CHART_BAND_PART,
        "close_part": CHART_CLOSE_PART,
        "marks": chart_marks(post, width_px, height_px, columns),
        "box_style": CHART_BOX_STYLE_FORMAT.format(
            border=CHART_BORDER_PX, color=COLOR_OTHER
        ),
        "symbol": post.symbol,
        "vote": post.vote,
        "label": ata_spm.timeframe_label(post.timeframe),
        "tooltip": CHART_TOOLTIP_FORMAT.format(
            symbol=post.symbol,
            label=ata_spm.timeframe_label(post.timeframe),
            vote=post.vote,
        ),
        "text": STRIP_TEXT_FORMAT.format(
            lower=post.band_lower,
            middle=post.band_middle,
            upper=post.band_upper,
            close=post.last_close,
            band=post.band_position,
        ),
    }


def post_vote(post: Any) -> list:
    """Whether the vote is bull or bear, as the word and the style beside the ticker."""
    return [
        str(post.vote),
        VOTE_STYLE_FORMAT.format(color=vote_color(post.vote)),
    ]


def panel_cell(width: Any, text: Any, style: Any, tooltip: Any = "") -> list:
    """One Indicator Voting Panel cell: its width, its text and its style."""
    return [PANEL_CELL_PART, int(width), str(text), str(style), str(tooltip)]


def panel_row(cells: Any, height_px: Any = None) -> list:
    """One panel row: how tall it is, and the cells across it."""
    return [
        int(PANEL_ROW_HEIGHT_PX if height_px is None else height_px),
        list(cells),
    ]


def panel_column_widths(subset: Any, aggregates: Any) -> list:
    """One table's column widths, the TF column first."""
    widths = [PANEL_TF_WIDTH_PX] + [PANEL_CELL_WIDTH_PX] * len(list(subset))
    if aggregates:
        widths += [PANEL_NET_WIDTH_PX, PANEL_NET_WIDTH_PX, PANEL_CONF_WIDTH_PX]
    return widths


def panel_cell_style(colors: Any) -> str:
    """One indicator cell's style, from ``indicator_cell_colors``."""
    red, green, blue = list(colors["fill_rgb"])
    return PANEL_CELL_STYLE_FORMAT.format(
        color=colors["text_color"],
        red=red,
        green=green,
        blue=blue,
        alpha=colors["fill_alpha"] / ivp.ALPHA_SCALE * ivp.PERCENT_SCALE,
    )


def panel_header_row(subset: Any, aggregates: Any) -> list:
    """One table's header row: the TF column, its voters and its aggregates."""
    widths = panel_column_widths(subset, aggregates)
    titles = ivp.column_titles(list(subset))[: 1 + len(list(subset))]
    if aggregates:
        titles = titles + list(ivp.AGGREGATE_TITLES)
    groups = [""] + [one[2] for one in subset] + [""] * (len(widths) - len(subset) - 1)
    return panel_row(
        [
            panel_cell(
                widths[at],
                title,
                PANEL_HEADER_STYLE_FORMAT.format(
                    color=ivp.GROUP_COLORS.get(groups[at], PANEL_PLAIN_COLOR)
                ),
            )
            for at, title in enumerate(titles)
        ]
    )


def panel_aggregate_cells(row: Any, widths: Any, first: Any, rows: Any) -> list:
    """The Net, Comp and Conf cells one table row closes with, Comp over every row of ``rows``."""
    cells: list = []
    built = (ivp.net_cell(row), ivp.comp_cell(row, rows), ivp.conf_block_cell(row))
    for at, written in enumerate(built):
        cells.append(
            panel_cell(
                widths[first + at],
                written["text"],
                PANEL_HEADER_STYLE_FORMAT.format(
                    color=written["text_color"] or PANEL_PLAIN_COLOR
                ),
            )
        )
    return cells


def panel_timeframe_row(
    row: Any, timeframe: Any, subset: Any, aggregates: Any, rows: Any
) -> list:
    """One timeframe's row across one table, the TF name first, its Comp over every row of ``rows``."""
    widths = panel_column_widths(subset, aggregates)
    signals = ivp.signals_by_indicator(row)
    cells = [
        panel_cell(
            widths[0],
            str(timeframe),
            PANEL_HEADER_STYLE_FORMAT.format(color=PANEL_PLAIN_COLOR),
        )
    ]
    for at, (key, _label, _group) in enumerate(subset):
        signal = signals.get(key)
        cells.append(
            panel_cell(
                widths[at + 1],
                ivp.indicator_cell_text(key, signal),
                panel_cell_style(ivp.indicator_cell_colors(signal)),
                ivp.indicator_cell_tooltip(key, signal),
            )
        )
    if aggregates:
        cells.extend(panel_aggregate_cells(row, widths, len(list(subset)) + 1, rows))
    return panel_row(cells)


def panel_table(rows: Any, subset: Any, aggregates: Any) -> list:
    """One table: its header row, then one row per timeframe scanned."""
    built = [panel_header_row(subset, aggregates)]
    built.extend(
        panel_timeframe_row(rows[timeframe], timeframe, subset, aggregates, rows)
        for timeframe in ivp.ordered_timeframes(rows)
    )
    return built


def panel_tally(row: Any, key: Any) -> int:
    """One vote count off a panel row, or zero while the row carries none."""
    try:
        return int(float((row or {}).get(str(key)) or 0))
    except (AttributeError, TypeError, ValueError):
        return 0


def panel_summary_text(rows: Any) -> str:
    """The vote tally beside a voting panel title, summed over its timeframes."""
    return PANEL_SUMMARY_FORMAT.format(
        bullish=sum(panel_tally(one, "bullish") for one in (rows or {}).values()),
        bearish=sum(panel_tally(one, "bearish") for one in (rows or {}).values()),
        neutral=sum(panel_tally(one, "neutral") for one in (rows or {}).values()),
    )


def panel_grid(
    symbol: Any, label: Any, rows: Any, lines: Any = (), tooltip: Any = None
) -> Optional[dict]:
    """One Indicator Voting Panel: its title, its two ``panel_table`` tables,
    its ``lines`` and its ``tooltip``, ``PANEL_TOOLTIP_FORMAT`` while none is given.

    ``voting_panel`` and ``scan_panel`` both build through this, so a called
    asset and a market under read draw the same reading the same way.
    """
    held = dict(rows or {})
    if not held:
        return None
    width = sum(panel_column_widths(ivp.ROW_A_INDICATOR_COLS, True))
    title = panel_row(
        [
            panel_cell(
                width,
                PANEL_TITLE_FORMAT.format(
                    symbol=symbol,
                    label=label,
                    summary=panel_summary_text(held),
                ),
                PANEL_HEADER_STYLE_FORMAT.format(color=PANEL_PLAIN_COLOR),
            )
        ]
    )
    gap = panel_row([], PANEL_TABLE_GAP_PX)
    built = (
        [title]
        + panel_table(held, ivp.ROW_A_INDICATOR_COLS, True)
        + [gap]
        + panel_table(held, ivp.ROW_B_INDICATOR_COLS, False)
    )
    return panel_frame(
        PANEL_PART,
        width,
        built,
        lines,
        symbol,
        PANEL_TOOLTIP_FORMAT.format(symbol=symbol) if tooltip is None else tooltip,
    )


def panel_frame(
    part: Any, width: Any, built: Any, lines: Any, symbol: Any, tooltip: Any
) -> dict:
    """One grid an open entry draws: its ``part``, its ``built`` rows and the
    ``lines`` under it, which ``panel_grid`` and ``lights_panel`` both answer."""
    return {
        "part": str(part),
        "width_px": int(width),
        "height_px": sum(one[0] for one in built),
        "cell_part": PANEL_CELL_PART,
        "row_part": PANEL_TABLE_ROW_PART,
        "group_part": PANEL_GROUP_PART,
        "line_part": PANEL_LINE_PART,
        "box_style": PANEL_BOX_STYLE,
        "line_style": DETAIL_STYLE,
        "rows": list(built),
        "lines": list(lines),
        "symbol": str(symbol),
        "tooltip": str(tooltip),
    }


def voting_panel(pull: Any) -> Optional[dict]:
    """The Indicator Voting Panel one scanned asset carries, as its rows.

    The rows are the timeframes ATA-SMP read for this asset alone, and
    every cell is drawn from ``indicator_panel_surface``.
    """
    rows = dict(getattr(pull, "panel", None) or {})
    if not rows:
        return None
    return panel_grid(
        pull.symbol,
        ata_spm.timeframe_label(pull.timeframe),
        rows,
        gate_rows(pull),
    )


def scan_panel(reading: Any) -> Optional[dict]:
    """The Indicator Voting Panel of the market a running walk is reading.

    ``reading`` is ``ata_spm.SectorBoard.progress_panel``, and the panel
    carries no ``gate_rows`` line: no chain has run over the market yet.
    """
    if not reading:
        return None
    symbol, rows = reading
    return panel_grid(symbol, SCAN_PANEL_LABEL, rows)


def gate_rows(pull: Any) -> list:
    """The expanded lines the gate chain leaves for one scanned asset.

    Every gate of both chains is named, and a gate that did not run says
    which state ``ata_gate_scan`` stood it down in.
    """
    scan = getattr(pull, "gates", None)
    tag = CALL_TAG_FORMAT.format(
        symbol=pull.symbol, label=ata_spm.timeframe_label(pull.timeframe)
    )
    if scan is None or not scan.readings:
        return [phase_row(GATE_NAME, tag, NO_GATE_TEXT)]
    rows = [
        phase_row(
            GATE_NAME,
            tag,
            GATE_COUNT_FORMAT.format(
                ran=scan.ran,
                total=len(scan.readings),
                latched=len(scan.latched),
                blocked=len(scan.blocked),
                stood_down=len(scan.not_run),
            ),
        ),
        phase_row(
            GATE_NAME,
            GATE_DISTANCE_TAG,
            GATE_DISTANCE_FORMAT.format(
                pct=pull.otd_pct, strip=pull.landing_strip_side or NO_STRIP_TEXT
            ),
        ),
    ]
    rows.extend(
        phase_row(
            GATE_NAME,
            GATE_ROW_TAG_FORMAT.format(side=one.side, name=one.name),
            GATE_ROW_FORMAT.format(state=one.state, detail=one.detail).strip(),
        )
        for one in scan.readings
    )
    return rows


def action_row(
    part: Any, label: Any, tooltip: Any, width_px: Any, enabled: Any = True
) -> list:
    """One button a zone draws: its part name, its wording, its width and its state."""
    return [part, label, tooltip, bool(enabled), int(width_px)]


def bucket_actions() -> list:
    """Approve and Decline, the two buttons under one post's larger chart."""
    return [
        action_row(APPROVE_PART, APPROVE_LABEL, APPROVE_TOOLTIP, APPROVE_WIDTH_PX),
        action_row(DECLINE_PART, DECLINE_LABEL, DECLINE_TOOLTIP, DECLINE_WIDTH_PX),
    ]


def bucket_detail_rows(held: Any) -> list:
    """The expanded lines one bucket post leaves: the body that would be sent.

    Line zero is the header the post's ``PushTarget`` row carries, which every
    artefact of the post composes.
    """
    post = held.post
    return [
        [
            BUCKET_DETAIL_NAME_FORMAT.format(
                target=post.target, symbol=post.symbol, at=at
            ),
            line,
        ]
        for at, line in enumerate(post.body.splitlines())
    ]


def bucket_method_text(post: Any) -> str:
    """The line one bucket entry carries about the chart behind it.

    A post carrying ``follows`` came from phase seven, so its line names
    the original post rather than the pull.
    """
    if post.follows:
        return BUCKET_FOLLOW_UP_FORMAT.format(
            phase=ata_spm_push.PHASE_FOLLOW_UP_NAME,
            target=post.target,
            follows=post.follows,
        )
    return BUCKET_METHOD_FORMAT.format(
        phase=ata_spm_push.PHASE_BUCKET_NAME,
        target=post.target,
        bars=post.bars,
        close=post.last_close,
        band=post.band_position,
    )


def bucket_badge(held: Any) -> str:
    """The head-row badge: the ``delivery`` of the last press that took the
    post, else the timer's ``follow_up`` status, so either reads without
    scrolling the entry."""
    delivery = str(getattr(held, "delivery", "") or "")
    return delivery or str(getattr(held, "follow_up", "") or "")


def bucket_entry(held: Any) -> dict:
    """One waiting post as the entry the Ready to Send zone steps through.

    ``bucket_badge`` is the head-row badge; the status line under the
    headline carries the venue, the state, the timer's status and the
    last press's outcome together.
    """
    post = held.post
    return zone_entry(
        BUCKET_HEADLINE_FORMAT.format(
            symbol=post.symbol,
            label=ata_spm.timeframe_label(post.timeframe),
        ),
        held.meta,
        detail=bucket_detail_rows(held),
        method_text=bucket_method_text(post),
        thumbnail=post_chart(post),
        preview=post_chart(post, True),
        actions=bucket_actions(),
        vote=post_vote(post),
        headline_width_px=BUCKET_HEADLINE_WIDTH_PX,
        badge=bucket_badge(held),
        badge_style=ENTRY_META_STYLE,
    )


def bucket_entries(bucket: Any) -> list:
    """One entry per post the Ready to Send bucket holds."""
    return [bucket_entry(one) for one in bucket.posts]


def bucket_zone_text(bucket: Any, run: Any) -> str:
    """The Ready to Send zone's line: its own bucket, or what it waits for."""
    if bucket is not None and bucket.posts:
        return bucket.summary()
    return ready_to_send_text(run)


def credential_rows(settings: Any) -> list:
    """One row per push target: its name, whether a credential is held, the wording.

    ``AtaSpmSettings.credential_rows`` publishes no token, and this adds none.
    """
    return [list(one) for one in settings.credential_rows()]


def setting_rows(settings: Any) -> list:
    """One row per ATA-SPM setting a phase reads: its key, wording and value."""
    return [
        [key, label, str(getattr(settings, key, ""))] for key, label in SETTING_ROWS
    ]


def category_rows(lit: Any) -> list:
    """One row per ``ata_spm.ASSET_CLASSES`` name, and whether it is a lit Sector a scan walks."""
    held = {str(one) for one in lit or ()}
    return [[one, one in held] for one in ata_spm.ASSET_CLASSES]


#: A word of a Level 1A line becomes a link only where it names a host and a
#: path. ``video.publish`` carries a dot and no path, and ``/api/submit`` a path
#: and no host, so neither is one.
LINK_SCHEMES = ("https://", "http://")
LINK_DEFAULT_SCHEME = "https://"
LINK_TRAILING = ".,;:)]}"
LINK_TOP_LABEL_MIN = 2
LINK_SPACE = " "
PATH_MARK = "/"
LABEL_MARK = "."
NO_LINK = ""

#: The colour both builds draw a Level 1A link in.
LINK_COLOUR = ds.PRIMARY

#: The part name a Level 1A link reports its press under.
CREDENTIAL_LINK_PART = "credential-link"

#: The ``credential_page`` values drawn as link segments. Each is a fixed text
#: on the venue's own ``ata_spm_push.PushTarget`` row; nothing typed and nothing
#: a venue answered is on this list.
#: The ``credential_page`` list naming which boxes the vault already holds a
#: value for. It carries ``CredentialField`` keys and never a value.
PAGE_HELD_FIELDS = "held_fields"

#: The wording a box whose value the vault holds draws instead of its label.
CREDENTIAL_HELD_PLACEHOLDER = "Held · type to replace"

#: The part name a finished credential box reports itself under.
CREDENTIAL_HELD_PART = "credential-held"

PAGE_ENDPOINT_LINKS = "endpoint_links"
PAGE_REGISTRATION_LINKS = "registration_links"
PAGE_PREREQUISITE_LINKS = "prerequisite_links"
CREDENTIAL_LINK_KEYS = (
    PAGE_ENDPOINT_LINKS,
    PAGE_REGISTRATION_LINKS,
    PAGE_PREREQUISITE_LINKS,
)


def link_address(word: Any) -> str:
    """The whole address one word of a Level 1A line carries, or an empty string.

    A word naming a path and no host is not an address, and neither is a word
    carrying a dot and no path.
    """
    held = str(word).rstrip(LINK_TRAILING)
    if held.startswith(LINK_SCHEMES):
        return held
    if PATH_MARK not in held:
        return NO_LINK
    labels = held.split(PATH_MARK, 1)[0].split(LABEL_MARK)
    if len(labels) < 2 or not all(labels):
        return NO_LINK
    top = labels[-1]
    if len(top) < LINK_TOP_LABEL_MIN or not top.isalpha():
        return NO_LINK
    return LINK_DEFAULT_SCHEME + held


def link_segments(text: Any) -> list:
    """One Level 1A line as ``[words, address]`` pairs, the address empty where plain.

    Both builds draw a line from this, so a word is a link on the page exactly
    where it is a link in the window.
    """
    held: list = []
    for at, word in enumerate(str(text).split(LINK_SPACE)):
        if at:
            held.append([LINK_SPACE, NO_LINK])
        address = link_address(word)
        if not address:
            held.append([word, NO_LINK])
            continue
        bare = word.rstrip(LINK_TRAILING)
        held.append([bare, address])
        if len(bare) < len(word):
            held.append([word[len(bare) :], NO_LINK])
    if not any(one[1] for one in held):
        return [[str(text), NO_LINK]]
    return held


def page_links(board: Any) -> list:
    """Every address the open Level 1A page publishes, and nothing else.

    A host opens an address only where it is on this list, so a page reporting
    one the venue's own ``PushTarget`` row does not carry opens nothing.
    """
    page = credential_page(board)
    held: list = []
    for key in CREDENTIAL_LINK_KEYS:
        for _chunk, address in page.get(key) or []:
            if address and address not in held:
                held.append(address)
    return held


def sign_in_line(target: Any) -> str:
    """The wording one push target's Level 1A page carries for what Connect does.

    ``ata_spm_signin.redirects_to_view`` is what says whether the sign-in opens
    in the system browser or in the view the program draws; a venue with no
    authorize address opens neither.
    """
    if not ata_spm_push.stored_fields(target):
        return SIGN_IN_NONE_TEXT
    address = ata_spm_signin.authorize_address(target)
    if not address:
        return SIGN_IN_TYPED_TEXT
    if ata_spm_signin.redirects_to_view(target):
        return SIGN_IN_VIEW_LINE_FORMAT.format(address=address)
    return SIGN_IN_LINE_FORMAT.format(address=address)


def scopes_line(scopes: Any) -> str:
    """``SCOPES_LINE_FORMAT`` over one row's scopes, or ``NO_SCOPES_TEXT`` for none."""
    held = [str(one) for one in (scopes or ())]
    if not held:
        return NO_SCOPES_TEXT
    return SCOPES_LINE_FORMAT.format(scopes=SCOPE_SEPARATOR.join(held))


def redirect_line(target: Any) -> str:
    """``REDIRECT_LINE_FORMAT`` over the registered redirect, or ``NO_REDIRECT_TEXT``."""
    redirect = ata_spm_signin.registered_redirect(target)
    if not redirect:
        return NO_REDIRECT_TEXT
    return REDIRECT_LINE_FORMAT.format(redirect=redirect)


def message_colour(answered: Any) -> str:
    """The colour Level 1A draws one ``ConnectResult`` in.

    Both builds read this one value, so ``MESSAGE_REFUSED_COLOUR`` cannot reach
    one page and body text the other.
    """
    if answered is None:
        return NO_COLOR
    return MESSAGE_ACCEPTED_COLOUR if answered.ok else MESSAGE_REFUSED_COLOUR


def credential_page(board: Any) -> dict:
    """Every value one push target's Level 1A page is drawn from.

    ``target`` is empty while Level 1 is the page, and ``message`` carries
    what the last ``PushBoard.connect_credentials`` answered.
    """
    found = ata_spm_push.push_target(board.credential_target)
    answered = board.connect_result
    if found is None:
        return {
            "target": NO_SYMBOL,
            "fields": [],
            "endpoint": NO_SYMBOL,
            "scopes": NO_SYMBOL,
            "sign_in": NO_SYMBOL,
            "redirect": NO_SYMBOL,
            "registration": NO_SYMBOL,
            "prerequisite": NO_SYMBOL,
            PAGE_HELD_FIELDS: [],
            PAGE_ENDPOINT_LINKS: [],
            PAGE_REGISTRATION_LINKS: [],
            PAGE_PREREQUISITE_LINKS: [],
            "message": NO_MESSAGE_TEXT,
            "message_colour": NO_COLOR,
            "ok": False,
        }
    return {
        "target": found.name,
        "fields": [[one.key, one.label] for one in found.fields],
        PAGE_HELD_FIELDS: list(board.settings.held_fields(found.name)),
        "endpoint": ENDPOINT_LINE_FORMAT.format(endpoint=found.endpoint),
        "scopes": scopes_line(found.scopes),
        "sign_in": sign_in_line(found.name),
        "redirect": redirect_line(found.name),
        "registration": REGISTRATION_LINE_FORMAT.format(
            registration=found.registration
        ),
        "prerequisite": PREREQUISITE_LINE_FORMAT.format(
            prerequisite=found.prerequisite
        ),
        PAGE_ENDPOINT_LINKS: link_segments(
            ENDPOINT_LINE_FORMAT.format(endpoint=found.endpoint)
        ),
        PAGE_REGISTRATION_LINKS: link_segments(
            REGISTRATION_LINE_FORMAT.format(registration=found.registration)
        ),
        PAGE_PREREQUISITE_LINKS: link_segments(
            PREREQUISITE_LINE_FORMAT.format(prerequisite=found.prerequisite)
        ),
        "message": NO_MESSAGE_TEXT if answered is None else str(answered.detail),
        "message_colour": message_colour(answered),
        "ok": bool(answered is not None and answered.ok),
    }


def settings_page(board: Any, lit: Any = ()) -> dict:
    """Every value Level 1 and Level 1A are drawn from, and which one shows."""
    return {
        "open": bool(board.settings_open),
        "level": LEVEL_ONE_A if board.credential_target else LEVEL_ONE,
        "settings_label": SETTINGS_LABEL,
        "settings_tooltip": SETTINGS_TOOLTIP,
        "settings_part": SETTINGS_PART,
        "setting_part": SETTING_FIELD_PART,
        "venue_part": VENUE_BUTTON_PART,
        "category_part": ASSET_CATEGORY_PART,
        "connect_part": CONNECT_PART,
        "back_part": BACK_PART,
        "zones_part": ZONES_PART,
        "zones_tooltip": ZONES_TOOLTIP,
        "page_part": CREDENTIAL_PAGE_PART,
        "message_part": CREDENTIAL_MESSAGE_PART,
        "title_part": SECTION_TITLE_PART,
        "endpoint_part": ENDPOINT_LINE_PART,
        "scopes_part": SCOPES_LINE_PART,
        "sign_in_part": SIGN_IN_LINE_PART,
        "redirect_part": REDIRECT_LINE_PART,
        "registration_part": REGISTRATION_LINE_PART,
        "prerequisite_part": PREREQUISITE_LINE_PART,
        "link_part": CREDENTIAL_LINK_PART,
        "link_colour": LINK_COLOUR,
        "held_part": CREDENTIAL_HELD_PART,
        "held_placeholder": CREDENTIAL_HELD_PLACEHOLDER,
        "accounts_title": SM_ACCOUNTS_TITLE,
        "category_title": ASSET_CATEGORY_TITLE,
        "settings_title": ATA_SETTINGS_TITLE,
        "connect_label": CONNECT_LABEL,
        "connect_tooltip": CONNECT_TOOLTIP,
        "back_label": BACK_LABEL,
        "back_tooltip": BACK_TOOLTIP,
        "venue_tooltip_format": VENUE_TOOLTIP_FORMAT,
        "category_tooltip_format": CATEGORY_TOOLTIP_FORMAT,
        "credential_rows": credential_rows(board.settings),
        "category_rows": category_rows(lit),
        "setting_rows": setting_rows(board.settings),
        "credential": credential_page(board),
        "credential_width_px": CREDENTIAL_FIELD_WIDTH_PX,
        "setting_width_px": SETTING_FIELD_WIDTH_PX,
        "venue_width_px": VENUE_BUTTON_WIDTH_PX,
        "category_width_px": ASSET_CATEGORY_WIDTH_PX,
        "connect_width_px": CONNECT_WIDTH_PX,
        "back_width_px": BACK_WIDTH_PX,
        "credential_row_width_px": CREDENTIAL_ROW_WIDTH_PX,
        "setting_row_width_px": SETTING_ROW_WIDTH_PX,
        "field_padding_px": list(FIELD_PADDING_PX),
        "field_border_px": FIELD_BORDER_PX,
        "field_height_px": FIELD_HEIGHT_PX,
        "button_height_px": PUSH_BUTTON_HEIGHT_PX,
        "settings_width_px": SETTINGS_WIDTH_PX,
        "label_width_px": SETTINGS_LABEL_WIDTH_PX,
        "row_spacing_px": SETTINGS_ROW_SPACING_PX,
    }


def bucket_skin(board: Any, lit: Any = ()) -> dict:
    """Every value the Ready to Send buttons and the two account pages draw from."""
    bucket = board.bucket
    return {
        "post_selected_label": POST_SELECTED_LABEL,
        "post_selected_tooltip": POST_SELECTED_TOOLTIP,
        "post_selected_part": POST_SELECTED_PART,
        "post_all_label": POST_ALL_LABEL,
        "post_all_tooltip": POST_ALL_TOOLTIP,
        "post_all_part": POST_ALL_PART,
        "full_auto_label": FULL_AUTO_LABEL,
        "full_auto_tooltip": FULL_AUTO_TOOLTIP,
        "full_auto_part": FULL_AUTO_PART,
        "chart_folder_label": CHART_FOLDER_LABEL,
        "chart_folder_tooltip": CHART_FOLDER_TOOLTIP,
        "chart_folder_part": CHART_FOLDER_PART,
        "button_height_px": PUSH_BUTTON_HEIGHT_PX,
        "full_auto_on": bool(bucket.full_auto),
        "full_auto_text": bucket.full_auto_text(),
        "push_parts": list(PUSH_PARTS),
        "row_spacing_px": ATA_ROW_SPACING_PX,
        "summary": bucket.summary(),
        "counts": bucket.counts(),
        "records": bucket.record_lines(),
        "follow_ups": board.follow_up.lines(),
        "watching": len(board.follow_up.calls),
        "targets": list(ata_spm_push.TARGET_NAMES),
        "states": list(ata_spm_push.STATE_WORDS),
        "settings": settings_page(board, lit),
    }


def analyzer_error_text(error: Any) -> str:
    """The status line a scan that did not finish carries.

    An ``ImportError`` answers ``ANALYZER_MISSING_PACKAGE_FORMAT`` with the
    package it names; every other failure answers ``ANALYZER_ERROR_FORMAT``.
    """
    package = getattr(error, "name", "") if isinstance(error, ImportError) else ""
    if package:
        return ANALYZER_MISSING_PACKAGE_FORMAT.format(package=package)
    return ANALYZER_ERROR_FORMAT.format(error=error)


def scan_counts(signals: Any, tested: Any) -> dict:
    """The three counts the Opposing Trades funnel line names.

    ``covered`` is one per market the scan scored, ``directed`` one per market
    that reached long or short, and ``tested`` one per candidate pair.
    """
    scored = list(signals or [])
    return {
        "covered": len(scored),
        "directed": len([one for one in scored if getattr(one, "direction", "")]),
        "tested": len(list(tested or [])),
    }


def opposing_trades_text(scan_state: Any, count: Any, counts: Any = None) -> str:
    """The Opposing Trades region's line for one scan state and pair count.

    An unasked, a running and a finished scan each get their own wording, a
    finished scan holding pairs names the profit share the bullish side feeds
    to the opposite one, and a finished scan holding none names the counts in
    ``counts`` where it has them.
    """
    found = int(count or 0)
    if scan_state == SCAN_FINISHED and not found and counts:
        return OPPOSING_TRADES_FUNNEL_FORMAT.format(
            covered=int(counts.get("covered", 0) or 0),
            directed=int(counts.get("directed", 0) or 0),
            tested=int(counts.get("tested", 0) or 0),
        )
    if scan_state != SCAN_FINISHED or not found:
        return empty_table_text(scan_state, OPPOSING_TRADES_NOUN)
    return OPPOSING_TRADES_FOUND_FORMAT.format(
        count=found,
        noun=OPPOSING_TRADES_NOUN,
        share=OPPOSING_TRADES_PROFIT_SHARE_PCT,
    )


def arbitrage_text(connectors: Any) -> str:
    """The Multi-Exchange Arbitrage region's line for the venues in reach.

    ``None`` says no exchange source is wired, which no caller can
    confuse with a wired source carrying no connector. One venue names
    itself and says a second is needed to compare.
    """
    if connectors is None:
        return ARBITRAGE_UNWIRED_TEXT
    names = sorted(str(one) for one in connectors)
    if not names:
        return ARBITRAGE_NO_VENUE_TEXT
    joined = VENUE_SEPARATOR.join(names)
    if len(names) == ONE_VENUE:
        return ARBITRAGE_ONE_VENUE_FORMAT.format(names=joined)
    return ARBITRAGE_VENUES_FORMAT.format(count=len(names), names=joined)


def ready_to_send_text(run: Any) -> str:
    """The Ready to Send zone's line for what the phase source reports.

    None says no phase source is wired, which no caller can confuse
    with a wired source whose bucket is empty.
    """
    if run is None:
        return READY_TO_SEND_UNWIRED_TEXT
    count = run.get(ATA_SPM_READY_KEY)
    if count is None:
        return READY_TO_SEND_NO_RUN_TEXT
    if int(count) == NO_POSTS:
        return READY_TO_SEND_NONE_TEXT
    return READY_TO_SEND_HOLDS_FORMAT.format(count=count)


def fleet_ids(bot_statuses: Any) -> list:
    """The ``BOT_ID_KEY`` each status in ``bot_statuses`` names, in fleet order."""
    return [
        str(one.get(BOT_ID_KEY))
        for one in bot_statuses or []
        if isinstance(one, dict) and one.get(BOT_ID_KEY)
    ]


def phantom_fleet(ids: Any, lookup: Any) -> Optional[list]:
    """The bot ``lookup`` answers for each of ``ids``, None while no ``lookup``
    is wired.

    An id ``lookup`` answers None for is left out.
    """
    if lookup is None:
        return None
    found = [lookup(bot_id) for bot_id in ids or []]
    return [bot for bot in found if bot is not None]


def phantom_timeframe(bot: Any) -> str:
    """The one phantom timeframe ``bot`` runs, or "" while its phantom bots are off.

    ``one_active_phantom_timeframe`` names it out of ``TIMEFRAMES_ATTRIBUTE``.
    """
    if not bool(getattr(bot, phantom_page.ENABLED_ATTRIBUTE, False)):
        return ""
    held = getattr(bot, phantom_page.TIMEFRAMES_ATTRIBUTE, None) or ()
    active, _set_aside = one_active_phantom_timeframe([str(one) for one in held])
    return active[0] if active else ""


def primary_timeframe(bot: Any) -> str:
    """The TA timeframe ``bot`` trades on, ``PARENT_TIMEFRAME_DEFAULT`` while it
    names none."""
    config = getattr(bot, phantom_page.CONFIG_ATTRIBUTE, None)
    named = getattr(config, phantom_page.TA_TIMEFRAME_ATTRIBUTE, "")
    return str(named or phantom_page.PARENT_TIMEFRAME_DEFAULT)


def running_phantom(bot: Any, timeframe: Any) -> Any:
    """The ``PhantomBot`` ``bot`` runs on ``timeframe``, or None while none is built."""
    manager = getattr(bot, phantom_page.PHANTOM_MANAGER_ATTRIBUTE, None)
    if manager is None:
        return None
    held = manager.get_phantoms(getattr(bot, phantom_page.BOT_ID_ATTRIBUTE, ""))
    return next((one for one in held or [] if one.timeframe == timeframe), None)


def timeframe_rows(reads: Any) -> dict:
    """Each ``(timeframe, summary)`` of ``reads`` as its ``summary_row``, under
    ``composite_rows``.

    A summary of None, or a timeframe already held, adds no row.
    """
    rows: dict = {}
    for timeframe, summary in reads:
        if summary is not None and timeframe not in rows:
            rows[timeframe] = summary_row(summary)
    return ata_gate_scan.composite_rows(rows)


def read_text(timeframe: Any, row: Any, rows: Any) -> str:
    """One timeframe's Comp and Conf in ``PHANTOM_READ_FORMAT``, each
    ``ABSENT_CELL_TEXT`` while ``row`` holds no reading; Comp reads over ``rows``."""
    confidence = ivp.as_finite_float((row or {}).get("confidence"))
    return PHANTOM_READ_FORMAT.format(
        timeframe=timeframe,
        comp=ivp.comp_cell(row or {}, rows)["text"],
        conf=(
            ivp.ABSENT_CELL_TEXT
            if confidence is None
            else PHANTOM_CONF_FORMAT.format(value=confidence)
        ),
    )


def unread_labels(scan: Any, side: Any) -> list:
    """The light label of each gate one ``GateScan`` side did not run, in chain
    order."""
    found: list = []
    for one in scan.side_readings(side):
        label = gate_for_blocker(one.name)
        if not one.ran and label and label not in found:
            found.append(label)
    return found


def light_cell(timeframe: Any, side: Any, light: Any) -> list:
    """One ``gate_light_row`` light as a ``panel_cell`` filled in its colour,
    its state on the tooltip."""
    state = LIGHT_STATE_JOIN.join(str(light["state"]).split(LIGHT_STATE_SPLIT))
    return panel_cell(
        LIGHT_CELL_WIDTH_PX,
        NO_TEXT_LINE,
        LIGHT_STYLE_FORMAT.format(color=light["color"]),
        LIGHT_TOOLTIP_FORMAT.format(
            timeframe=timeframe, side=side, label=light["label"], state=state
        ),
    )


def lights_panel(symbol: Any, reads: Any, lines: Any) -> Optional[dict]:
    """Each ``(timeframe, LightReading)`` of ``reads`` as one row of lights,
    the scrum bank's rows above the fold bank's, each bank under its labels.

    ``lines`` are drawn under the grid, and no ``reads`` answers None.
    """
    held = list(reads or [])
    if not held:
        return None
    plain = PANEL_HEADER_STYLE_FORMAT.format(color=PANEL_PLAIN_COLOR)
    labelled = PANEL_HEADER_STYLE_FORMAT.format(color=LIGHT_LABEL_COLOR)
    built: list = []
    widest = 0
    for bank, side in (
        (SCRUM_BANK, ata_gate_scan.SIDE_SCRUM),
        (FOLD_BANK, ata_gate_scan.SIDE_FOLD),
    ):
        labels = [one["label"] for one in held[0][1].lights if one["bank"] == bank]
        widest = max(widest, len(labels))
        built.append(
            panel_row(
                [panel_cell(PANEL_TF_WIDTH_PX, side.capitalize(), plain)]
                + [panel_cell(LIGHT_CELL_WIDTH_PX, one, labelled) for one in labels]
            )
        )
        built.extend(
            panel_row(
                [panel_cell(PANEL_TF_WIDTH_PX, timeframe, plain)]
                + [
                    light_cell(timeframe, side, one)
                    for one in reading.lights
                    if one["bank"] == bank
                ]
            )
            for timeframe, reading in held
        )
    width = PANEL_TF_WIDTH_PX + LIGHT_CELL_WIDTH_PX * widest
    title = panel_row(
        [panel_cell(width, LIGHTS_TITLE_FORMAT.format(symbol=symbol), plain)]
    )
    return panel_frame(
        LIGHTS_PART, width, [title] + built, lines, symbol, LIGHTS_TOOLTIP
    )


def phantom_entry(bot: Any) -> dict:
    """One bot as the Phantom Bot HTF Signals zone steps through it.

    ``state_reading`` reads the bot's last tick and ``ata_gate_scan.scan_reading``
    its ``PhantomBot.last_gates``, both off the chains ``gate_chain`` builds.
    """
    symbol = str(getattr(bot.config, "symbol", NO_SYMBOL) or NO_SYMBOL)
    primary = primary_timeframe(bot)
    phantom = phantom_timeframe(bot)
    reader = running_phantom(bot, phantom)
    rows = timeframe_rows(
        (
            (primary, getattr(bot, SUMMARY_ATTRIBUTE, None)),
            (phantom, getattr(reader, "last_summary", None)),
        )
    )
    reads = [(primary, state_reading(getattr(bot, GATE_STATE_ATTRIBUTE, None)))]
    gates = getattr(reader, "last_gates", None)
    if gates is not None and gates.readings:
        reads.append((phantom, ata_gate_scan.scan_reading(gates)))
    said = [
        detail_row(
            PHANTOM_GATES_NAME_FORMAT.format(timeframe=timeframe),
            bank_text(reading.lights, reading.armed, reading.unmapped),
        )
        for timeframe, reading in reads
    ]
    if len(reads) == 1:
        said.append(
            detail_row(
                PHANTOM_GATES_NAME_FORMAT.format(timeframe=phantom),
                PHANTOM_NOT_READ_TEXT,
            )
        )
        unread: list = []
    else:
        unread = [
            detail_row(
                PHANTOM_POSITION_NAME_FORMAT.format(timeframe=phantom),
                PHANTOM_NOT_RUN_FORMAT.format(
                    scrum=PHANTOM_LABEL_JOIN.join(
                        unread_labels(gates, ata_gate_scan.SIDE_SCRUM)
                    ),
                    fold=PHANTOM_LABEL_JOIN.join(
                        unread_labels(gates, ata_gate_scan.SIDE_FOLD)
                    ),
                    primary=primary,
                ),
            )
        ]
    return zone_entry(
        PHANTOM_HEADLINE_FORMAT.format(symbol=symbol, primary=primary, phantom=phantom),
        PHANTOM_PART_JOIN.join(
            read_text(one, rows.get(one), rows) for one in (primary, phantom)
        ),
        detail=[
            detail_row(
                DETAIL_TEST_NAME,
                PHANTOM_TEST_FORMAT.format(primary=primary, phantom=phantom),
            ),
            detail_row(
                DETAIL_WINDOW_NAME,
                PHANTOM_WINDOW_FORMAT.format(primary=primary, phantom=phantom),
            ),
            detail_row(DETAIL_REASON_NAME, PHANTOM_WHY_FORMAT.format(phantom=phantom)),
        ],
        method_text=PHANTOM_PART_JOIN.join(line for _name, line in said),
        panels=[
            drawn
            for drawn in (
                panel_grid(
                    symbol,
                    PHANTOM_PANEL_LABEL_FORMAT.format(primary=primary, phantom=phantom),
                    rows,
                    tooltip=PHANTOM_PANEL_TOOLTIP_FORMAT.format(symbol=symbol),
                ),
                lights_panel(symbol, reads, said + unread),
            )
            if drawn is not None
        ],
    )


def phantom_entries(bots: Any) -> list:
    """One ``phantom_entry`` per bot of ``bots`` that runs a ``phantom_timeframe``,
    in fleet order."""
    return [phantom_entry(one) for one in bots or [] if phantom_timeframe(one)]


def phantom_zone_text(bots: Any) -> str:
    """The Phantom Bot HTF Signals line while the zone shows no entry.

    None says no bot source is wired, which no caller can confuse with a wired
    fleet in which no bot runs a phantom timeframe.
    """
    if bots is None:
        return PHANTOM_HTF_UNWIRED_TEXT
    return PHANTOM_HTF_NONE_FORMAT.format(count=len(list(bots)))


def right_zone_rows(run: Any, bucket: Any = None, phantoms: Any = None) -> list:
    """The three right-side zones as key, title and status, in screen order.

    ``phantoms`` is the fleet ``phantom_fleet`` answers, None while unwired.
    """
    return [
        [
            READY_TO_SEND_ZONE,
            READY_TO_SEND_GROUP_TITLE,
            bucket_zone_text(bucket, run),
        ],
        [TOPOLOGIES_ZONE, TOPOLOGIES_GROUP_TITLE, NO_TEXT_LINE],
        [PHANTOM_HTF_ZONE, PHANTOM_HTF_GROUP_TITLE, phantom_zone_text(phantoms)],
    ]


def left_module_rows(
    run: Any,
    scan_state: Any,
    pair_count: Any,
    connectors: Any,
    sector_count: Any = 0,
    ata_note: Any = "",
    counts: Any = None,
) -> list:
    """The three left-side regions as key, title and status, in screen order."""
    return [
        [
            ATA_SPM_MODULE,
            ATA_SPM_GROUP_TITLE,
            ata_spm_zone_text(run, sector_count, ata_note),
        ],
        [
            OPPOSING_TRADES_MODULE,
            OPPOSING_TRADES_GROUP_TITLE,
            opposing_trades_text(scan_state, pair_count, counts),
        ],
        [ARBITRAGE_MODULE, ARBITRAGE_GROUP_TITLE, arbitrage_text(connectors)],
    ]


def step_to(at: Any, total: Any, by: Any) -> int:
    """The entry index one arrow press moves to, wrapping at both ends."""
    count = int(total)
    if count <= 0:
        return 0
    return (int(at) + int(by)) % count


def position_text(at: Any, total: Any) -> str:
    """Which entry is on screen, out of how many the zone holds."""
    count = int(total)
    if count <= 0:
        return POSITION_EMPTY_TEXT
    return POSITION_FORMAT.format(at=int(at) + 1, total=count)


def method_line(method: Any) -> str:
    """One test as a single line: its name, its window and its statistic."""
    if not isinstance(method, dict) or not method.get("label"):
        return METHOD_LINE_NONE_TEXT
    return METHOD_LINE_FORMAT.format(
        label=method.get("label", ""),
        window=method.get("window", ""),
        statistic=method.get("statistic_text", ""),
    )


def detail_row(name: Any, value: Any) -> list:
    """One expanded line as its name and the text beside it."""
    return [name, DETAIL_FORMAT.format(name=name, value=value)]


def method_window_text(method: Any) -> str:
    """The window one test ran on, said in full rather than in bars."""
    window = str(method.get("window", ""))
    if window == LIVE_WINDOW_KEY:
        return DETAIL_WINDOW_LIVE_TEXT
    return DETAIL_WINDOW_BARS_FORMAT.format(observations=method.get("observations", 0))


def method_detail_rows(method: Any) -> list:
    """The expanded entry's lines: the test, the window, the result and why.

    Reads the verdict ``MethodResult.as_dict`` publishes, so the gate
    sentence is the one ``pair_selection`` writes rather than a second
    copy of the threshold.
    """
    if not isinstance(method, dict) or not method.get("label"):
        return [detail_row(DETAIL_REASON_NAME, NO_DETAIL_TEXT)]
    return [
        detail_row(
            DETAIL_TEST_NAME,
            DETAIL_TEST_FORMAT.format(
                label=method.get("label", ""), test=method.get("test", "")
            ),
        ),
        detail_row(DETAIL_WINDOW_NAME, method_window_text(method)),
        detail_row(DETAIL_RESULT_NAME, method.get("statistic_text", "")),
        detail_row(DETAIL_REASON_NAME, method.get("gate", NO_DETAIL_TEXT)),
    ]


def zone_entry(
    headline: Any,
    meta: Any = "",
    method: Any = None,
    detail: Any = None,
    method_text: Any = None,
    thumbnail: Any = None,
    preview: Any = None,
    actions: Any = None,
    vote: Any = None,
    headline_width_px: Any = None,
    panels: Any = None,
    badge: Any = "",
    badge_style: Any = "",
) -> dict:
    """One entry a zone steps through: its headline, its counts and its test.

    ``detail`` and ``method_text`` name the expanded lines and the method
    line outright, ``thumbnail``, ``preview``, ``actions`` and ``vote``
    are what a Ready to Send post carries, ``badge`` is the head-row text
    after the vote, and ``panels`` are the ``voting_panel`` grids an open
    ATA-SMP entry draws.
    """
    return {
        "headline": headline,
        "meta": meta,
        "method": method,
        "detail": detail,
        "method_text": method_text,
        "thumbnail": thumbnail,
        "preview": preview,
        "actions": actions,
        "vote": vote,
        "headline_width_px": headline_width_px,
        "panels": panels,
        "badge": badge,
        "badge_style": badge_style,
    }


def zone_view(
    key: Any,
    title: Any,
    entries: Any,
    at: Any,
    expanded: Any,
    empty_text: Any,
    running: Any = "",
    running_panel: Any = None,
) -> dict:
    """One zone as all three hosts draw it.

    A zone with no entries keeps its waiting sentence as the headline and
    still reports a position, so an empty zone reads as a state rather
    than as nothing drawn. An open entry drops the method line and the
    hint, which the four expanded lines already say, so every zone's open
    entry takes the same height whatever buttons it carries. A ``running``
    line is the ``counter`` drawn just above the entry at its right corner
    while a scan runs, and ``running_panel`` is then the entry's only
    content: ``scan_panel`` over the market under read, and no text line.
    A walk that has read no market yet keeps ``empty_text`` as the
    headline, so the entry names its state rather than drawing nothing.
    """
    held = list(entries or [])
    total = len(held)
    shown = 0 if total == 0 else max(0, min(int(at), total - 1))
    entry = held[shown] if total else {}
    method = entry.get("method")
    own_detail = entry.get("detail")
    own_method_text = entry.get("method_text")
    busy = bool(running)
    open_now = bool(expanded) and total > 0 and not busy
    lines = own_detail if own_detail is not None else method_detail_rows(method)
    written = own_method_text if own_method_text is not None else method_line(method)
    reading = scan_panel(running_panel) if busy else None
    return {
        "key": key,
        "title": title,
        "total": total,
        "at": shown,
        "position": position_text(shown, total),
        "counter": str(running) if busy else "",
        "headline": (
            ""
            if reading is not None
            else (entry.get("headline", "") if total and not busy else empty_text)
        ),
        "meta": entry.get("meta", "") if total and not busy else "",
        "method": "" if open_now or busy else (written if total else ""),
        "hint": total > 0 and not open_now and not busy,
        "expanded": open_now or busy,
        "detail": [] if busy else (lines if open_now else []),
        "thumbnail": entry.get("thumbnail") if total else None,
        "preview": entry.get("preview") if open_now else None,
        "actions": (entry.get("actions") or []) if open_now else [],
        "vote": entry.get("vote") if total else None,
        "headline_width_px": entry.get("headline_width_px") if total else None,
        "panels": (
            [reading]
            if reading is not None
            else ((entry.get("panels") or []) if open_now else [])
        ),
        "badge": str(entry.get("badge") or "") if total and not busy else "",
        "badge_style": str(entry.get("badge_style") or "") if total else "",
    }


def stepper_skin() -> dict:
    """Every value the arrows, the position line and the entry are drawn from."""
    return {
        "back_text": STEP_BACK_TEXT,
        "next_text": STEP_NEXT_TEXT,
        "back_tooltip": STEP_BACK_TOOLTIP,
        "next_tooltip": STEP_NEXT_TOOLTIP,
        "button_width_px": STEP_BUTTON_WIDTH_PX,
        "position_width_px": POSITION_WIDTH_PX,
        "step_row_spacing_px": STEP_ROW_SPACING_PX,
        "step_group_width_px": STEP_GROUP_WIDTH_PX,
        "spare_width_weight": SPARE_WIDTH_WEIGHT,
        "step_leads": {key: step_row_lead(key) for key in STEP_ROW_LEADS},
        "step_group_grows": {
            key: step_group_grows(step_row_lead(key)) for key in STEP_ROW_LEADS
        },
        "button_style": STEP_BUTTON_STYLE,
        "push_padding_px": list(BUTTON_PADDING_PX),
        "push_font_weight": BUTTON_FONT_WEIGHT,
        "push_button_height_px": PUSH_BUTTON_HEIGHT_PX,
        "position_format": POSITION_FORMAT,
        "position_empty_text": POSITION_EMPTY_TEXT,
        "position_style": POSITION_STYLE,
        "entry_class": ENTRY_CLASS,
        "entry_accessible_name": ENTRY_ACCESSIBLE_NAME,
        "stepper_accessible_name": STEPPER_ACCESSIBLE_NAME,
        "entry_style": ENTRY_STYLE,
        "entry_margins_px": list(ENTRY_MARGINS_PX),
        "entry_spacing_px": ENTRY_SPACING_PX,
        "headline_style": ENTRY_HEADLINE_STYLE,
        "meta_style": ENTRY_META_STYLE,
        "method_style": ENTRY_METHOD_STYLE,
        "hint_text": ENTRY_HINT_TEXT,
        "hint_style": ENTRY_HINT_STYLE,
        "detail_style": DETAIL_STYLE,
        "detail_format": DETAIL_FORMAT,
        "method_line_format": METHOD_LINE_FORMAT,
        "method_line_none_text": METHOD_LINE_NONE_TEXT,
    }


def sector_assets(sector: Any, asset_class: Any) -> list:
    """The ``ata_asset_maps.AssetListing`` rows one named sector holds.

    ``ata_spm.CLASS_CRYPTO`` reads the shipped sector map and charts off the
    Market Inspector universe scan; every other class reads ``MAPS``.
    """
    if str(asset_class) != ata_spm.CLASS_CRYPTO:
        return list(ata_asset_maps.listings_for(sector, asset_class))
    from ...trading.topology_proposals import load_sector_map

    tag = str(sector).strip().lower()
    try:
        held = load_sector_map()
    except Exception as exc:  # noqa: BLE001 - the map is operator-editable
        logger.debug(SECTOR_MAP_FAILED_LOG, exc)
        return []
    return [
        ata_asset_maps.exchange_listing(one)
        for one in sorted(
            name for name, tag_of in held.items() if str(tag_of).lower() == tag
        )
    ]


def mapped_tickers(asset_class: Any) -> list:
    """Every ticker one class's own map names, with no futures product.

    ``ata_spm.CLASS_CRYPTO`` reads the shipped sector map and every other class
    reads ``ata_asset_maps.MAPS``.
    """
    if str(asset_class) == ata_spm.CLASS_CRYPTO:
        from ...trading.topology_proposals import load_sector_map

        try:
            held = load_sector_map()
        except Exception as exc:  # noqa: BLE001 - the map is operator-editable
            logger.debug(SECTOR_MAP_FAILED_LOG, exc)
            return []
        return sorted(str(one) for one in held)
    return sorted(
        {
            str(one.symbol)
            for sector in ata_asset_maps.sectors_for(asset_class)
            for one in ata_asset_maps.listings_for(sector, asset_class)
        }
    )


def class_tickers(asset_class: Any) -> list:
    """Every ticker one sector names, read from the lists already in this process.

    ``mapped_tickers`` answers the class's own map and the class also takes the
    futures products the last ``futures_tickers`` press placed under it.
    """
    name = ata_spm.asset_class_named(asset_class)
    futures = ata_asset_maps.futures_tickers(name) if name else []
    return sorted(set(mapped_tickers(asset_class)) | set(futures))


def class_volumes(asset_class: Any, reads: Any) -> dict:
    """The largest 24 h quote volume per crypto symbol any venue in ``reads`` answers.

    ``fetch_quote_volumes`` serves the figures its Refresh press read inside
    its cache window; every other class, and no venue, answer none.
    """
    if str(asset_class) != ata_spm.CLASS_CRYPTO or not reads:
        return {}
    import asyncio

    from ...exchange.market_inspector_fetcher import fetch_quote_volumes

    try:
        return dict(asyncio.run(fetch_quote_volumes(reads)) or {})
    except Exception as exc:  # noqa: BLE001 - the source is off-process
        logger.debug(VOLUME_READ_FAILED_LOG, asset_class, exc)
        return {}


def listing_volumes(rows: Any, pace: Any = None) -> dict:
    """Each listed and ``volumed`` row's ``venue_quote_volume`` figure by symbol.

    A row the venue refused, and one whose figure is ``NO_VOLUME_FIGURE``,
    leave the dict, so the caller counts them as unfigured. Each read goes
    through ``pace`` when a Scan All walk hands one.
    """
    found: dict = {}
    for one in rows:
        if not (one.listed and one.volumed):
            continue
        _venue, figure, refusal = ata_spm.paced_read(
            pace,
            one.venue,
            lambda row=one: (row.venue,)
            + tuple(ata_asset_maps.venue_quote_volume(row.symbol)),
        )
        if refusal:
            logger.debug(VOLUME_FIGURE_REFUSED_LOG, one.symbol, refusal)
            continue
        if figure > ata_asset_maps.NO_VOLUME_FIGURE:
            found[str(one.symbol)] = float(figure)
    return found


def ranked_order(
    rows: Any,
    figures: dict,
    source: Any,
    bare_source: Any = ata_spm.MAP_ORDER_SOURCE_TEXT,
) -> Any:
    """The ``ata_spm.MarketOrder`` of ``rows`` by ``figures``, largest first.

    A row with no figure keeps its place after every figured row, in the
    order ``rows`` came; no figure at all keeps ``rows`` whole under
    ``bare_source``.
    """
    held = list(rows)
    if not figures:
        return ata_spm.MarketOrder(
            listings=held, source=str(bare_source), unfigured=len(held)
        )
    figured = [one for one in held if str(one.symbol) in figures]
    figured.sort(key=lambda one: (-figures[str(one.symbol)], str(one.symbol)))
    unfigured = [one for one in held if str(one.symbol) not in figures]
    return ata_spm.MarketOrder(
        listings=figured + unfigured,
        source=str(source),
        figures=dict(figures),
        unfigured=len(unfigured),
    )


def list_sources(found: Any) -> str:
    """The order line's words for one ``ata_asset_maps.ClassList``: each source's row count, then each refusal."""
    counts = LIST_PART_JOIN.join(
        LIST_SOURCE_COUNT_FORMAT.format(source=source, count=count)
        for source, count in found.counts.items()
    )
    parts = [
        LIST_SOURCES_FORMAT.format(
            total=len(found.rows), counts=counts or LIST_NO_SOURCE_TEXT
        )
    ]
    parts.extend(
        LIST_REFUSED_FORMAT.format(source=source, refusal=refusal)
        for source, refusal in found.refusals.items()
    )
    if found.unscanned:
        kinds = LIST_PART_JOIN.join(
            LIST_SOURCE_COUNT_FORMAT.format(source=kind, count=count)
            for kind, count in found.unscanned.items()
        )
        parts.append(
            LIST_UNSCANNED_FORMAT.format(
                total=sum(found.unscanned.values()), counts=kinds
            )
        )
    return LIST_TAIL_JOIN.join(parts)


def listed_order(found: Any, figures: dict, order_source: str) -> Any:
    """``found``'s rows as a ``ranked_order`` by ``figures``, its source naming ``order_source`` and ``list_sources``."""
    listed = list_sources(found)
    return ranked_order(
        found.rows,
        figures,
        LIST_ORDER_FORMAT.format(order=order_source, listed=listed),
        LIST_ORDER_FORMAT.format(order=ata_spm.MAP_ORDER_SOURCE_TEXT, listed=listed),
    )


def order_sources(order: Any) -> dict:
    """Each row's ``source`` in ``order`` by symbol, for the rows naming one."""
    return {
        ata_spm.symbol_of(one): str(one.source)
        for one in order.listings
        if getattr(one, "source", "")
    }


def sourced_line(line: Any, source: Any) -> str:
    """One walked market's ``line`` with ``MARKET_SOURCE_FORMAT`` naming its row's ``source``, unchanged for none."""
    held = str(source or "")
    return MARKET_SOURCE_FORMAT.format(line=line, source=held) if held else str(line)


def stock_reads(reads: Any) -> dict:
    """The venues of ``reads`` that ``asset_class_surface.serves`` for stocks, with their reads."""
    from .asset_class_surface import serves

    return {
        venue: source
        for venue, source in dict(reads or {}).items()
        if serves(venue, ata_spm.CLASS_STOCKS)
    }


def stocks_markets(reads: Any = None) -> Any:
    """The stocks ``ata_spm.MarketOrder``: every row ``ata_asset_maps.stock_list`` reads, by the screener's volume figures."""
    found = ata_asset_maps.stock_list(stock_reads(reads))
    sectors = {one.sector for one in found.rows if one.sector}
    return listed_order(
        found,
        found.figures,
        STOCKS_SCREENER_SOURCE_FORMAT.format(
            source=ata_asset_maps.SCREENER_SOURCE_TEXT, sectors=len(sectors)
        ),
    )


def forex_markets() -> Any:
    """The forex ``ata_spm.MarketOrder``: the pairs ``ata_asset_maps.forex_list`` builds, in their order."""
    found = ata_asset_maps.forex_list()
    return listed_order(found, {}, ata_spm.MAP_ORDER_SOURCE_TEXT)


def commodity_markets(pace: Any = None) -> Any:
    """The commodities ``ata_spm.MarketOrder``: ``ata_asset_maps.commodity_list`` ranked by dollar volume."""
    found = ata_asset_maps.commodity_list()
    fixed = [
        one for one in found.rows if one.source == ata_asset_maps.FIXED_ROWS_SOURCE
    ]
    figures = dict(found.figures)
    figures.update(listing_volumes(fixed, pace))
    venues = sorted({one.venue for one in found.rows if one.venue})
    bars = VENUE_ORDER_SOURCE_FORMAT.format(venue=ORDER_VENUE_JOIN.join(venues))
    return listed_order(found, figures, COMMODITY_ORDER_SOURCE_FORMAT.format(bars=bars))


def index_markets(pace: Any = None) -> Any:
    """The indices ``ata_spm.MarketOrder``: the rows ``ata_asset_maps.index_list`` reads, in list order."""
    found = ata_asset_maps.index_list(pace)
    return listed_order(found, {}, ata_spm.MAP_ORDER_SOURCE_TEXT)


def markets_in_group(order: Any, asset_class: Any, groups: Any) -> Any:
    """``order`` kept to the listings ``in_groups`` holds for ``groups`` of ``asset_class``, unchanged for none."""
    from dataclasses import replace

    from .class_filter_surface import in_groups

    picked = tuple(str(one) for one in groups or ())
    if not picked:
        return order
    kept_symbol = in_groups(asset_class, picked)
    kept = [one for one in order.listings if kept_symbol(ata_spm.symbol_of(one))]
    held = {ata_spm.symbol_of(one) for one in kept}
    named = GROUP_NAME_JOIN.join(one or ata_spm.UNFILED_GROUP_TEXT for one in picked)
    return replace(
        order,
        listings=kept,
        figures={name: value for name, value in order.figures.items() if name in held},
        unfigured=sum(1 for name in held if name not in order.figures),
        source=GROUP_SOURCE_FORMAT.format(source=order.source, group=named),
    )


def futures_markets(asset_class: Any, reads: Any = None) -> Any:
    """The futures ``ata_spm.MarketOrder`` for one class: the rows
    ``futures_listings`` reads off the venue in ``reads`` and places under it,
    ranked by that venue's figures.

    The source names the venue and how many contracts expire or are
    perpetual, or why it lists none, and ``unplaced`` every contract placed in
    no class.
    """
    rows, figures, refusal = ata_asset_maps.futures_listings(reads)
    unplaced = ata_asset_maps.futures_unplaced()
    key = ata_spm.asset_class_named(asset_class)
    mine = [one for one in rows if one.asset_class == key]
    if not mine:
        why = refusal or FUTURES_NONE_IN_CLASS_FORMAT.format(
            venue=ORDER_VENUE_JOIN.join(reads or {}), asset_class=key
        )
        return ata_spm.MarketOrder(
            source=FUTURES_REFUSED_SOURCE_FORMAT.format(refusal=why),
            unplaced=unplaced,
        )
    venues = ORDER_VENUE_JOIN.join(dict.fromkeys(one.venue for one in mine))
    order = ranked_order(
        mine,
        {one.symbol: figures[one.symbol] for one in mine if one.symbol in figures},
        FUTURES_ORDER_SOURCE_FORMAT.format(
            source=ata_asset_maps.FUTURES_SOURCE_FORMAT.format(venue=venues),
            expiring=sum(1 for one in mine if one.form == ata_asset_maps.FORM_FUTURE),
            perpetual=sum(
                1 for one in mine if one.form == ata_asset_maps.FORM_PERPETUAL
            ),
        ),
        FUTURES_UNFIGURED_SOURCE_FORMAT.format(venue=venues),
    )
    order.unplaced = unplaced
    return order


def merge_orders(base: Any, joined: Any, asset_class: Any) -> Any:
    """``base`` with ``joined``'s rows and figures folded in, largest first.

    ``ranked_order`` reranks both lists, the source carries ``joined``'s source,
    and the class's ``deployability_line`` ends the line; an empty indices
    ``base`` keeps its own source, which names each list source and refusal.
    """
    rows = list(base.listings) + list(joined.listings)
    figures = dict(base.figures)
    figures.update(joined.figures)
    listed = ata_spm.asset_class_named(asset_class) == ata_spm.CLASS_INDICES
    if not base.listings and not listed:
        source = joined.source
    elif joined.listings:
        source = FUTURES_JOINED_SOURCE_FORMAT.format(
            source=base.source, count=len(joined.listings), joined=joined.source
        )
    else:
        source = FUTURES_UNJOINED_SOURCE_FORMAT.format(
            source=base.source, joined=joined.source
        )
    order = ranked_order(rows, figures, source, source)
    order.dead = list(base.dead) + list(joined.dead)
    order.unplaced = list(base.unplaced) + list(joined.unplaced)
    order.deploy = ata_asset_maps.deployability_line(asset_class)
    return order


def crypto_markets(reads: Any) -> Any:
    """The crypto ``ata_spm.MarketOrder``: each base the first venue in ``reads`` trades, less stablecoins and stocks, by volume."""
    from ...exchange.market_inspector_fetcher import (
        NO_VENUE_TEXT,
        STABLECOIN_DENYLIST,
        exchange_timeframes,
        market_table,
        trading_products,
        venue_refusal,
    )
    from ...trading.topology_proposals import load_sector_map

    if not reads:
        return ata_spm.MarketOrder(
            source=CRYPTO_REFUSED_SOURCE_FORMAT.format(refusal=NO_VENUE_TEXT)
        )
    tags = load_sector_map()
    placed: dict = {}
    known: set = set()
    refusals: list = []
    for venue, source in dict(reads).items():
        one_read = {venue: source}
        try:
            trading = trading_products(one_read)
        except Exception as exc:
            refusals.append(venue_refusal(str(venue), exc))
            continue
        if not trading:
            refusals.append(
                CRYPTO_NO_MARKET_FORMAT.format(
                    venue=venue, quotes=ORDER_VENUE_JOIN.join(DEFAULT_QUOTES)
                )
            )
            continue
        served = exchange_timeframes(one_read)
        stocks = ata_asset_maps.class_bases(
            market_table(source), venue, ata_spm.CLASS_STOCKS
        )
        products = ata_asset_maps.VENUE_PRODUCTS_FORMAT.format(venue=venue)
        for base, trades in trading.items():
            if base in STABLECOIN_DENYLIST | stocks:
                continue
            known.add(base)
            if trades and base not in placed:
                placed[base] = (venue, served, products)
    if not known:
        return ata_spm.MarketOrder(
            source=CRYPTO_REFUSED_SOURCE_FORMAT.format(
                refusal=LIST_TAIL_JOIN.join(refusals)
            )
        )
    rows = [
        ata_asset_maps.exchange_listing(
            base, venue, served, tags.get(base, ""), source=products
        )
        for base, (venue, served, products) in sorted(placed.items())
    ]
    volumes = class_volumes(ata_spm.CLASS_CRYPTO, reads)
    figures = {
        str(one.symbol): float(volumes[str(one.symbol).upper()])
        for one in rows
        if float(volumes.get(str(one.symbol).upper(), 0.0)) > 0.0
    }
    held = CRYPTO_LIST_FORMAT.format(
        markets=len(rows), sectors=len({one.sector for one in rows if one.sector})
    )
    if refusals:
        held = LIST_TAIL_JOIN.join([held, *refusals])
    venues = ORDER_VENUE_JOIN.join(dict.fromkeys(one.venue for one in rows))
    order = ranked_order(
        rows,
        figures,
        CRYPTO_ORDER_SOURCE_FORMAT.format(venue=venues, listed=held),
        CRYPTO_NO_FIGURE_SOURCE_FORMAT.format(venue=venues, listed=held),
    )
    order.dead = sorted(known - set(placed))
    return order


def class_markets(asset_class: Any, reads: Any = None, pace: Any = None) -> Any:
    """Every market one class holds as an ``ata_spm.MarketOrder``, largest first.

    Each class reads its own sources over every venue in ``reads``, and a
    ``FUTURES_CLASSES`` class adds their contracts through ``merge_orders``.
    """
    if str(asset_class) == ata_spm.CLASS_CRYPTO:
        base = crypto_markets(reads)
    elif str(asset_class) == ata_spm.CLASS_STOCKS:
        base = stocks_markets(reads)
    elif ata_spm.asset_class_named(asset_class) == ata_spm.CLASS_FOREX:
        base = forex_markets()
    elif ata_spm.asset_class_named(asset_class) == ata_spm.CLASS_COMMODITIES:
        base = commodity_markets(pace)
    elif ata_spm.asset_class_named(asset_class) == ata_spm.CLASS_INDICES:
        base = index_markets(pace)
    else:
        rows = [
            one
            for sector in ata_asset_maps.sectors_for(asset_class)
            for one in ata_asset_maps.listings_for(sector, asset_class)
        ]
        venues = sorted({one.venue for one in rows if one.venue})
        base = ranked_order(
            rows,
            listing_volumes(rows, pace),
            VENUE_ORDER_SOURCE_FORMAT.format(venue=ORDER_VENUE_JOIN.join(venues)),
        )
    if ata_spm.asset_class_named(asset_class) not in FUTURES_CLASSES:
        base.deploy = ata_asset_maps.deployability_line(asset_class)
        return base
    return merge_orders(base, futures_markets(asset_class, reads), asset_class)


def fold_ticker(typed: Any) -> str:
    """``typed`` as the maps spell a name: upper case, outer spaces stripped,
    and each of ``TICKER_SEPARATORS`` read as ``TICKER_JOIN``."""
    asked = str(typed or "").strip().upper()
    for one in TICKER_SEPARATORS:
        asked = asked.replace(one, TICKER_JOIN)
    return asked


def pair_base(folded: Any) -> str:
    """The base of a pair whose quote is one of ``DEFAULT_QUOTES``, else empty.

    ``BTC/USD`` and ``BTCUSD`` both answer ``BTC``; a quote outside
    ``DEFAULT_QUOTES`` answers nothing.
    """
    asked = str(folded or "")
    if TICKER_JOIN in asked:
        base, _, quote = asked.partition(TICKER_JOIN)
        return base if quote in DEFAULT_QUOTES and base else ""
    for quote in DEFAULT_QUOTES:
        if asked.endswith(quote) and len(asked) > len(quote):
            return asked[: -len(quote)]
    return ""


def venue_tickers(reads: Any = None) -> list:
    """The crypto bases the last ticker read of the venue in ``reads`` listed,
    through ``cached_quote_volumes``, which asks no venue."""
    from ...exchange.market_inspector_fetcher import cached_quote_volumes

    found: set = set()
    for venue in reads or {}:
        found.update(cached_quote_volumes(venue))
    return sorted(found)


def class_names(asset_class: Any, reads: Any = None) -> list:
    """Every name one class recognises: ``class_tickers`` plus, for crypto,
    ``venue_tickers``."""
    held = set(class_tickers(asset_class))
    if str(asset_class) == ata_spm.CLASS_CRYPTO:
        held.update(str(one) for one in venue_tickers(reads))
    return sorted(held)


def scan_venues(asset_class: Any) -> list:
    """The sorted venues that serve ``asset_class``: ``venues_for_class``, plus ``crypto_venues`` for crypto and ``FUTURES_CLASSES``."""
    from .asset_class_surface import crypto_venues, venues_for_class

    key = ata_spm.asset_class_named(asset_class)
    held = {str(one) for one in venues_for_class(key)}
    if key == ata_spm.CLASS_CRYPTO or key in FUTURES_CLASSES:
        held |= {str(one) for one in crypto_venues()}
    return sorted(held)


def sector_reads(asset_class: Any, connectors: Any = None) -> dict:
    """The ``venue_reader`` of each connected venue ``scan_venues`` offers, else ``PUBLIC_EXCHANGE``'s where offered."""
    from ...exchange.public_market import PUBLIC_EXCHANGE, venue_reader

    held = dict(connectors or {})
    offered = scan_venues(asset_class)
    named = [one for one in offered if one in held]
    if not named and PUBLIC_EXCHANGE in offered:
        named = [PUBLIC_EXCHANGE]
    return {one: venue_reader(one, held) for one in named}


def scan_reads(connectors: Any = None) -> dict:
    """Every class's ``sector_reads`` in one dict, for a walk's pace and its press lines."""
    found: dict = {}
    for one in ata_spm.ASSET_CLASSES:
        found.update(sector_reads(one, connectors))
    return found


def ticker_reads(connectors: Any = None) -> dict:
    """The crypto and Futures / Perps ``sector_reads``, which the ticker field's names and contracts come from."""
    return {
        **sector_reads(ata_spm.CLASS_CRYPTO, connectors),
        **sector_reads(ata_spm.CLASS_FUTURES_PERPS, connectors),
    }


def symbol_reads(symbol: Any, connectors: Any = None) -> dict:
    """The reads one scanned symbol's candles come through: a contract's own venue, else the crypto venues."""
    listing = ata_asset_maps.listing_of(symbol)
    if listing is None or listing.form not in ata_asset_maps.CONTRACT_FORMS:
        return sector_reads(ata_spm.CLASS_CRYPTO, connectors)
    reads = sector_reads(listing.asset_class, connectors)
    own = {name: one for name, one in reads.items() if name == listing.venue}
    return own or reads


def sector_toggle_label(text: Any) -> str:
    """``text`` broken at its middle space with ``TOGGLE_LABEL_BREAK`` when longer than ``TOGGLE_LABEL_CHARS``."""
    held = str(text or "")
    spaces = [at for at, one in enumerate(held) if one == " "]
    if len(held) <= TOGGLE_LABEL_CHARS or not spaces:
        return held
    middle = min(spaces, key=lambda at: abs(len(held) - 2 * at))
    return held[:middle] + TOGGLE_LABEL_BREAK + held[middle + 1 :]


def sector_toggles(board: Any) -> dict:
    """The Sector toggle row's cells: the six Sectors, or one Sector's Sub-sector page and its arrow pair."""
    from .asset_class_surface import (
        LAYER_PAGE_GROUPS,
        arrow_cell,
        class_groups,
        display_name,
        layer_page_at,
    )

    layer = str(board.layer or "")
    if not layer:
        cells = [
            {
                "part": SECTOR_TOGGLE_PART,
                "value": one,
                "text": sector_toggle_label(display_name(one)),
                "lit": one in board.selected,
                "tooltip": SECTOR_TOGGLE_TOOLTIP.format(name=display_name(one)),
            }
            for one in ata_spm.ASSET_CLASSES
        ]
        return {"layer": "", "cells": cells}
    page = layer_page_at(layer, board.layer_page)
    first = page * LAYER_PAGE_GROUPS
    lit = set(board.groups_of(layer))
    cells = [
        {
            "part": SUB_SECTOR_TOGGLE_PART,
            "value": one,
            "text": sector_toggle_label(one),
            "lit": one in lit,
            "tooltip": SUB_SECTOR_TOGGLE_TOOLTIP.format(
                group=one, name=display_name(layer)
            ),
        }
        for one in class_groups(layer)[first : first + LAYER_PAGE_GROUPS]
    ]
    arrows = arrow_cell(layer, None, page)
    cells.append(
        {
            "part": TOGGLE_ARROW_PART,
            "arrows": [
                {
                    "role": one["role"],
                    "text": one["text"],
                    "tooltip": one["tooltip"],
                    "enabled": bool(one["enabled"]),
                    "page": int(one["page"]),
                    "style_sheet": one["style_sheet"],
                    "colour": arrow_colour(one["role"], bool(one["enabled"])),
                }
                for one in arrows["arrows"]
            ],
            "arrow_width_px": int(arrows["arrow_width_px"]),
        }
    )
    return {"layer": layer, "cells": cells}


def arrow_colour(role: Any, enabled: bool) -> str:
    """The colour ``arrow_cell`` draws one arrow's glyph in, for the page to paint."""
    from .asset_class_surface import (
        ARROW_BACK,
        ARROW_BACK_COLOUR,
        ARROW_GREYED_COLOUR,
        ARROW_NEXT_COLOUR,
    )

    if str(role) == ARROW_BACK:
        return ARROW_BACK_COLOUR
    return ARROW_NEXT_COLOUR if enabled else ARROW_GREYED_COLOUR


def toggle_press(board: Any, part: Any, value: Any) -> bool:
    """Run one Sector toggle row press on ``board``, and answer whether it changed the row."""
    from .asset_class_surface import ARROW_BACK, class_groups

    asked = str(part or "")
    if asked == SECTOR_TOGGLE_PART:
        board.toggle_sector(value, class_groups(value))
        return True
    if asked == SUB_SECTOR_TOGGLE_PART:
        board.toggle_group(value, class_groups(board.layer))
        return True
    if asked != TOGGLE_ARROW_PART:
        return False
    if str(value) == ARROW_BACK:
        board.close_layer()
        return True
    if type(value) is int:
        board.turn_page(value)
        return True
    held = str(value or "")
    if held.isdigit():
        board.turn_page(int(held))
        return True
    return False


def class_walk(asset_class: Any) -> list:
    """``ata_spm.ASSET_CLASSES`` with the class ``asset_class`` names first.

    ``ata_spm.asset_class_named`` resolves the name, so a class named as an
    earlier taxonomy named it walks the class holding its markets first.
    """
    chosen = ata_spm.asset_class_named(asset_class)
    rest = [one for one in ata_spm.ASSET_CLASSES if one != chosen]
    return ([chosen] if chosen else []) + rest


def class_listing(symbol: Any, asset_class: Any, venue: Any = "") -> Any:
    """The ``ata_asset_maps.AssetListing`` one class charts ``symbol`` on.

    A crypto spot name charts on ``venue``, a name no map holds through
    ``listing_of``.
    """
    name = str(symbol)
    if str(asset_class) == ata_spm.CLASS_CRYPTO:
        held = ata_asset_maps.listing_of(name)
        if held is not None and held.form in ata_asset_maps.CONTRACT_FORMS:
            return held
        return ata_asset_maps.exchange_listing(name, venue)
    for sector in ata_asset_maps.sectors_for(asset_class):
        for one in ata_asset_maps.listings_for(sector, asset_class):
            if one.symbol.upper() == name.upper():
                return one
    read = ata_asset_maps.listing_of(name)
    if read is not None:
        return read
    return ata_asset_maps.AssetListing(symbol=name)


def name_in(folded: str, names: Any) -> str:
    """The one of ``names`` that ``folded`` spells: whole, with ``TICKER_JOIN``
    removed from both sides, with a name's ``TICKER_SEPARATORS`` folded the
    same way, or by the base ``pair_base`` answers."""
    joined = folded.replace(TICKER_JOIN, "")
    base = pair_base(folded)
    by_whole = {str(one).upper(): str(one) for one in names}
    if folded in by_whole:
        return by_whole[folded]
    by_joined = {str(one).upper().replace(TICKER_JOIN, ""): str(one) for one in names}
    if joined in by_joined:
        return by_joined[joined]
    by_folded = {fold_ticker(one): str(one) for one in names}
    if folded in by_folded:
        return by_folded[folded]
    if base and base in by_whole:
        return by_whole[base]
    return ""


def placements_of(typed: Any, asset_class: Any, reads: Any = None) -> list:
    """Every ``ata_spm.TickerPlacement`` the typed text names, the chosen
    class first, crypto rows on the venue in ``reads``."""
    folded = fold_ticker(typed)
    if not folded:
        return []
    venue = next(iter(reads or {}), "")
    found: list = []
    for one in class_walk(asset_class):
        named = name_in(folded, class_names(one, reads))
        if named:
            found.append(
                ata_spm.TickerPlacement(
                    listing=class_listing(named, one, venue),
                    asset_class=one,
                    typed=str(typed or ""),
                )
            )
    return found


def market_rules_map(reads: Any = None) -> dict:
    """Each base's ``trading_rules`` tuple off the market table the venue in
    ``reads`` holds, else empty, and a row then reads ``sizing.TRADEABLE_UNKNOWN``."""
    if not reads:
        return {}
    from ...exchange.market_inspector_fetcher import trading_rules

    try:
        return trading_rules(reads)
    except Exception as exc:
        logger.debug(MARKET_RULES_FAILED_LOG, exc)
        return {}


def fleet_scrum_excess(path: Any = None) -> tuple:
    """The largest scrum excess the saved fleet produces, and how many records
    gave one, read-only off the file ``resolve_fleet_path`` names.

    ``fleet_excess_at`` holds the answer against the file's own stamp, so the
    ticker field re-reads it only once the live process has saved again.
    """
    held = Path(path) if path is not None else resolve_fleet_path()
    try:
        stamp = held.stat()
    except OSError as exc:
        logger.debug(FLEET_STATE_UNREADABLE_LOG, exc)
        return (sizing.REFERENCE_SCRUM_EXCESS_USD, 0)
    return fleet_excess_at(str(held), (stamp.st_mtime_ns, stamp.st_size))


@lru_cache(maxsize=FLEET_EXCESS_CACHE)
def fleet_excess_at(path_text: str, stamp: tuple) -> tuple:
    """The ``fleet_scrum_excess`` answer for one ``bot_state.json`` at one
    ``stamp``, which is that file's own modified time and size.

    ``sizing.REFERENCE_SCRUM_EXCESS_USD`` and a count of 0 where the file is
    unreadable, where its fleet payload is sealed, or where it names no record
    carrying both figures.
    """
    from ...core.state_manager import FLEET_SEALED_NOTE, fleet_sealed, load_state_file

    del stamp
    try:
        state = load_state_file(path_text)
    except (OSError, ValueError) as exc:
        logger.debug(FLEET_STATE_UNREADABLE_LOG, exc)
        return (sizing.REFERENCE_SCRUM_EXCESS_USD, 0)
    if fleet_sealed(state):
        logger.warning(FLEET_STATE_SEALED_LOG, FLEET_SEALED_NOTE)
        return (sizing.REFERENCE_SCRUM_EXCESS_USD, 0)
    records = (state or {}).get(FLEET_BOTS_KEY)
    if not isinstance(records, dict):
        return (sizing.REFERENCE_SCRUM_EXCESS_USD, 0)
    figures: list = []
    for record in records.values():
        config = (record or {}).get(FLEET_CONFIG_KEY)
        if not isinstance(config, dict):
            continue
        target = config.get(FLEET_TARGET_KEY)
        interval = config.get(FLEET_INTERVAL_KEY)
        if type(target) not in (int, float) or type(interval) not in (int, float):
            continue
        one = sizing.scrumming_interval_usd(float(target), float(interval))
        if math.isfinite(one) and one > 0.0:
            figures.append(one)
    if not figures:
        return (sizing.REFERENCE_SCRUM_EXCESS_USD, 0)
    return (max(figures), len(figures))


def excess_note(excess_usd: Any, held: Any) -> str:
    """The sentence naming the excess ``ticker_tradeable`` measured against.

    ``sizing.fleet_excess_note`` for a figure ``fleet_scrum_excess`` read off
    the saved fleet, and ``sizing.assumed_excess_note`` for a ``held`` of 0.
    """
    if int(held or 0) <= 0:
        return sizing.assumed_excess_note()
    return sizing.fleet_excess_note(excess_usd, held)


def ticker_tradeable(
    symbol: Any,
    rules_map: Any = None,
    excess_usd: float = sizing.REFERENCE_SCRUM_EXCESS_USD,
) -> str:
    """What ``sizing.tradeable_answer`` says about one symbol's market.

    A symbol ``rules_map`` does not name takes ``MarketRules(read=False)``, and
    ``excess_usd`` is the figure ``fleet_scrum_excess`` read off the saved
    fleet.
    """
    held = (rules_map or {}).get(str(symbol).upper())
    if held is None:
        unread = sizing.quote_rate(symbol, None)
        return sizing.tradeable_answer(
            MarketRules(read=False), None, excess_usd, rate=unread
        )
    rules, price, market = held
    rated = (rules_map or {}).get(sizing.rate_quote(market))
    rate = sizing.quote_rate(market, rated[1] if rated else None)
    return sizing.tradeable_answer(rules, price, excess_usd, rate=rate)


def ticker_offer(
    symbol: Any,
    asset_class: Any,
    rules_map: Any = None,
    excess_usd: float = sizing.REFERENCE_SCRUM_EXCESS_USD,
) -> list:
    """One completer row: the symbol, its class and ``TICKER_OFFER_FORMAT``.

    The row carries the listing's contract form, the word
    ``ata_asset_maps.deployability_badge`` answers and the word
    ``ticker_tradeable`` answers for ``excess_usd``.
    """
    listing = class_listing(symbol, asset_class)
    return [
        str(symbol),
        str(asset_class),
        TICKER_OFFER_FORMAT.format(
            symbol=symbol,
            asset_class=asset_class,
            form=listing.form_label,
            deploy=ata_asset_maps.deployability_badge(listing, asset_class),
            tradeable=ticker_tradeable(symbol, rules_map, excess_usd),
        ),
    ]


@dataclass
class TickerOffers:
    """The ``ticker_offer`` rows the field lists and the names kept off them.

    ``dropped`` names every market ``ticker_tradeable`` read as
    ``sizing.TRADEABLE_NO``, and ``excess_note`` names the excess each answer
    was measured against.
    """

    rows: list = field(default_factory=list)
    dropped: list = field(default_factory=list)
    excess_note: str = ""


def ticker_offers(typed: Any, asset_class: Any, reads: Any = None) -> TickerOffers:
    """The ``ticker_offer`` rows ``typed`` names across every class, prefix
    matches first and the chosen class first inside each, capped at
    ``TICKER_MATCH_LIMIT``, with a ``sizing.TRADEABLE_NO`` market on
    ``dropped`` instead. A typed pair offers the crypto base while its quote
    part starts one of ``DEFAULT_QUOTES``; no venue is asked.

    ``fleet_scrum_excess`` reads the excess every answer is measured against,
    and ``excess_note`` carries the sentence naming it.
    """
    asked = fold_ticker(typed)
    if not asked:
        return TickerOffers()
    base, _, quote_part = asked.partition(TICKER_JOIN)
    pair_typed = TICKER_JOIN in asked and any(
        one.startswith(quote_part) for one in DEFAULT_QUOTES
    )
    rules_map = market_rules_map(reads)
    excess, held = fleet_scrum_excess()
    note = excess_note(excess, held)
    starts: list = []
    holds: list = []
    dropped: list = []
    for one in class_walk(asset_class):
        for symbol in class_names(one, reads):
            folded = symbol.upper()
            starting = folded.startswith(asked) or (pair_typed and folded == base)
            if not starting and asked not in folded:
                continue
            if ticker_tradeable(symbol, rules_map, excess) == sizing.TRADEABLE_NO:
                dropped.append(str(symbol))
                continue
            (starts if starting else holds).append(
                ticker_offer(symbol, one, rules_map, excess)
            )
    return TickerOffers(
        rows=(starts + holds)[:TICKER_MATCH_LIMIT],
        dropped=dropped,
        excess_note=note,
    )


def empty_sector_line(asset_class: Any) -> str:
    """The line naming one class's sectors that list no market, with its count.

    ``ata_asset_maps.unlisted_sectors`` names them and
    ``ata_asset_maps.sector_absence`` says why, empty while the class has none.
    """
    empty = ata_asset_maps.unlisted_sectors(asset_class)
    if not empty:
        return ""
    return TICKER_EMPTY_SECTORS_FORMAT.format(
        sectors=EMPTY_SECTOR_JOIN.join(empty),
        reason=ata_asset_maps.sector_absence(asset_class),
    )


def untradeable_line(dropped: Any = (), excess_note: Any = "") -> str:
    """``TICKER_UNTRADEABLE_FORMAT`` over the names ``ticker_offers`` dropped,
    empty while ``dropped`` names none.

    ``TICKER_UNTRADEABLE_MEASURED_FORMAT`` answers where ``excess_note`` names
    the excess the drop was measured against.
    """
    names = [str(one) for one in dropped or ()]
    if not names:
        return ""
    joined = UNTRADEABLE_JOIN.join(names)
    if not str(excess_note or ""):
        return TICKER_UNTRADEABLE_FORMAT.format(count=len(names), names=joined)
    return TICKER_UNTRADEABLE_MEASURED_FORMAT.format(
        count=len(names), note=str(excess_note), names=joined
    )


def ticker_note(
    asset_class: Any,
    note: Any = "",
    typed: Any = "",
    dropped: Any = (),
    excess_note: Any = "",
) -> str:
    """The line under the ticker field, from the last press or from the sector.

    A ``typed`` name the class declares and lists no market for carries
    ``empty_sector_line`` ahead of the press's own note, so a press on one of
    those sectors does not replace the count of zero the tree states. Then a
    ``note`` the last press left is what the field carries; a class holding
    tickers carries ``empty_sector_line``; a sector ``class_tickers`` lists
    nothing for carries ``TICKER_PRESS_LIST_FORMAT`` while
    ``CLASS_PRESS_SOURCES`` names its venue, else ``TICKER_NO_LIST_FORMAT``.
    ``untradeable_line`` ends the note while ``dropped`` names a market, and
    carries ``excess_note`` where one is given.
    """
    unlisted = ata_asset_maps.unlisted_sectors(asset_class)
    if unlisted and ata_asset_maps.sector_named(typed, asset_class) in unlisted:
        held = empty_sector_line(asset_class)
    elif note:
        held = str(note)
    elif class_tickers(asset_class):
        held = empty_sector_line(asset_class)
    else:
        source = CLASS_PRESS_SOURCES.get(str(asset_class))
        held = (
            TICKER_PRESS_LIST_FORMAT.format(sector=asset_class, source=source)
            if source
            else TICKER_NO_LIST_FORMAT.format(sector=asset_class)
        )
    tail = untradeable_line(dropped, excess_note)
    if not tail:
        return held
    return f"{held} {tail}" if held else tail


def market_listing(ticker: Any, asset_class: Any, reads: Any = None) -> Any:
    """The ``ata_spm.TickerPlacement`` a typed ticker names, across every
    class, ``placements_of`` walking the chosen class first.

    A chosen class ``class_tickers`` lists nothing for takes any name no class
    holds, a name no class holds under a listing class answers None, and a
    ``CLASS_PRESS_SOURCES`` class with no list read yet reads the venue in
    ``reads`` first, through ``futures_listings``.
    """
    if (
        ata_spm.asset_class_named(asset_class) in FUTURES_CLASSES
        and fold_ticker(ticker)
        and not ata_asset_maps.futures_tickers()
    ):
        ata_asset_maps.futures_listings(reads)
    placed = placements_of(ticker, asset_class, reads)
    if placed:
        return placed[0]
    folded = fold_ticker(ticker)
    if not folded or class_tickers(asset_class):
        return None
    return ata_spm.TickerPlacement(
        listing=ata_asset_maps.AssetListing(symbol=folded),
        asset_class=str(asset_class),
        typed=str(ticker or ""),
    )


def open_chart_folder() -> str:
    """Ask the host to show the chart image directory, and answer its path.

    ``ata_post_paths.venue_post_roots`` creates the root and one folder per
    name in ``ata_spm_push.TARGET_NAMES`` first, so the press opens a root
    holding every venue folder before any chart is drawn.
    """
    root = ata_post_paths.get_ata_post_root()
    ata_post_paths.venue_post_roots(ata_spm_push.TARGET_NAMES)
    if not ata_spm_push.open_path(root):
        logger.warning(CHART_FOLDER_FAILED_LOG, root, HANDLER_REFUSED_TEXT)
    return str(root)


def chart_folder_line(path: Any) -> str:
    """The line a Chart Folder press leaves, naming the root opened.

    The host writes it to the Trading Gate Activity and to the log in one call, so
    ``open_chart_folder`` itself logs only a refusal.
    """
    return CHART_FOLDER_OPENED_LOG % (path,)


#: The part each press reports, and the press key ``PushBoard.press_lines`` reads.
PRESS_KEYS = {
    POST_SELECTED_PART: ata_spm_push.PRESS_POST_SELECTED,
    POST_ALL_PART: ata_spm_push.PRESS_POST_ALL,
    FULL_AUTO_PART: ata_spm_push.PRESS_FULL_AUTO,
}


def push_press_lines(board: Any, key: Any, answered: Any) -> list:
    """The Trading Gate Activity lines one Ready to Send press leaves, both hosts alike.

    A post press hands its records to ``PushBoard.press_lines``; the Chart
    Folder press names the root it opened; every other press leaves none.
    """
    part = str(key)
    if part == CHART_FOLDER_PART:
        return [chart_folder_line(answered)]
    press = PRESS_KEYS.get(part)
    if press is None:
        return []
    return board.press_lines(press, answered)


def inspector_candles(inspector: Any, symbol: Any, timeframe: Any) -> list:
    """The candles the last universe scan kept for one symbol on one timeframe."""
    held = getattr(inspector, "last_candles", None) or {}
    return list((held.get(str(symbol)) or {}).get(str(timeframe)) or [])


def inspector_scan_age(inspector: Any) -> float:
    """The seconds since the Market Inspector's last universe scan.

    An analyzer that has never scanned answers ``NO_SCAN_AGE``, which no
    freshness window accepts.
    """
    import time

    at = float(getattr(inspector, "last_scan_ts", 0.0) or 0.0)
    if at <= 0.0:
        return NO_SCAN_AGE
    return max(0.0, time.time() - at)


def sector_candle_read(
    inspector: Any,
    symbol: Any,
    timeframe: Any,
    reads: Any = None,
    scan_venue: Any = "",
    before_s: Optional[float] = None,
) -> tuple:
    """The source, the candles and the refusal for one scanned symbol.

    A map or screener row ``listing_of`` names reads through its own venue, a
    contract row and every crypto name through each venue in ``reads`` in
    turn until one answers, a crypto name taking ``inspector_candles`` while
    the universe scan of that venue, ``scan_venue``, is younger than
    ``CANDLES_FRESH_SECONDS``, no venue named answers ``NO_VENUE_TEXT``, and
    a ``before_s`` reads up to ``HISTORY_LIMIT`` candles opening before that
    second from the venue.
    """
    import asyncio

    from ...exchange.market_inspector_fetcher import (
        NO_VENUE_TEXT,
        fetch_market_timeframe_read,
        fetch_symbol_timeframe_read,
    )
    from .trade_charts_tab_surface import HISTORY_LIMIT

    earlier = {} if before_s is None else {"bars": HISTORY_LIMIT, "before_s": before_s}
    listing = ata_asset_maps.listing_of(symbol)
    contract = listing is not None and listing.form in ata_asset_maps.CONTRACT_FORMS
    if listing is not None and not contract:
        candles, refusal = (
            ata_asset_maps.venue_candle_read(symbol, timeframe)
            if before_s is None
            else ata_asset_maps.venue_history_read(
                symbol, timeframe, before_s, HISTORY_LIMIT
            )
        )
        return listing.venue, candles, refusal
    if not reads:
        return ata_asset_maps.NO_VENUE, [], NO_VENUE_TEXT
    fresh = inspector_scan_age(inspector) < CANDLES_FRESH_SECONDS
    tried = ""
    refusal = ""
    for venue, source in dict(reads).items():
        tried = str(venue)
        one_read = {venue: source}
        if listing is not None and contract:
            candles, refusal = asyncio.run(
                fetch_market_timeframe_read(
                    one_read, listing.ticker, timeframe, **earlier
                )
            )
        else:
            scanned = before_s is None and str(scan_venue or "") == tried and fresh
            held = inspector_candles(inspector, symbol, timeframe) if scanned else []
            if held:
                return CANDLES_FROM_SCAN, held, ""
            candles, refusal = asyncio.run(
                fetch_symbol_timeframe_read(one_read, symbol, timeframe, **earlier)
            )
        if candles:
            return tried, list(candles), ""
    return tried, [], refusal


def timer_tile_rows(push: Any) -> list:
    """One row per ``PushBoard.timer_tiles`` tile, its line style and its close value."""
    rows = []
    for tile in push.timer_tiles():
        row = tile.row()
        row["line_style"] = timer_line_style(row)
        row["close_value"] = TIMER_CLOSE_VALUE_FORMAT.format(
            symbol=row["symbol"], timeframe=row["timeframe"]
        )
        rows.append(row)
    return rows


def timer_close_pair(value: Any) -> tuple:
    """The market and timeframe one ``TIMER_CLOSE_VALUE_FORMAT`` press carries."""
    symbol, _split, timeframe = str(value or "").partition(TIMER_CLOSE_VALUE_SPLIT)
    return symbol, timeframe


def ata_spm_skin(model: Any) -> dict:
    """Every value the ATA-SPM control row is drawn from, and its state."""
    row = model.ata_row()
    offered = ticker_offers(
        row["sector_text"], row["sector_class"], model.ticker_reads_now()
    )
    return {
        "toggles": sector_toggles(model.board),
        "toggles_part": SECTOR_TOGGLES_PART,
        "toggles_name": SECTOR_TOGGLES_NAME,
        "toggle_width_px": ASSET_CATEGORY_WIDTH_PX,
        "toggle_spacing_px": SETTINGS_ROW_SPACING_PX,
        "ticker_placeholder": TICKER_FIELD_PLACEHOLDER,
        "ticker_tooltip": TICKER_FIELD_TOOLTIP,
        "ticker_min_width_px": TICKER_FIELD_MIN_WIDTH_PX,
        "scan_label": SCAN_NOW_LABEL,
        "scan_busy_label": ata_spm.SCAN_BUSY_LABEL,
        "scan_running": bool(model.board.scanning),
        "scan_tooltip": SCAN_NOW_TOOLTIP,
        "scan_width_px": SCAN_NOW_WIDTH_PX,
        "scan_all_label": SCAN_ALL_LABEL,
        "scan_all_tooltip": SCAN_ALL_TOOLTIP,
        "scan_all_part": SCAN_ALL_PART,
        "timer_tiles": timer_tile_rows(model.push),
        "timer_tiles_part": TIMER_TILES_PART,
        "timer_tile_part": TIMER_TILE_PART,
        "timer_pair_part": TIMER_PAIR_PART,
        "timer_countdown_part": TIMER_COUNTDOWN_PART,
        "timer_tile_width_px": TIMER_TILE_WIDTH_PX,
        "timer_tile_spacing_px": TIMER_TILE_SPACING_PX,
        "timer_region_height_px": TIMER_REGION_HEIGHT_PX,
        "timer_tiles_empty_text": TIMER_TILES_EMPTY_TEXT,
        "timer_tile_style": TIMER_TILE_STYLE,
        "timer_pair_style": TIMER_PAIR_STYLE,
        "timer_empty_style": TIMER_EMPTY_STYLE,
        "timer_close_part": TIMER_CLOSE_PART,
        "timer_close_text": TIMER_CLOSE_TEXT,
        "timer_close_style": TIMER_CLOSE_STYLE,
        "timer_close_size_px": TIMER_CLOSE_SIZE_PX,
        "timer_close_tooltip": TIMER_CLOSE_TOOLTIP,
        "button_height_px": PUSH_BUTTON_HEIGHT_PX,
        "field_height_px": FIELD_HEIGHT_PX,
        "timeframe_title": TIMEFRAME_TITLE,
        "box_tooltip_format": TIMEFRAME_BOX_TOOLTIP_FORMAT,
        "box_width_px": TIMEFRAME_BOX_WIDTH_PX,
        "box_row_part": TIMEFRAME_ROW_PART,
        "sector_row_part": SECTOR_ROW_PART,
        "title_part": SECTION_TITLE_PART,
        "row_spacing_px": ATA_ROW_SPACING_PX,
        "field_padding_px": list(FIELD_PADDING_PX),
        "field_border_px": FIELD_BORDER_PX,
        "sector_text": row["sector_text"],
        "sector_class": row["sector_class"],
        "ticker_matches": offered.rows,
        "ticker_note": ticker_note(
            row["sector_class"],
            model.board.note,
            row["sector_text"],
            offered.dropped,
            offered.excess_note,
        ),
        "ticker_note_part": TICKER_NOTE_PART,
        "ticker_note_colour": TICKER_NOTE_COLOUR,
        "ticker_note_size_px": TICKER_NOTE_SIZE_PX,
        "ticker_match_part": TICKER_MATCH_PART,
        "boxes": [list(one) for one in row["boxes"]],
        "sectors": [sector_row(one) for one in model.board.sectors],
        "timeframe_labels": dict(ata_spm.TIMEFRAME_LABELS),
        "crypto_timeframes": list(ata_spm.CRYPTO_TIMEFRAMES),
        "slower_timeframes": list(ata_spm.SLOWER_TIMEFRAMES),
        "no_sector_text": ATA_SPM_NO_SECTOR_TEXT,
    }


PAIR_HEADLINE_FORMAT = "{long}  ▸  {short}"
PAIR_META_FORMAT = "score {score}  •  correlation {correlation}"


def push_to_sim_actions() -> list:
    """Push to Sim, the one button an open candidate entry draws."""
    return [
        action_row(
            PUSH_TO_SIM_PART,
            PUSH_TO_SIM_LABEL,
            PUSH_TO_SIM_TOOLTIP,
            PUSH_TO_SIM_WIDTH_PX,
        )
    ]


def push_to_paper_actions() -> list:
    """Push to Paper, the button an open candidate entry draws beside Push to
    Sim."""
    return [
        action_row(
            PUSH_TO_PAPER_PART,
            PUSH_TO_PAPER_LABEL,
            PUSH_TO_PAPER_TOOLTIP,
            PUSH_TO_PAPER_WIDTH_PX,
        )
    ]


def candidate_push_actions() -> list:
    """Both destination buttons an open candidate entry draws, Push to Sim then
    Push to Paper."""
    return [*push_to_sim_actions(), *push_to_paper_actions()]


def pair_push_candidates(pair: Any) -> dict:
    """One opposing pair as ``{"bots", "wires"}``, the payload a push takes:
    one ``{"symbol", "target_usd"}`` row per side and an empty ``wires``.

    The pair names no dollar figure, so each side takes the Bot Wizard's own
    ``target_balance`` default, which is what ``new_bot_specs`` gives a new
    Back Test bot.
    """
    from .bot_wizard_surface import NUMBER_FIELDS

    target_usd = float(NUMBER_FIELDS["target_balance"]["value"])
    sides = [
        str(getattr(getattr(pair, "long_side", None), "symbol", "") or ""),
        str(getattr(getattr(pair, "short_side", None), "symbol", "") or ""),
    ]
    bots: list = []
    seen: set = set()
    for symbol in sides:
        if symbol and symbol not in seen:
            seen.add(symbol)
            bots.append({"symbol": symbol, "target_usd": target_usd})
    return {"bots": bots, "wires": []}


def refresh_venue(meta: Any, symbol: Any) -> str:
    """The venue scan report ``meta`` read ``symbol``'s base from, else its first venue, else empty."""
    from ...exchange.market_inspector_fetcher import SYMBOL_VENUES_KEY

    held = dict(meta or {})
    venues = held.get(SYMBOL_VENUES_KEY)
    base = str(symbol or "").split("/", 1)[0].upper()
    named = venues.get(base) if isinstance(venues, dict) else None
    return str(named or held.get("venue") or "")


def stamped_candidate(candidate: Any, meta: Any) -> dict:
    """``candidate`` carrying, under ``ata_spm.CANDIDATE_VENUE_KEY``, the
    ``refresh_venue`` of its first bot's symbol, empty where ``meta`` names none."""
    held = dict(candidate or {})
    bots = held.get("bots") or []
    first = bots[0] if isinstance(bots, list) and bots else {}
    symbol = first.get("symbol") if isinstance(first, dict) else ""
    held[ata_spm.CANDIDATE_VENUE_KEY] = refresh_venue(meta, symbol)
    return held


def pair_entry(pair: Any) -> dict:
    """One opposing pair as the entry its zone steps through."""
    method = getattr(pair, "method", None)
    return zone_entry(
        PAIR_HEADLINE_FORMAT.format(
            long=PAIR_SIDE_FORMAT.format(
                symbol=pair.long_side.symbol, signal=pair.long_side.signal
            ),
            short=PAIR_SIDE_FORMAT.format(
                symbol=pair.short_side.symbol, signal=pair.short_side.signal
            ),
        ),
        PAIR_META_FORMAT.format(
            score=PAIR_SCORE_FORMAT.format(
                score=pair.long_side.score + pair.short_side.score
            ),
            correlation=CORRELATION_FORMAT.format(correlation=pair.correlation_30d),
        ),
        method.as_dict() if hasattr(method, "as_dict") else method,
        actions=candidate_push_actions(),
    )


class TimeframeState:
    """One timeframe reading, as the table cell reads it."""

    def __init__(
        self,
        bb_position: float = 0.5,
        z_score: float = 0.0,
        tightening: bool = False,
        at_upper_extreme: bool = False,
        at_lower_extreme: bool = False,
    ) -> None:
        self.bb_position = bb_position
        self.z_score = z_score
        self.tightening = tightening
        self.at_upper_extreme = at_upper_extreme
        self.at_lower_extreme = at_lower_extreme


class SignalState:
    """One market signal, as both screens read it."""

    def __init__(
        self,
        symbol: str = NO_SYMBOL,
        signal: str = NO_SYMBOL,
        score: float = NO_SCORE,
        direction: str = NO_SYMBOL,
        per_tf: Optional[dict] = None,
        is_active: bool = False,
    ) -> None:
        self.symbol = symbol
        self.signal = signal
        self.score = score
        self.direction = direction
        self.per_tf = {} if per_tf is None else per_tf
        self.is_active = is_active


class PairState:
    """One opposing pair, as both screens read it.

    method is the cointegration_test verdict that let the pair
    through, and the Opposing Trades zone prints its label and statistic.
    """

    def __init__(
        self,
        long_side: Any,
        short_side: Any,
        correlation_30d: float,
        method: Any = None,
    ) -> None:
        self.long_side = long_side
        self.short_side = short_side
        self.correlation_30d = correlation_30d
        self.method = method


class InspectorSource:
    """The process-wide analyzer, as a stand-in the screen is driven with.

    ``raises`` is what the analyzer throws instead of accepting a scan,
    which is how the screen's scan-failure path is driven.
    """

    def __init__(
        self,
        signals: Optional[list] = None,
        pairs: Optional[list] = None,
        raises: Optional[BaseException] = None,
    ) -> None:
        self.last_signals = [] if signals is None else list(signals)
        self.last_pairs = [] if pairs is None else list(pairs)
        self.raises = raises
        self.scans: list = []

    def scan_universe(
        self,
        candles_by_symbol_by_tf: Any,
        active_symbols: Any,
        closes_by_symbol: Any,
    ) -> None:
        """Take one scan, or refuse it the way the analyzer refuses."""
        self.scans.append(
            [
                candles_by_symbol_by_tf,
                sorted(active_symbols or []),
                closes_by_symbol,
            ]
        )
        if self.raises is not None:
            raise self.raises

    def get_signal(self, symbol: Any) -> Any:
        """The signal for one asset, or nothing when the scan missed it."""
        for found in self.last_signals:
            if found.symbol == symbol:
                return found
        return None


class TopologyPaneModel:
    """The right pane, as far as the Market Inspector screen reaches it."""

    def __init__(self, proposals: Optional[list] = None) -> None:
        self.proposals = [] if proposals is None else list(proposals)
        self.dismiss_store: Any = None
        self.proposal_source: Any = None
        self.adopt_handlers: list = []

    def set_dismiss_store(self, store: Any) -> None:
        """Take the place the pane persists its dismissals in."""
        self.dismiss_store = store

    def set_proposal_source(self, getter: Any) -> None:
        """Take the callable the pane pulls its proposals from."""
        self.proposal_source = getter

    @property
    def adoptRequested(self) -> Any:
        """The Adopt signal the screen wires the main window onto."""
        return self

    def connect(self, handler: Any) -> None:
        """Wire one handler onto the Adopt signal."""
        self.adopt_handlers.append(handler)


class MarketInspectorScreenModel:
    """The Market Inspector screen: its filter row, its six zones, its pane.

    ``start_fetch`` refuses in the places the shipped screen refuses and
    hands the fetch to the scheduler otherwise. ``fetch_and_analyze``
    writes the fetch report, feeds the analyzer and redraws.
    ``render_signals`` fills the pair rows from the analyzer's most recent
    scan. Every step is appended to ``calls`` in the order the shipped
    screen makes it.
    """

    ADOPT_SIGNAL_NAME = "adoptRequested"

    def __init__(
        self,
        inspector_source: Any = None,
        fetcher: Any = None,
        topologies_pane: Any = None,
    ) -> None:
        self.inspector_source = inspector_source
        self.fetcher = fetcher
        self.topologies_pane = topologies_pane
        self.accessible_name = ACCESSIBLE_NAME
        self.style_sheet = STYLE_SHEET
        self.active_symbols: set = set()
        self.last_meta: dict = {}
        self.pending_refresh = False
        self.scan_phase = SCAN_NOT_ASKED
        self.connectors_getter: Any = None
        self.scheduler: Any = None
        self.ata_run_source: Any = None
        self.ata_asset_source: Any = None
        self.ata_candle_source: Any = None
        self.ata_class_source: Any = None
        self.phantom_lookup: Any = None
        self.fleet_ids: list = []
        self.board = ata_spm.SectorBoard()
        self.push = ata_spm_push.PushBoard()
        self.push.settings.set_vault(encryption.default_vault())
        self.push.settings.set_connector(
            ata_spm_signin.build_connector(ata_spm_signin.default_session())
        )
        self.push.set_sender(ata_spm_send.build_sender(self.push.settings))
        self.refresh_enabled = True
        self.status_label_text = STATUS_INITIAL_TEXT
        self.pair_rows: list = []
        self.pairs: list = []
        self.scan_counts: dict = {}
        self.zone_at: dict = {}
        self.zone_open: dict = {}
        self.scheduled: list = []
        self.emitted: list = []
        self.press_lines: list = []
        self.calls: list = []
        self.set_ata_sources(sector_assets, self.scanned_candles, self.class_markets)
        self.build_ui()

    def build_ui(self) -> None:
        """Build the filter row, the status line and empty pair rows."""
        self.refresh_enabled = True
        self.status_label_text = STATUS_INITIAL_TEXT
        self.pair_rows = []
        self.calls.append([SCREEN_BUILT])

    def set_status(self, text: str) -> None:
        """Show ``text`` on the status line."""
        self.status_label_text = text

    def set_refresh_enabled(self, enabled: bool) -> None:
        """Let the operator press Refresh, or refuse while a scan runs."""
        self.refresh_enabled = bool(enabled)

    def fill_pair_rows(self, pairs: Any) -> None:
        """Hold one Opposing Pairs row per entry of ``pairs``."""
        rows = list(pairs)
        self.pairs = rows
        set_row_count(self.pair_rows, len(rows), len(PAIR_COLUMNS))
        for index, found in enumerate(rows):
            fill_pair_row(self.pair_rows[index], found)
        self.calls.append([PAIRS_DRAWN, len(self.pair_rows)])

    def inspector(self) -> Any:
        """The analyzer this screen reads, injected or process-wide.

        Resolved on the call, never at import: the process-wide analyzer
        is built by the accessor the first time anything asks for it.
        """
        if self.inspector_source is not None:
            return self.inspector_source
        from ...trading.market_inspector import get_shared_inspector

        return get_shared_inspector()

    def scan_state(self) -> str:
        """Whether a scan is unasked, running, or finished.

        One of ``SCAN_NOT_ASKED``, ``SCAN_RUNNING`` or ``SCAN_FINISHED``,
        which is what tells an empty table apart from one waiting on a
        scan nobody started.
        """
        return self.scan_phase

    def set_ata_run_source(self, getter: Any) -> None:
        """Take the callable the ATA-SPM region reads its run report from."""
        self.ata_run_source = getter
        self.calls.append([ATA_SOURCE_SET])

    def set_phantom_source(self, lookup: Any) -> None:
        """Take the callable the Phantom Bot HTF Signals zone looks one bot id up with."""
        self.phantom_lookup = lookup
        self.calls.append([PHANTOM_SOURCE_SET])

    def phantom_bots(self) -> Optional[list]:
        """The ``phantom_fleet`` of ``fleet_ids``, None while no lookup is wired."""
        return phantom_fleet(self.fleet_ids, self.phantom_lookup)

    def ata_run(self) -> Any:
        """The ATA-SPM run report, or None while no source answers.

        A source that raises reads as no source, so the region says it
        is unwired rather than showing a run nobody can read back.
        """
        getter = self.ata_run_source
        if getter is None:
            return None
        try:
            return dict(getter() or {})
        except Exception as exc:  # noqa: BLE001 - optional producer
            logger.debug(ATA_RUN_FAILED_LOG, exc)
            return None

    def set_ata_sources(
        self, asset_source: Any, candle_source: Any, class_source: Any = None
    ) -> None:
        """Wire the assets a sector holds, the candles each one charts on, and
        the markets a class lists by volume."""
        self.ata_asset_source = asset_source
        self.ata_candle_source = candle_source
        self.ata_class_source = class_source
        self.calls.append([ATA_SOURCES_SET])

    def ticker_reads_now(self) -> dict:
        """The ``ticker_reads`` of ``connectors_now``."""
        return ticker_reads(self.connectors_now())

    def press_toggle(self, part: Any, value: Any) -> bool:
        """Run one Sector toggle row press through ``toggle_press``, and answer whether it changed the row."""
        changed = toggle_press(self.board, part, value)
        self.calls.append([TOGGLE_PRESSED, str(part or ""), str(value or "")])
        return changed

    def hold_line(self, host: Any, hold_s: Any, refusal: Any) -> None:
        """Record the ``ata_spm.SCAN_HOLD_FORMAT`` line one rate refusal leaves."""
        line = ata_spm.SCAN_HOLD_FORMAT.format(
            venue=host, seconds=float(hold_s), refusal=refusal
        )
        logger.info(line)
        self.calls.append([SCAN_HELD, str(host), float(hold_s)])

    def class_markets(self, asset_class: Any, pace: Any = None) -> Any:
        """The ``ata_spm.MarketOrder`` one class holds, on its ``sector_reads``."""
        return class_markets(
            asset_class, sector_reads(asset_class, self.connectors_now()), pace
        )

    def scanned_candles(self, symbol: Any, timeframe: Any) -> list:
        """The candles for one scanned symbol, from the source its map names.

        A source this screen cannot reach answers none, so the timeframe
        reads unread and Scan Now takes no exception.
        """
        return self.candle_read(symbol, timeframe)[1]

    def candle_read(
        self, symbol: Any, timeframe: Any, before_s: Optional[float] = None
    ) -> tuple:
        """The venue, the candles and the refusal ``sector_candle_read`` answers
        for one scanned symbol, before ``before_s`` when given; a source this
        screen cannot reach answers none with the exception as the refusal."""
        reads = symbol_reads(symbol, self.connectors_now())
        try:
            return sector_candle_read(
                self.inspector(),
                symbol,
                timeframe,
                reads,
                refresh_venue(self.last_meta, symbol),
                before_s,
            )
        except Exception as exc:  # noqa: BLE001 - the source is off-process
            logger.debug(CANDLE_READ_FAILED_LOG, symbol, timeframe, exc)
            host = ata_asset_maps.host_of(symbol, next(iter(reads), ""))
            return host, [], f"{type(exc).__name__}: {exc}"

    def market_placement(self, ticker: Any, asset_class: Any) -> Any:
        """``market_listing`` on ``ticker_reads_now``, for ``scan_now``."""
        return market_listing(ticker, asset_class, self.ticker_reads_now())

    def read_host(self, symbol: Any) -> str:
        """The venue one scanned symbol's read is paced under: its listing's, else its first read's."""
        reads = symbol_reads(symbol, self.connectors_now())
        return ata_asset_maps.host_of(symbol, next(iter(reads), ""))

    def ata_report(self) -> Any:
        """The ATA-SPM zone's own run report, empty until a scan has run.

        The Ready to Send count comes off ``push.bucket``, which is what
        phase four filled.
        """
        held = self.board.report()
        if held:
            held[ATA_SPM_READY_KEY] = len(self.push.bucket.posts)
        return held

    def sector_at(self) -> Any:
        """The sector the ATA-SPM zone is showing, or None while it holds none."""
        return self.board.sector_at(self.zone_at.get(ATA_SPM_MODULE, 0))

    def set_sector_text(self, text: Any) -> None:
        """Take what the operator typed into the sector field."""
        self.board.set_text(text)
        self.calls.append([SECTOR_TEXT_SET, self.board.text])

    def toggle_timeframe(self, key: Any) -> None:
        """Tick or untick one timeframe, on the sector shown or on the next one."""
        at = self.zone_at.get(ATA_SPM_MODULE, 0)
        ticked = self.board.toggle_timeframe(at, key)
        self.calls.append([TIMEFRAME_TOGGLED, str(key), ticked])

    def scan_now(self) -> Any:
        """Press Scan Now: read the typed ticker's market, or each lit Sector's
        markets by volume, kept to its lit Sub-sectors, until ``hits_per_scan`` hits.

        Answers the ``ata_spm.AtaSpmRun`` the three phases produced, or None
        when ``market_placement`` cannot place the ticker, or no Sector is
        lit, and the board is left carrying the note that says so.
        """
        pace = ata_asset_maps.scan_now_pace(
            tuple(scan_reads(self.connectors_now())), self.hold_line
        )
        added = self.board.scan_now(
            self.ata_asset_source or sector_assets,
            self.paced_source(pace),
            self.push.settings.message_format,
            self.push.settings.max_supporting_indicators,
            self.market_placement,
            self.ata_class_source or self.class_markets,
            self.push.settings.hits_per_scan,
            self.zone_at.get(ATA_SPM_MODULE, 0),
            history_source=self.paced_history(pace),
            group_source=markets_in_group,
        )
        if added != ata_spm.NO_NEW_SECTOR:
            self.zone_at[ATA_SPM_MODULE] = added
        if self.board.note:
            self.calls.append([SCAN_NOW_REFUSED, self.board.note])
            return None
        if self.board.run is None:
            self.calls.append([SCAN_NOW_UNNAMED])
            return None
        self.push.load_run(self.board.run)
        self.push.after_scan(self.board.run)
        self.zone_at[READY_TO_SEND_ZONE] = 0
        self.calls.append(
            [SCAN_NOW_RUN, len(self.board.sectors), len(self.board.run.calls)]
        )
        return self.board.run

    def paced_source(self, pace: Any) -> Any:
        """The candle source a walk reads through ``pace``: an injected
        ``ata_candle_source`` as given, else ``candle_read``."""
        injected = self.ata_candle_source

        def read(symbol: Any, timeframe: Any) -> tuple:
            if injected is not None and injected != self.scanned_candles:
                return self.read_host(symbol), injected(symbol, timeframe), ""
            return self.candle_read(symbol, timeframe)

        def paced(symbol: Any, timeframe: Any) -> list:
            return ata_spm.paced_read(
                pace,
                self.read_host(symbol),
                lambda: read(symbol, timeframe),
            )[1]

        return paced

    def paced_history(self, pace: Any) -> Optional[Any]:
        """The earlier-candle read ``ata_spm.pull`` takes through ``pace``: ``candle_read`` before a second, none for an injected source."""
        injected = self.ata_candle_source
        if injected is not None and injected != self.scanned_candles:
            return None

        def earlier(symbol: Any, timeframe: Any, before_s: Any) -> list:
            return ata_spm.paced_read(
                pace,
                self.read_host(symbol),
                lambda: self.candle_read(symbol, timeframe, float(before_s)),
            )[1]

        return earlier

    def scan_all(self) -> Any:
        """Press Scan All: walk every lit Sector's markets on every timeframe,
        kept to its lit Sub-sectors, with no hit target, and answer the
        ``ata_spm.AtaSpmRun`` the walk produced.

        Every read goes through ``ata_asset_maps.scan_all_pace`` on every
        venue ``scan_reads`` names, each hold recorded by ``hold_line``.
        """
        from .asset_class_surface import class_groups

        pace = ata_asset_maps.scan_all_pace(
            tuple(scan_reads(self.connectors_now())), self.hold_line
        )
        paced = self.paced_source(pace)

        sectors, added, found, note = self.board.compute_all(
            self.ata_asset_source or sector_assets,
            paced,
            self.push.settings.message_format,
            self.push.settings.max_supporting_indicators,
            self.ata_class_source
            or (lambda asset_class: self.class_markets(asset_class, pace)),
            history_source=self.paced_history(pace),
            group_source=markets_in_group,
            group_names=class_groups,
        )
        self.board.take(sectors, added, found, note)
        if added != ata_spm.NO_NEW_SECTOR:
            self.zone_at[ATA_SPM_MODULE] = added
        if self.board.note:
            self.calls.append([SCAN_NOW_REFUSED, self.board.note])
            return None
        if self.board.run is None:
            self.calls.append([SCAN_NOW_UNNAMED])
            return None
        self.push.load_run(self.board.run)
        self.push.after_scan(self.board.run)
        self.zone_at[READY_TO_SEND_ZONE] = 0
        self.calls.append(
            [SCAN_ALL_RUN, len(self.board.sectors), len(self.board.run.calls)]
        )
        return self.board.run

    def bucket_at(self) -> int:
        """The zone index the Ready to Send stepper is showing."""
        return self.zone_at.get(READY_TO_SEND_ZONE, 0)

    def push_action(self, key: Any) -> Any:
        """Run one Ready to Send or settings press and answer what it did.

        ``key`` is the part name the button reported, and an unknown one
        answers None.
        """
        handled = {
            APPROVE_PART: lambda: self.push.bucket.approve(self.bucket_at()),
            DECLINE_PART: lambda: self.push.bucket.decline(self.bucket_at()),
            POST_SELECTED_PART: lambda: self.push.post_selected(self.bucket_at()),
            POST_ALL_PART: self.push.post_all,
            FULL_AUTO_PART: self._press_full_auto,
            CHART_FOLDER_PART: open_chart_folder,
            SETTINGS_PART: self._press_settings,
            THUMBNAIL_PART: self._press_thumbnail,
            CONNECT_PART: self._press_connect,
            BACK_PART: self._press_back,
            ZONES_PART: self._press_settings,
        }.get(str(key))
        if handled is None:
            return None
        answered = handled()
        self.calls.append([PUSH_ACTION_SET, str(key)])
        self.press_lines = push_press_lines(self.push, key, answered)
        return answered

    def _press_thumbnail(self) -> bool:
        """Open the Ready to Send expansion, so the larger chart is on screen."""
        self.zone_open[READY_TO_SEND_ZONE] = True
        self.calls.append([ZONE_TOGGLED, READY_TO_SEND_ZONE, True])
        return True

    def _press_full_auto(self) -> list:
        """Turn Send Bucket Full Auto on or off, and release while it is on."""
        self.push.bucket.toggle_full_auto()
        return self.push.release()

    def _press_settings(self) -> bool:
        """Show Level 1, or the scan page, and answer which."""
        open_now = self.push.toggle_settings()
        self.calls.append([SETTINGS_PAGE_TOGGLED, open_now])
        return open_now

    def _press_connect(self) -> Any:
        """Sign the open Level 1A target in, and answer what the venue said."""
        answered = self.push.connect_credentials()
        if answered is None:
            return None
        self.calls.append(
            [
                CREDENTIAL_STORED if answered.ok else CREDENTIAL_REFUSED,
                str(answered.target),
                str(answered.detail),
            ]
        )
        return answered

    def _press_back(self) -> bool:
        """Leave Level 1A for Level 1 without signing in."""
        self.push.close_credentials()
        self.calls.append([CREDENTIAL_PAGE_CLOSED, LEVEL_ONE])
        return True

    def open_credentials(self, target: Any) -> Any:
        """Open one push target's Level 1A page and answer which target draws."""
        name = self.push.open_credentials(target)
        if name is None:
            self.calls.append([CREDENTIAL_PAGE_REFUSED, str(target or "")])
            return None
        self.calls.append([CREDENTIAL_PAGE_OPENED, name])
        return name

    def set_credential_text(self, target: Any, field: Any, typed: Any) -> None:
        """Hold what one credential field carries until Connect reads it."""
        self.push.settings.set_credential_text(target, field, typed)

    def hold_credential(self, target: Any, field: Any) -> bool:
        """Encrypt one finished credential box into the vault, and answer whether it holds it.

        Nothing here carries the value, so the answer says only that a box is
        held and no render or call log can carry a token.
        """
        return self.push.settings.hold_credential(target, field)

    def set_setting(self, key: Any, value: Any) -> Any:
        """Write one ATA-SPM setting and answer what the settings page now holds.

        A key in ``COUNT_SETTINGS`` takes a whole number, and text that is
        not one leaves the setting alone.
        """
        name = str(key)
        if name not in dict(SETTING_ROWS):
            return None
        if name in COUNT_SETTINGS:
            try:
                setattr(self.push.settings, name, int(str(value).strip() or 0))
            except ValueError:
                return getattr(self.push.settings, name)
        else:
            setattr(self.push.settings, name, str(value))
        held = getattr(self.push.settings, name)
        self.calls.append([SETTING_WRITTEN, name, held])
        return held

    def ata_entries(self) -> list:
        """The ATA-SPM zone's entries: one per sector the last run scanned.

        Each entry carries the phase seven outcomes the last check answered.
        """
        outcomes = self.push.follow_up.outcomes
        return self.board.entries(
            lambda scan, pulls: sector_entry(scan, pulls, outcomes)
        )

    def ata_row(self) -> dict:
        """Every value the sector field and the four boxes are drawn from."""
        at = self.zone_at.get(ATA_SPM_MODULE, 0)
        sector = self.board.sector_at(at)
        return {
            "sector_text": self.board.text,
            "sector_class": self.board.asset_class,
            "boxes": self.board.boxes(at),
            "shown": sector_row(sector) if sector is not None else [],
        }

    def connectors_now(self) -> Any:
        """The exchange connectors in reach, or None while none is wired.

        An unwired source and a wired source holding no connector are
        two answers, which is what lets the arbitrage region name which
        of them it is waiting on.
        """
        if not (self.connectors_getter and self.scheduler):
            return None
        try:
            return dict(self.connectors_getter() or {})
        except Exception as exc:  # noqa: BLE001 - optional producer
            logger.debug(CONNECTORS_READ_FAILED_LOG, exc)
            return None

    def left_modules(self) -> list:
        """The three left-side regions, each with the state it can read."""
        return left_module_rows(
            self.ata_report(),
            self.scan_phase,
            len(self.pair_rows),
            self.connectors_now(),
            len(self.board.sectors),
            self.board.note,
            self.scan_counts,
        )

    def right_zones(self) -> list:
        """The three right-side zones, in the order the screen draws them.

        Ready to Send reads ``ata_report``, the ATA-SPM board's own run,
        so a scan that left no post says so rather than reading unwired.
        """
        return right_zone_rows(self.ata_report(), self.push.bucket, self.phantom_bots())

    def zone_entries(self, key: Any) -> list:
        """The entries one zone steps through.

        ATA-SPM steps the sectors the last Scan Now covered, Opposing Trades
        the pairs the scan kept, Ready to Send the posts phase four formatted,
        and Phantom Bot HTF Signals the ``phantom_entries`` of ``phantom_bots``.
        """
        if key == ATA_SPM_MODULE:
            return self.ata_entries()
        if key == OPPOSING_TRADES_MODULE:
            return [pair_entry(one) for one in self.pairs]
        if key == READY_TO_SEND_ZONE:
            return bucket_entries(self.push.bucket)
        if key == PHANTOM_HTF_ZONE:
            return phantom_entries(self.phantom_bots())
        return []

    def step_zone(self, key: Any, by: Any) -> int:
        """Move one zone to its previous or next entry and answer where it is."""
        total = len(self.zone_entries(key))
        moved = step_to(self.zone_at.get(key, 0), total, by)
        self.zone_at[key] = moved
        self.calls.append([ZONE_STEPPED, key, moved])
        return moved

    def toggle_zone(self, key: Any) -> bool:
        """Open or close one zone's expansion and answer whether it is open."""
        open_now = not self.zone_open.get(key, False)
        self.zone_open[key] = open_now
        self.calls.append([ZONE_TOGGLED, key, open_now])
        return open_now

    def zone_views(self) -> list:
        """All six zones as the stepper draws them, left three then right three.

        The ATA-SPM zone carries ``board.progress_text`` as its counter and
        ``board.progress_panel`` as its only content while a scan runs.
        """
        rows = self.left_modules() + self.right_zones()
        return [
            zone_view(
                key,
                title,
                self.zone_entries(key),
                self.zone_at.get(key, 0),
                self.zone_open.get(key, False),
                status,
                self.board.progress_text if key == ATA_SPM_MODULE else "",
                self.board.progress_panel if key == ATA_SPM_MODULE else None,
            )
            for key, title, status in rows
        ]

    def fetch_universe(self) -> Any:
        """The fetch the Refresh button runs, injected or the shipped one."""
        if self.fetcher is not None:
            return self.fetcher
        from ...exchange.market_inspector_fetcher import fetch_htf_universe

        return fetch_htf_universe

    def update_active_symbols(self, bot_statuses: Any) -> None:
        """Take the base assets the fleet trades and redraw the screen."""
        self.active_symbols = active_symbols_from(bot_statuses)
        self.fleet_ids = fleet_ids(bot_statuses)
        self.calls.append([ACTIVE_SYMBOLS_SET, len(self.active_symbols)])
        self.render_signals()

    def set_dismiss_store(self, store: Any) -> None:
        """Give the right pane somewhere to persist its dismissals."""
        pane = self.topologies_pane
        if pane is not None and hasattr(pane, "set_dismiss_store"):
            pane.set_dismiss_store(store)
            self.calls.append([STORE_HANDED])
            return
        self.calls.append([STORE_UNREACHABLE])

    def set_proposal_source(self, getter: Any) -> None:
        """Wire the topology-proposal source into the right pane."""
        pane = self.topologies_pane
        if pane is None:
            self.calls.append([SOURCE_UNREACHABLE])
            return
        if hasattr(pane, "set_proposal_source"):
            pane.set_proposal_source(getter)
            self.calls.append([SOURCE_HANDED])
            return
        self.calls.append([SOURCE_UNREACHABLE])

    def set_adopt_handler(self, handler: Any) -> None:
        """Wire the Adopt handoff from the right pane to the main window."""
        pane = self.topologies_pane
        if pane is None:
            self.calls.append([ADOPT_UNREACHABLE])
            return
        adopt_signal = getattr(pane, self.ADOPT_SIGNAL_NAME, None)
        if adopt_signal is None:
            self.calls.append([ADOPT_UNREACHABLE])
            return
        adopt_signal.connect(
            lambda proposal: handler(stamped_candidate(proposal, self.last_meta))
        )
        self.calls.append([ADOPT_WIRED])

    def set_exchange_source(self, connectors_getter: Any, scheduler: Any) -> None:
        """Wire the exchange data path the Refresh button runs on."""
        self.connectors_getter = connectors_getter
        self.scheduler = scheduler
        self.calls.append([EXCHANGE_SOURCE_SET])

    def start_fetch(self, force: bool = False) -> None:
        """Press Refresh: check the wiring, then hand the fetch to the loop."""
        if self.pending_refresh:
            self.calls.append([FETCH_BLOCKED])
            return
        if not (self.connectors_getter and self.scheduler):
            self.set_status(NOT_WIRED_TEXT)
            self.calls.append([FETCH_UNWIRED])
            return
        reads = sector_reads(ata_spm.CLASS_CRYPTO, self.connectors_now())
        if not reads:
            self.set_status(STATUS_NO_VENUE_TEXT)
            self.calls.append([FETCH_NO_VENUE])
            return
        self.pending_refresh = True
        self.scan_phase = SCAN_RUNNING
        self.set_refresh_enabled(False)
        self.set_status(FETCHING_TEXT)
        logger.info(
            SCAN_STARTED_LOG,
            bool(force),
            len(reads),
            len(self.active_symbols),
        )
        self.emitted.append(
            [
                SCAN_STARTED_TOPIC,
                {
                    "forced": bool(force),
                    "connector_count": len(reads),
                    "active_symbols": len(self.active_symbols),
                },
            ]
        )
        self.calls.append([SCAN_STARTED, bool(force)])
        try:
            self.scheduler(self.fetch_call(reads, force))
        except Exception as exc:
            self.pending_refresh = False
            self.scan_phase = SCAN_FINISHED
            self.set_refresh_enabled(True)
            self.set_status(SCHEDULER_ERROR_FORMAT.format(error=exc))
            self.calls.append([FETCH_SCHEDULER_FAILED, type(exc).__name__])
            return
        self.calls.append([FETCH_SCHEDULED, bool(force)])

    def fetch_call(self, reads: dict, force: bool) -> list:
        """What the screen hands the scheduler."""
        found = [reads, bool(force)]
        self.scheduled.append(found)
        return found

    async def fetch_and_analyze(self, reads: dict, force: bool = False) -> None:
        """Fetch the universe, feed the analyzer and redraw the screen."""
        try:
            result = await self.fetch_universe()(
                reads,
                active_symbols=self.active_symbols,
                progress_cb=self.on_progress,
                force_network=force,
            )
        except Exception as exc:
            logger.exception(FETCH_FAILED_LOG, exc)
            self.last_meta = {
                "source": ERROR_META_SOURCE,
                "age_seconds": ERROR_META_AGE_S,
                "error": str(exc),
                "symbol_count": ERROR_META_COUNT,
            }
            self.pending_refresh = False
            self.scan_phase = SCAN_FINISHED
            self.set_refresh_enabled(True)
            self.calls.append([FETCH_FAILED, type(exc).__name__])
            self.finish_scan_record(NO_DURATION_S, error=str(exc))
            self.render_signals()
            return
        self.last_meta = dict(result.meta or {})
        self.calls.append([FETCH_ANSWERED])
        try:
            self.inspector().scan_universe(
                result.candles_by_symbol_by_tf,
                self.active_symbols,
                result.closes_by_symbol,
            )
            self.calls.append([SCAN_DONE])
        except Exception as exc:
            logger.exception(SCAN_FAILED_LOG, exc)
            self.set_status(analyzer_error_text(exc))
            self.calls.append([SCAN_FAILED, type(exc).__name__])
        self.pending_refresh = False
        self.scan_phase = SCAN_FINISHED
        self.set_refresh_enabled(True)
        self.finish_scan_record(NO_DURATION_S)
        self.render_signals()

    def finish_scan_record(self, duration_s: float, error: str = "") -> str:
        """The record a finished scan leaves, as one log line.

        Counts come off the analyzer the screen reads, so the record
        carries what the scan produced rather than what it asked for.
        Appends the emission to ``emitted`` in place of a bus.
        """
        signal_count = 0
        pair_count = 0
        try:
            inspector = self.inspector()
            signal_count = len(inspector.last_signals or [])
            pair_count = len(inspector.last_pairs or [])
        except Exception as exc:
            logger.debug(COUNT_READ_FAILED_LOG, exc)
        meta = self.last_meta or {}
        market_count = int(meta.get("symbol_count", 0) or 0)
        source = str(meta.get("source", UNKNOWN_SOURCE))
        suffix = SCAN_ERROR_SUFFIX.format(error=error) if error else ""
        logger.info(
            SCAN_FINISHED_LOG,
            market_count,
            signal_count,
            pair_count,
            duration_s,
            source,
            suffix,
        )
        line = SCAN_FINISHED_LOG % (
            market_count,
            signal_count,
            pair_count,
            duration_s,
            source,
            suffix,
        )
        self.emitted.append(
            [
                SCAN_FINISHED_TOPIC,
                {
                    "market_count": market_count,
                    "duration_s": round(float(duration_s), 3),
                    "signal_count": signal_count,
                    "pair_count": pair_count,
                    "source": source,
                    "error": error,
                },
            ]
        )
        self.calls.append([SCAN_RECORDED, market_count])
        return line

    def on_progress(self, message: str) -> None:
        """Write one progress line into the status label."""
        self.set_status(message)
        self.calls.append([PROGRESS_WRITTEN])

    def status_line(self) -> str:
        """The status line for the fetch report the screen last took."""
        return status_text(self.last_meta)

    def render_signals(self) -> None:
        """Rewrite the status line and the pair rows from the last scan."""
        try:
            inspector = self.inspector()
        except Exception:
            self.set_status(ANALYZER_UNAVAILABLE_TEXT)
            self.calls.append([ANALYZER_UNREACHABLE])
            return
        self.set_status(self.status_line())
        self.calls.append([STATUS_WRITTEN])
        self.scan_counts = scan_counts(
            inspector.last_signals, getattr(inspector, "last_tested", [])
        )
        self.fill_pair_rows(inspector.last_pairs)


class PerBotViewModel:
    """The per-bot Market Inspector screen, as one ordered element list.

    ``order`` holds one entry per element the shipped builder adds, in
    the order it adds them. A group carries its own children.
    """

    def __init__(self, bot: Any = None, inspector_source: Any = None) -> None:
        self.bot = bot
        self.inspector_source = inspector_source
        self.asset = NO_ASSET
        self.spacing_px = PER_BOT_SPACING_PX
        self.order: list = []
        self.marks: list = []

    def mark(self, lead: str, strong: str, breaks: int, tail: str) -> None:
        """Record one label's pieces beside the marked-up text they build."""
        self.marks.append(
            [marked_text(lead, strong, breaks, tail), lead, strong, breaks, tail]
        )

    def inspector(self) -> Any:
        """The analyzer this screen reads, injected or process-wide."""
        if self.inspector_source is not None:
            return self.inspector_source
        from ...trading.market_inspector import get_shared_inspector

        return get_shared_inspector()

    def build(self) -> list:
        """Fill ``order`` with every element the per-bot screen carries."""
        self.order = []
        self.marks = []
        try:
            inspector = self.inspector()
        except Exception:
            self.order.append(
                [LABEL_ELEMENT, PER_BOT_UNAVAILABLE_TEXT, NO_STYLE, NO_WORD_WRAP]
            )
            self.order.append([STRETCH_ELEMENT])
            return self.order
        self.asset = asset_of(self.bot)
        signals = inspector.last_signals
        if not signals:
            self.order.append(
                [LABEL_ELEMENT, NO_SCAN_TEXT, NO_SCAN_STYLE, NO_SCAN_WORD_WRAP]
            )
            self.mark(NO_PIECE, NO_SCAN_HEADLINE, NO_SCAN_BREAKS, NO_SCAN_BODY)
            self.order.append([STRETCH_ELEMENT])
            return self.order
        own = inspector.get_signal(self.asset)
        self.order.append(
            [
                GROUP_ELEMENT,
                OWN_CARD_TITLE_FORMAT.format(asset=self.asset or UNKNOWN_ASSET_MARK),
                self.own_card_rows(own),
            ]
        )
        higher = [
            found
            for found in signals
            if found.score > (own.score if own else NO_SCORE)
            and found.symbol != self.asset
        ][:HIGHER_LIMIT]
        if higher:
            self.order.append(
                [GROUP_ELEMENT, HIGHER_GROUP_TITLE, self.higher_rows(higher)]
            )
        related = [
            pair
            for pair in inspector.last_pairs
            if pair.long_side.symbol == self.asset
            or pair.short_side.symbol == self.asset
        ]
        if related:
            self.order.append(
                [GROUP_ELEMENT, PER_BOT_PAIRS_GROUP_TITLE, self.pair_lines(related)]
            )
        self.order.append([STRETCH_ELEMENT])
        return self.order

    def own_card_rows(self, own: Any) -> list:
        """The lines inside the bot's own asset card."""
        if own is None:
            return [
                [
                    LABEL_ELEMENT,
                    NO_SIGNAL_FORMAT.format(asset=self.asset or THIS_ASSET_TEXT),
                    NO_STYLE,
                    NO_WORD_WRAP,
                ]
            ]
        tail = SIGNAL_LINE_TAIL_FORMAT.format(
            score=own.score, direction=own.direction or NO_DIRECTION_MARK
        )
        self.mark(SIGNAL_LINE_LEAD, own.signal, NO_BREAKS, tail)
        found = [
            [
                LABEL_ELEMENT,
                SIGNAL_LINE_FORMAT.format(
                    signal=own.signal,
                    score=own.score,
                    direction=own.direction or NO_DIRECTION_MARK,
                ),
                SIGNAL_LINE_STYLE_FORMAT.format(color=signal_color(own.signal)),
                NO_WORD_WRAP,
            ]
        ]
        for key in TIMEFRAME_KEYS:
            found.append(
                [
                    LABEL_ELEMENT,
                    TIMEFRAME_LINE_FORMAT.format(
                        key=key, reading=timeframe_text(own.per_tf.get(key))
                    ),
                    NO_STYLE,
                    NO_WORD_WRAP,
                ]
            )
        return found

    def higher_rows(self, higher: list) -> list:
        """The lines inside the higher-scoring markets card."""
        return [
            [
                LABEL_ELEMENT,
                HIGHER_ROW_FORMAT.format(
                    symbol=found.symbol, signal=found.signal, score=found.score
                )
                + (
                    HIGHER_ROW_ACTIVE_SUFFIX
                    if found.is_active
                    else HIGHER_ROW_QUIET_SUFFIX
                ),
                HIGHER_ROW_STYLE_FORMAT.format(color=signal_color(found.signal)),
                NO_WORD_WRAP,
            ]
            for found in higher
        ]

    def pair_lines(self, related: list) -> list:
        """The lines inside the opposing-pairs card."""
        return [
            [
                LABEL_ELEMENT,
                PER_BOT_PAIR_FORMAT.format(
                    long_symbol=pair.long_side.symbol,
                    short_symbol=pair.short_side.symbol,
                    correlation=pair.correlation_30d,
                ),
                NO_STYLE,
                NO_WORD_WRAP,
            ]
            for pair in related
        ]


def build_per_bot_model(
    bot: Any = None, inspector_source: Any = None
) -> PerBotViewModel:
    """One per-bot screen, built from one bot and one analyzer."""
    model = PerBotViewModel(bot, inspector_source)
    model.build()
    return model


def build_model(
    bot_statuses: Optional[list] = None, **wiring
) -> MarketInspectorScreenModel:
    """One Market Inspector screen, driven from one fleet list."""
    model = MarketInspectorScreenModel(**wiring)
    if bot_statuses is not None:
        model.update_active_symbols(bot_statuses)
    return model


class SymbolOnlyBot:
    """One bot as the per-bot screen reads it: a config naming a symbol.

    The renderer reaches this surface over the bridge, where a running
    bot cannot travel, so the request names the symbol and this stands
    in for the bot ``build_per_bot_model`` reads the base asset from.
    """

    class Config:
        """The one config field ``asset_of`` reads."""

        def __init__(self, symbol: str) -> None:
            self.symbol = symbol

    def __init__(self, symbol: str) -> None:
        self.config = self.Config(symbol)


def per_bot_view(model: PerBotViewModel) -> dict:
    """One per-bot screen as the compared snapshot reads it."""
    return {
        "asset": model.asset,
        "spacing_px": model.spacing_px,
        "margins_px": list(PER_BOT_MARGINS_PX),
        "order": model.order,
        "marks": [list(one) for one in model.marks],
    }


def empty_per_bot_view() -> dict:
    """The per-bot screen a request naming no bot publishes."""
    return per_bot_view(PerBotViewModel())


def connector_states(connectors: Any) -> list:
    """One ``[name, connected]`` pair per connector in ``connectors``.

    The name is the connector's own ``exchange_id`` where it answers one
    and the key it is filed under otherwise, and the state is its
    ``is_connected``.
    """
    found = []
    for key, connector in dict(connectors or {}).items():
        try:
            named = str(getattr(connector, "exchange_id", "") or key)
        except Exception:
            named = str(key)
        try:
            connected = bool(getattr(connector, "is_connected", False))
        except Exception:
            connected = False
        found.append([named, connected])
    found.sort()
    return found


def scheduled_fetch(found: Any) -> list:
    """One entry of ``MarketInspectorScreenModel.scheduled`` as published values.

    ``connector_states`` stands in for the live connector dictionary
    ``fetch_call`` holds, and every flag beside it publishes as a bool.
    """
    entry = list(found or [])
    if not entry:
        return []
    return [connector_states(entry[0])] + [bool(one) for one in entry[1:]]


def build_view_model(
    model: MarketInspectorScreenModel, per_bot: Optional[dict] = None
) -> dict:
    """Return the whole surface state as one serialisable dict."""
    return {
        "method": METHOD,
        "accessible_name": model.accessible_name,
        "style_sheet": model.style_sheet,
        "skin": dict(SKIN),
        "refresh_label": REFRESH_LABEL,
        "refresh_tooltip": REFRESH_TOOLTIP,
        "refresh_enabled": model.refresh_enabled,
        "status_text": model.status_label_text,
        "status_initial_text": STATUS_INITIAL_TEXT,
        "status_style": STATUS_STYLE,
        "left_modules": [list(one) for one in model.left_modules()],
        "right_zones": [list(one) for one in model.right_zones()],
        "zones": [dict(one) for one in model.zone_views()],
        "stepper": stepper_skin(),
        "ata_spm": ata_spm_skin(model),
        "bucket": bucket_skin(model.push, model.board.lit_classes()),
        "right_zone_keys": list(RIGHT_ZONE_KEYS),
        "right_zone_titles": list(RIGHT_ZONE_TITLES),
        "left_module_keys": list(LEFT_MODULE_KEYS),
        "left_module_titles": list(LEFT_MODULE_TITLES),
        "left_module_shares": list(LEFT_MODULE_SHARES),
        "module_frame_px": MODULE_FRAME_PX,
        "module_margins_px": list(MODULE_MARGINS_PX),
        "module_title_padding_px": list(MODULE_TITLE_PADDING_PX),
        "button_padding_px": list(BUTTON_PADDING_PX),
        "button_font_weight": BUTTON_FONT_WEIGHT,
        "splitter_orientation": SPLITTER_ORIENTATION,
        "splitter_stretch": list(SPLITTER_STRETCH),
        "splitter_sizes_px": list(SPLITTER_SIZES_PX),
        "splitter_handle_px": SPLITTER_HANDLE_PX,
        "splitter_panes": SPLITTER_PANES,
        "outer_margins_px": list(OUTER_MARGINS_PX),
        "outer_spacing_px": OUTER_SPACING_PX,
        "left_margins_px": list(LEFT_MARGINS_PX),
        "left_spacing_px": LEFT_SPACING_PX,
        "per_bot_spacing_px": PER_BOT_SPACING_PX,
        "per_bot_margins_px": list(PER_BOT_MARGINS_PX),
        "group_margins_px": list(GROUP_MARGINS_PX),
        "group_spacing_px": GROUP_SPACING_PX,
        "per_bot_view": empty_per_bot_view() if per_bot is None else per_bot,
        "active_symbols": sorted(model.active_symbols),
        "last_meta": dict(model.last_meta),
        "pending_refresh": model.pending_refresh,
        "exchange_source_wired": bool(model.connectors_getter and model.scheduler),
        "scheduled": [scheduled_fetch(found) for found in model.scheduled],
        "colors": {
            "entry_long_high": COLOR_ENTRY_LONG_HIGH,
            "entry_long": COLOR_ENTRY_LONG,
            "entry_short_high": COLOR_ENTRY_SHORT_HIGH,
            "entry_short": COLOR_ENTRY_SHORT,
            "watchlist": COLOR_WATCHLIST,
            "other": COLOR_OTHER,
            "active": COLOR_ACTIVE,
            "correlation": COLOR_CORRELATION,
            "method": COLOR_METHOD,
            "none": NO_COLOR,
        },
        "signal_names": {
            "entry_long_high": SIGNAL_ENTRY_LONG_HIGH,
            "entry_long": SIGNAL_ENTRY_LONG,
            "entry_short_high": SIGNAL_ENTRY_SHORT_HIGH,
            "entry_short": SIGNAL_ENTRY_SHORT,
            "watchlist": SIGNAL_WATCHLIST,
        },
        "timeframe": {
            "keys": list(TIMEFRAME_KEYS),
            "format": TIMEFRAME_FORMAT,
            "empty": EMPTY_TIMEFRAME,
            "tag_upper": TAG_UPPER,
            "tag_lower": TAG_LOWER,
            "tag_middle": TAG_MIDDLE,
            "tight_suffix": TIGHT_SUFFIX,
            "no_tight_suffix": NO_TIGHT_SUFFIX,
            "line_format": TIMEFRAME_LINE_FORMAT,
        },
        "cells": {
            "active_yes": ACTIVE_YES,
            "active_no": ACTIVE_NO,
            "score_format": SCORE_FORMAT,
            "correlation_format": CORRELATION_FORMAT,
            "pair_side_format": PAIR_SIDE_FORMAT,
            "pair_score_format": PAIR_SCORE_FORMAT,
        },
        "age": {
            "minute_s": MINUTE_S,
            "hour_s": HOUR_S,
            "day_s": DAY_S,
            "no_age_s": NO_AGE_S,
            "seconds_format": AGE_SECONDS_FORMAT,
            "minutes_format": AGE_MINUTES_FORMAT,
            "hours_format": AGE_HOURS_FORMAT,
            "hours_minutes_format": AGE_HOURS_MINUTES_FORMAT,
            "days_format": AGE_DAYS_FORMAT,
        },
        "sources": {
            "exchange": SOURCE_EXCHANGE,
            "no_venue": SOURCE_NO_VENUE,
            "cache": SOURCE_CACHE,
            "error": SOURCE_ERROR,
            "network_partial": SOURCE_NETWORK_PARTIAL,
            "unknown": SOURCE_UNKNOWN,
        },
        "status_formats": {
            "live": STATUS_VENUE_FORMAT,
            "no_venue": STATUS_NO_VENUE_TEXT,
            "cache": STATUS_CACHE_FORMAT,
            "cache_fallback": STATUS_CACHE_FALLBACK_FORMAT,
            "error": STATUS_ERROR_FORMAT,
            "partial": STATUS_PARTIAL_FORMAT,
            "unknown_error": UNKNOWN_ERROR_TEXT,
            "no_candles": NO_CANDLES_TEXT,
        },
        "fetch_texts": {
            "not_wired": NOT_WIRED_TEXT,
            "no_venue": STATUS_NO_VENUE_TEXT,
            "fetching": FETCHING_TEXT,
            "scheduler_error": SCHEDULER_ERROR_FORMAT,
            "analyzer_error": ANALYZER_ERROR_FORMAT,
            "analyzer_missing_package": ANALYZER_MISSING_PACKAGE_FORMAT,
            "analyzer_unavailable": ANALYZER_UNAVAILABLE_TEXT,
        },
        "logs": {
            "fetch_failed": FETCH_FAILED_LOG,
            "scan_failed": SCAN_FAILED_LOG,
            "topologies_missing": TOPOLOGIES_MISSING_LOG,
            "ata_run_failed": ATA_RUN_FAILED_LOG,
            "connectors_read_failed": CONNECTORS_READ_FAILED_LOG,
            "scan_started": SCAN_STARTED_LOG,
            "scan_finished": SCAN_FINISHED_LOG,
            "count_read_failed": COUNT_READ_FAILED_LOG,
        },
        "scan": {
            "phases": list(SCAN_PHASES),
            "not_asked": SCAN_NOT_ASKED,
            "running": SCAN_RUNNING,
            "finished": SCAN_FINISHED,
            "started_topic": SCAN_STARTED_TOPIC,
            "finished_topic": SCAN_FINISHED_TOPIC,
            "signals_noun": SIGNALS_NOUN,
            "pairs_noun": PAIRS_NOUN,
            "scanning_format": SCANNING_FORMAT,
            "empty_format": SCAN_EMPTY_FORMAT,
            "no_scan_format": NO_SCAN_FORMAT,
            "error_suffix": SCAN_ERROR_SUFFIX,
            "unknown_source": UNKNOWN_SOURCE,
            "no_duration_s": NO_DURATION_S,
        },
        "emitted": [list(one) for one in model.emitted],
        "error_meta": {
            "source": ERROR_META_SOURCE,
            "age_seconds": ERROR_META_AGE_S,
            "symbol_count": ERROR_META_COUNT,
        },
        "per_bot": {
            "unavailable": PER_BOT_UNAVAILABLE_TEXT,
            "no_scan_text": NO_SCAN_TEXT,
            "no_scan_style": NO_SCAN_STYLE,
            "no_scan_word_wrap": NO_SCAN_WORD_WRAP,
            "own_card_title_format": OWN_CARD_TITLE_FORMAT,
            "unknown_asset_mark": UNKNOWN_ASSET_MARK,
            "this_asset_text": THIS_ASSET_TEXT,
            "no_signal_format": NO_SIGNAL_FORMAT,
            "no_scan_headline": NO_SCAN_HEADLINE,
            "no_scan_breaks": NO_SCAN_BREAKS,
            "no_scan_body": NO_SCAN_BODY,
            "signal_line_format": SIGNAL_LINE_FORMAT,
            "signal_line_lead": SIGNAL_LINE_LEAD,
            "signal_line_mark": SIGNAL_LINE_MARK,
            "signal_line_tail_format": SIGNAL_LINE_TAIL_FORMAT,
            "signal_line_style_format": SIGNAL_LINE_STYLE_FORMAT,
            "no_direction_mark": NO_DIRECTION_MARK,
            "higher_group_title": HIGHER_GROUP_TITLE,
            "higher_limit": HIGHER_LIMIT,
            "no_score": NO_SCORE,
            "higher_row_format": HIGHER_ROW_FORMAT,
            "higher_row_active_suffix": HIGHER_ROW_ACTIVE_SUFFIX,
            "higher_row_quiet_suffix": HIGHER_ROW_QUIET_SUFFIX,
            "higher_row_style_format": HIGHER_ROW_STYLE_FORMAT,
            "pairs_group_title": PER_BOT_PAIRS_GROUP_TITLE,
            "pair_format": PER_BOT_PAIR_FORMAT,
        },
        "elements": {
            "label": LABEL_ELEMENT,
            "group": GROUP_ELEMENT,
            "stretch": STRETCH_ELEMENT,
            "no_style": NO_STYLE,
            "no_word_wrap": NO_WORD_WRAP,
        },
        "marks": {
            "strong_open": STRONG_OPEN,
            "strong_close": STRONG_CLOSE,
            "break_tag": BREAK_TAG,
            "strong_weight": STRONG_WEIGHT,
            "no_breaks": NO_BREAKS,
            "no_piece": NO_PIECE,
        },
        "symbols": {
            "separator": SYMBOL_SEPARATOR,
            "no_symbol": NO_SYMBOL,
            "no_asset": NO_ASSET,
        },
        "adopt_signal_name": MarketInspectorScreenModel.ADOPT_SIGNAL_NAME,
        "timers": dict(TIMERS),
        "timer_delays_ms": list(TIMER_DELAYS_MS),
        "bus_topics": list(BUS_TOPICS),
        "actions": dict(ACTIONS),
        "call_names": list(CALL_NAMES),
        "logger_name": LOGGER_NAME,
        "calls": [list(call) for call in model.calls],
    }


PANE_MODEL: Optional[MarketInspectorScreenModel] = None


def pane_model() -> MarketInspectorScreenModel:
    """The one screen the bridge keeps between calls.

    Built on the first request, never at import: building one and
    drawing it reaches the process-wide analyzer, which the accessor
    creates the first time anything asks for it.
    """
    global PANE_MODEL
    if PANE_MODEL is None:
        PANE_MODEL = MarketInspectorScreenModel()
    return PANE_MODEL


def view_model(params: dict) -> dict:
    """Bridge handler for ``market_inspector.state``: each request parameter
    reaches ``pane_model``, ``reset`` and ``PHANTOM_LOOKUP_PARAM`` first.

    ``reset`` is what a fresh paint sends, and a request naming no
    ``bot_symbol`` publishes an empty per-bot view.
    """
    global PANE_MODEL
    if params.get("reset", False):
        PANE_MODEL = MarketInspectorScreenModel()
    model = pane_model()
    lookup = params.get(PHANTOM_LOOKUP_PARAM)
    if lookup is not None and lookup != model.phantom_lookup:
        model.set_phantom_source(lookup)
    if params.get("proposals") is not None:
        model.topologies_pane = TopologyPaneModel(params["proposals"])
    if params.get("meta") is not None:
        model.last_meta = dict(params["meta"])
    if params.get("bot_statuses") is not None:
        model.update_active_symbols(params["bot_statuses"])
    if params.get("sector_text") is not None:
        model.set_sector_text(params["sector_text"])
    if params.get("toggle"):
        pressed = list(params["toggle"])
        model.press_toggle(pressed[0], pressed[1] if len(pressed) > 1 else "")
    if params.get("toggle_timeframe"):
        model.toggle_timeframe(params["toggle_timeframe"])
    if params.get("scan_now", False):
        model.scan_now()
    if params.get("scan_all", False):
        model.scan_all()
    if params.get("push_action"):
        model.push_action(params["push_action"])
    if params.get("credential_text"):
        typed = list(params["credential_text"])
        model.set_credential_text(typed[0], typed[1], typed[2])
    if params.get("credential_held"):
        finished = list(params["credential_held"])
        model.hold_credential(finished[0], finished[1])
    if params.get("open_credentials"):
        model.open_credentials(params["open_credentials"])
    if params.get("set_setting"):
        asked = list(params["set_setting"])
        model.set_setting(asked[0], asked[1])
    if params.get("step_zone"):
        model.step_zone(params["step_zone"], params.get("step", 1))
    if params.get("toggle_zone"):
        model.toggle_zone(params["toggle_zone"])
    if params.get("render", False):
        model.render_signals()
    if params.get("refresh", False):
        model.start_fetch(force=params.get("force", False))
    symbol = params.get("bot_symbol")
    if symbol is None:
        return build_view_model(model)
    per_bot = build_per_bot_model(SymbolOnlyBot(symbol), model.inspector_source)
    return build_view_model(model, per_bot_view(per_bot))


def live_view_model(params: dict, live: Any) -> dict:
    """Build the Market Inspector view model from the running fleet.

    ``live.bot_manager.list_bots`` names the bots ``update_active_symbols``
    reads the active markets from. ``view_model`` answers while no manager
    is bound, and a request naming its own ``bot_statuses`` keeps them.
    """
    manager = getattr(live, "bot_manager", None)
    asked = dict(params or {})
    if manager is not None and hasattr(manager, "list_bots"):
        if asked.get("bot_statuses") is None:
            asked["bot_statuses"] = list(manager.list_bots())
    lookup = getattr(manager, "get_bot", None)
    if lookup is not None:
        asked[PHANTOM_LOOKUP_PARAM] = lookup
    return view_model(asked)


def bind_live(live: Any) -> Any:
    """Return a ``market_inspector.state`` handler reading ``live``.

    ``src.core.desktop_bridge.build_registry`` calls this when the running
    program serves the bridge, and the handler defers to ``live_view_model``.
    """

    def handler(params: dict) -> dict:
        return live_view_model(params or {}, live)

    return handler
