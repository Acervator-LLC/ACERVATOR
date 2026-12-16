"""venue_tree_surface.py -- the Exchanges window without Qt: its columns, its rows and the text of each cell.

``build_view_model`` turns the ``VenueTree`` one ``get_aggregate_stats`` answer publishes into the rows both builds draw.
``timer_texts`` answers each row's TRADING TIMER cell at each second.
"""

from __future__ import annotations

import time
from datetime import datetime, timezone
from decimal import ROUND_FLOOR, Decimal
from typing import Any, Optional, Sequence

from ...core.privacy_mask_registry import mask_or
from ...trading.container.aggregation import (
    CASH_BY_EXCHANGE_KEY,
    CYCLE_LENGTHS_KEY,
    VENUE_TREE_KEY,
    VenueTree,
    figure_sums,
)
from ...trading.container.config import UNREADABLE_TOTALS_KEY
from ...trading.market_cycles import mean_cycle_s
from .. import design_system as ds
from . import header_strip_surface as header
from .fold_tranches_tab_surface import (
    MINIMUM_SECTION_PX,
    TRANCHE_ROW_BORDER_PX,
    TRANCHE_ROW_HEIGHT_PX,
    TRANCHE_TABLE_VISIBLE_ROWS,
)
from .main_window_surface import api_load_colour, api_load_text
from .trading_tab_surface import exchange_display_name

WINDOW_TITLE = "Exchanges (Live)"
ACCESSIBLE_NAME = "Exchanges window"

#: The window opens tall enough for the column header and this many venue rows.
VISIBLE_VENUES = 10

#: A caption longer than this many characters draws on two lines.
CAPTION_LINE_CHARS = 10

NAME_KEY = "name"
API_KEY = "api_load"
FUNDS_KEY = "funds"
NAME_CAPTION = "EXCHANGE / BOT"
API_CAPTION = "API LOAD"
FUNDS_CAPTION = "FUNDS"
NAME_TOOLTIP = "Each exchange, then each of its bots, then Other orders: the orders no bot there holds."
API_TOOLTIP = "The status bar's API figures for this exchange, last minute: worker calls, share held, slowest answer, refused calls."
FUNDS_TOOLTIP = "This exchange's cash, available plus held, as SPENDABLE adds it."
EXCHANGES_TOOLTIP = "1 on each exchange the EXCHANGES figure counts: the exchange tabs of the active class."

#: The ``COUNTER_CARDS`` key whose column reads 1 on each venue ``build_view_model`` seats.
EXCHANGES_KEY = "exchanges"

#: The field the ``FUNDS_KEY`` cells mask under, SPENDABLE's.
FUNDS_FIELD_ID = "kpi.spendable"

#: The fields a bot's name masks under: the bot list's bot id and symbol.
LABEL_FIELD_IDS = ("bot_table.bot_id", "bot_table.symbol")

#: The field an order line masks under, the Trades segment's.
ORDERS_FIELD_ID = "counter.trades"

OTHER_LABEL = "Other orders"

VENUE_ROW = "venue"
POSITION_ROW = "position"
OTHER_ROW = "other"
ORDERS_ROW = "orders"

ORDER_COLUMNS = ("TIME (UTC)", "SIDE", "SIZE", "PRICE", "FEE", "FILLS")
ORDER_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
UNITS_FORMAT = ",.8f"
FEE_FORMAT = ",.6f"
NO_ORDERS_TEXT = f"No executed order since {header.YEAR_START_WORDS}."

#: The Fold Tranche table's look, which every row of the window takes.
STYLE = {
    "row_ground": ds.FOLD_TRANCHE_SURFACE,
    "row_text": ds.TEXT_HIGH,
    "row_border": ds.FOLD_TRANCHE_BORDER,
    "border_px": TRANCHE_ROW_BORDER_PX,
    "row_height_px": TRANCHE_ROW_HEIGHT_PX,
    "minimum_section_px": MINIMUM_SECTION_PX,
    "visible_order_rows": TRANCHE_TABLE_VISIBLE_ROWS,
    "visible_venues": VISIBLE_VENUES,
    "empty_text": ds.CARD_METRIC_LABEL,
}


def counter_cards() -> tuple:
    """Each ``header.COUNTER_CARDS`` entry in ``header.COUNTER_SEGMENTS`` order, the order the panel draws them."""
    cards = {card["key"]: card for card in header.COUNTER_CARDS}
    return tuple(
        cards[key] for segment in header.COUNTER_SEGMENTS for key in segment["lines"]
    )


def caption_lines(caption: Any) -> str:
    """``caption`` broken onto two lines at the space leaving the shortest longer line, where it runs past ``CAPTION_LINE_CHARS``."""
    text = str(caption)
    spaces = [at for at, char in enumerate(text) if char == " "]
    if len(text) <= CAPTION_LINE_CHARS or not spaces:
        return text
    at = min(spaces, key=lambda one: (max(one, len(text) - one - 1), -one))
    return text[:at] + "\n" + text[at + 1 :]


def column_tooltip(card: dict) -> str:
    """The column header's mouse-over for one ``counter_cards`` entry."""
    if card["key"] == EXCHANGES_KEY:
        return EXCHANGES_TOOLTIP
    if card["key"] == "errors":
        return header.ERRORS_TOOLTIP
    return str(card["tooltip"])


def columns() -> list:
    """The window's columns, left to right: ``NAME_KEY``, each ``counter_cards`` entry, ``API_KEY`` and ``FUNDS_KEY``."""
    found = [
        {
            "key": NAME_KEY,
            "caption": caption_lines(NAME_CAPTION),
            "tooltip": NAME_TOOLTIP,
        }
    ]
    found += [
        {
            "key": card["key"],
            "caption": caption_lines(card["label"]),
            "tooltip": column_tooltip(card),
        }
        for card in counter_cards()
    ]
    found += [
        {"key": API_KEY, "caption": caption_lines(API_CAPTION), "tooltip": API_TOOLTIP},
        {
            "key": FUNDS_KEY,
            "caption": caption_lines(FUNDS_CAPTION),
            "tooltip": FUNDS_TOOLTIP,
        },
    ]
    return found


def drawn_cents(amount: Any) -> Optional[int]:
    """The whole cents ``header.money_text`` draws for ``amount``, or None for a figure ``header.money_amount`` refuses."""
    held = header.money_amount(amount)
    if held is None:
        return None
    return int(Decimal(format(held, ".2f")).scaleb(2))


def cent_shares(total_cents: int, amounts: Sequence[float]) -> list:
    """``amounts`` in whole cents adding up to ``total_cents``: each part's floor, then a cent at a time to the parts with the most of a cent left.

    Where the floors pass ``total_cents``, a cent at a time comes off the parts with the least of a cent left.
    """
    exact = [Decimal(str(amount)).scaleb(2) for amount in amounts]
    shares = [int(one.to_integral_value(rounding=ROUND_FLOOR)) for one in exact]
    if not shares:
        return shares
    order = sorted(
        range(len(shares)), key=lambda at: exact[at] - shares[at], reverse=True
    )
    left = int(total_cents) - sum(shares)
    step = 1 if left > 0 else -1
    if step < 0:
        order.reverse()
    for turn in range(abs(left)):
        shares[order[turn % len(order)]] += step
    return shares


def readable(figures: dict, key: str) -> Any:
    """``figures[key]``, or None where ``figures`` names ``key`` under ``UNREADABLE_TOTALS_KEY``."""
    if key in set(figures.get(UNREADABLE_TOTALS_KEY) or ()):
        return None
    return figures.get(key)


def money_values(parent: Any, children: Sequence[Any]) -> list:
    """Each of ``children`` as the dollars it draws: ``cent_shares`` of ``parent``'s ``drawn_cents``, or each as it stands where one figure is unreadable."""
    total = drawn_cents(parent)
    held = [header.money_amount(one) for one in children]
    if total is None or None in held:
        return list(children)
    return [cents / 100 for cents in cent_shares(total, held)]


def cell_text(card: dict, figures: dict, now_s: Any, money: Any = None) -> str:
    """``card``'s text for one row's ``figures`` by ``header.card_text``, through ``mask_or``; ``money`` stands for a money card's drawn dollars."""
    key = card["source_key"]
    raw = readable(figures, key)
    if key == CYCLE_LENGTHS_KEY:
        raw = mean_cycle_s((raw or {}).values())
    elif card["format"] == header.MONEY_FORMAT and money is not None:
        raw = money
    return mask_or(header.card_text(card, raw, now_s), card["field_id"])


def tree_of(stats: Any) -> VenueTree:
    """The ``VenueTree`` ``stats`` publishes under ``VENUE_TREE_KEY``, or an empty one."""
    data = stats if isinstance(stats, dict) else {}
    held = data.get(VENUE_TREE_KEY)
    if isinstance(held, VenueTree):
        return held
    return VenueTree((), (), (0.0, 0.0), (False, False))


def venue_list(listed: Sequence, tree: VenueTree) -> list:
    """``listed`` (id, name, seated) entries, then each venue a ``tree`` row names that ``listed`` lacks, unseated, by ``exchange_display_name``."""
    found = [(str(eid), str(name), bool(seated)) for eid, name, seated in listed]
    known = {one[0] for one in found}
    for part in tree.positions + tree.others:
        if part.venue not in known:
            known.add(part.venue)
            name = exchange_display_name({"exchange_id": part.venue})
            found.append((part.venue, name, False))
    return found


def opened_at_start(stats: Any, listed: Sequence) -> set:
    """The row ids open when the window first draws: a lone venue's, else none."""
    venues = venue_list(listed, tree_of(stats))
    return {f"{VENUE_ROW}:{venues[0][0]}"} if len(venues) == 1 else set()


def bot_name(label: str) -> str:
    """``label`` through ``mask_or`` under each of ``LABEL_FIELD_IDS``."""
    text = str(label)
    for field_id in LABEL_FIELD_IDS:
        text = mask_or(text, field_id)
    return text


def order_cells(line: Any) -> list:
    """One ``OrderLine``'s cells: its last fill's UTC time, side, units, average price, fees by currency and fills, each through ``mask_or``."""
    stamp = datetime.fromtimestamp(line.stamps[-1], tz=timezone.utc)
    fees = [
        f"{amount:{FEE_FORMAT}} {currency}".strip()
        for currency, amount in line.fees
        if amount > 0
    ]
    cells = [
        stamp.strftime(ORDER_TIME_FORMAT),
        str(line.side),
        format(line.units, UNITS_FORMAT),
        header.MONEY_PREFIX + format(line.price, UNITS_FORMAT),
        "; ".join(fees) or header.EMPTY_TEXT,
        str(len(line.stamps)),
    ]
    return [mask_or(text, ORDERS_FIELD_ID) for text in cells]


def orders_row(parent: str, depth: int, lines: Sequence) -> dict:
    """The row under the open row ``parent`` listing ``lines``, or ``NO_ORDERS_TEXT`` with none."""
    return {
        "id": f"{ORDERS_ROW}:{parent}",
        "kind": ORDERS_ROW,
        "parent": parent,
        "depth": depth,
        "orders": {
            "columns": list(ORDER_COLUMNS),
            "rows": [order_cells(line) for line in lines],
            "empty": "" if lines else NO_ORDERS_TEXT,
        },
    }


def funds_text(venue_id: str, stats: dict) -> str:
    """``header.exchange_cash_text`` of the cash ``stats`` publishes for ``venue_id``, the cell SPENDABLE's mouse-over line reads, or the masked dash where it holds none."""
    cash = header.aggregate_amount(stats, CASH_BY_EXCHANGE_KEY)
    held = cash if isinstance(cash, dict) else {}
    if venue_id not in held:
        return mask_or(header.EMPTY_TEXT, FUNDS_FIELD_ID)
    return header.exchange_cash_text(held[venue_id])


def venue_cells(
    venue: tuple,
    figures: dict,
    money: dict,
    reading: Any,
    safety_pct: Any,
    stats: dict,
    now_s: Any,
) -> list:
    """One venue row's cells: its name, each ``counter_cards`` figure, its ``api_load_text`` and its ``funds_text``."""
    eid, name, seated = venue
    cells = [{"text": name}]
    for card in counter_cards():
        if card["key"] == EXCHANGES_KEY:
            text = mask_or(header.count_text(int(seated)), card["field_id"])
        else:
            text = cell_text(card, figures, now_s, money.get(card["source_key"]))
        cells.append({"text": text})
    if reading is None:
        cells.append({"text": header.EMPTY_TEXT})
    else:
        cells.append(
            {
                "text": api_load_text(reading),
                "colour": api_load_colour(reading, safety_pct),
            }
        )
    cells.append({"text": funds_text(eid, stats)})
    return cells


def position_cells(part: Any, figures: dict, money: dict, now_s: Any) -> list:
    """One bot's row cells: its name and each ``counter_cards`` figure but EXCHANGES, then two empty venue cells."""
    cells = [{"text": bot_name(part.label)}]
    for card in counter_cards():
        if card["key"] == EXCHANGES_KEY:
            cells.append({"text": ""})
            continue
        money_value = money.get(card["source_key"])
        cells.append({"text": cell_text(card, figures, now_s, money_value)})
    return cells + [{"text": ""}, {"text": ""}]


def other_cells(figures: dict, now_s: Any) -> list:
    """The Other orders row's cells: ``OTHER_LABEL`` and the two trade figures, every other cell empty."""
    cells = [{"text": OTHER_LABEL}]
    for card in counter_cards():
        shown = card["format"] == header.TRADE_COUNT_FORMAT
        cells.append({"text": cell_text(card, figures, now_s) if shown else ""})
    return cells + [{"text": ""}, {"text": ""}]


def money_cards() -> list:
    """The ``counter_cards`` entries that draw dollars."""
    return [card for card in counter_cards() if card["format"] == header.MONEY_FORMAT]


def build_view_model(
    stats: Any,
    listed: Sequence = (),
    readings: Optional[dict] = None,
    safety_pct: Any = 1.0,
    expanded: Any = (),
    now_s: Any = None,
) -> dict:
    """The whole window as one dict: ``columns``, a row per venue, bot, Other orders and open row's orders, and ``STYLE``.

    ``listed`` names the venues the active class seats, ``readings`` each venue's ``APILoadMonitor.sample``, and ``expanded`` the open row ids.
    """
    data = stats if isinstance(stats, dict) else {}
    tree = tree_of(data)
    opened = set(expanded or ())
    now = time.time() if now_s is None else float(now_s)
    held_readings = readings if isinstance(readings, dict) else {}
    venues = venue_list(listed, tree)
    groups = [
        (
            venue,
            [part for part in tree.positions if part.venue == venue[0]],
            [part for part in tree.others if part.venue == venue[0]],
        )
        for venue in venues
    ]
    venue_figures = [
        figure_sums(held + others, tree.starts, tree.year_totals)
        for _venue, held, others in groups
    ]
    venue_money = {
        card["source_key"]: money_values(
            header.aggregate_amount(data, card["source_key"]),
            [readable(figures, card["source_key"]) for figures in venue_figures],
        )
        for card in money_cards()
    }
    rows: list = []
    for at, (venue, held, others) in enumerate(groups):
        venue_id = f"{VENUE_ROW}:{venue[0]}"
        own_money = {key: values[at] for key, values in venue_money.items()}
        rows.append(
            {
                "id": venue_id,
                "kind": VENUE_ROW,
                "parent": "",
                "depth": 0,
                "expandable": bool(held or others),
                "expanded": venue_id in opened,
                "cells": venue_cells(
                    venue,
                    venue_figures[at],
                    own_money,
                    held_readings.get(venue[0]),
                    safety_pct,
                    data,
                    now,
                ),
            }
        )
        position_figures = [
            figure_sums([part], tree.starts, tree.year_totals) for part in held
        ]
        position_money = {
            key: money_values(
                own_money[key], [readable(figures, key) for figures in position_figures]
            )
            for key in own_money
        }
        for spot, part in enumerate(held):
            row_id = f"{POSITION_ROW}:{part.bot_id}"
            rows.append(
                {
                    "id": row_id,
                    "kind": POSITION_ROW,
                    "parent": venue_id,
                    "depth": 1,
                    "expandable": True,
                    "expanded": row_id in opened,
                    "cells": position_cells(
                        part,
                        position_figures[spot],
                        {key: values[spot] for key, values in position_money.items()},
                        now,
                    ),
                }
            )
            if row_id in opened:
                rows.append(orders_row(row_id, 2, part.orders))
        for part in others:
            row_id = f"{OTHER_ROW}:{venue[0]}"
            rows.append(
                {
                    "id": row_id,
                    "kind": OTHER_ROW,
                    "parent": venue_id,
                    "depth": 1,
                    "expandable": True,
                    "expanded": row_id in opened,
                    "cells": other_cells(
                        figure_sums([part], tree.starts, tree.year_totals), now
                    ),
                }
            )
            if row_id in opened:
                rows.append(orders_row(row_id, 2, part.orders))
    return {
        "title": WINDOW_TITLE,
        "accessible_name": ACCESSIBLE_NAME,
        "columns": columns(),
        "rows": rows,
        "style": dict(STYLE),
        "timer_column": column_index(header.TIMER_KEY),
    }


def column_index(key: str) -> int:
    """Where ``key``'s column sits in ``columns``."""
    return [column["key"] for column in columns()].index(key)


def timer_texts(stats: Any, times: Any, now_s: Any = None) -> dict:
    """Each venue and bot row's TRADING TIMER text at ``now_s`` from ``times``, a venue's the newest of its bots', through ``mask_or``."""
    tree = tree_of(stats)
    held = times if isinstance(times, dict) else {}
    card = next(one for one in counter_cards() if one["key"] == header.TIMER_KEY)
    newest: dict = {}
    texts: dict = {}
    for part in tree.positions:
        stamped = held.get(part.bot_id)
        texts[f"{POSITION_ROW}:{part.bot_id}"] = mask_or(
            header.card_text(card, stamped, now_s), card["field_id"]
        )
        prior = newest.get(part.venue)
        if stamped is not None and (prior is None or stamped > prior):
            newest[part.venue] = stamped
        else:
            newest[part.venue] = prior
    for venue, stamped in newest.items():
        texts[f"{VENUE_ROW}:{venue}"] = mask_or(
            header.card_text(card, stamped, now_s), card["field_id"]
        )
    return texts


def mask_marks() -> tuple:
    """Whether each field the window masks under is masked now, in one fixed order."""
    fields = {card["field_id"] for card in counter_cards()}
    fields |= {FUNDS_FIELD_ID, ORDERS_FIELD_ID, *LABEL_FIELD_IDS}
    return tuple(header.is_masked(field_id) for field_id in sorted(fields))


def placed_corner(frame: Sequence[int], area: Sequence[int]) -> tuple:
    """The top-left corner that keeps ``frame`` inside ``area``, both (left, top, width, height), moved no further than it must."""
    left = max(area[0], min(frame[0], area[0] + area[2] - frame[2]))
    top = max(area[1], min(frame[1], area[1] + area[3] - frame[3]))
    return left, top
