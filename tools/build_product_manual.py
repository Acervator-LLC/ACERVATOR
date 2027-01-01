"""Render ``docs/manual`` into the Acervator product manual PDF.

``read_manifest`` orders the part files from ``docs/manual/README.md``, and
``read_parts`` reads the parts they print under from its ``PARTS_HEADING`` table.
``paginate`` re-renders until every ``TocEntry`` names the page its heading
reached, and ``parse_markdown`` reads a pipe table, a fenced block and a
``parse_mermaid`` diagram as their own ``Block``. ``verify_toc_pages``,
``verify_contents_map``, ``verify_sections_present``, ``verify_part_numbers``,
``verify_count_word`` and ``verify_no_raw_markup`` measure the written PDF.
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import re
import sys
import textwrap
import time
import urllib.parse
from bisect import bisect_left, bisect_right
from collections import Counter
from dataclasses import dataclass, fields
from datetime import datetime, timedelta, timezone
from http import HTTPStatus
from io import BytesIO
from itertools import pairwise
from statistics import median
from pathlib import Path
from typing import TYPE_CHECKING, Any, Literal, cast
from urllib.error import HTTPError

import numpy as np
import pptx
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.dates import DateFormatter, date2num
from matplotlib.figure import Figure
from pptx.enum.text import PP_ALIGN
from pptx.parts.image import Image as SlideImage
from pptx.util import Inches
from pypdf import PdfReader
from reportlab.lib.colors import HexColor
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.pdfbase.pdfmetrics import stringWidth
from reportlab.pdfgen.canvas import Canvas
from reportlab.platypus import (
    BaseDocTemplate,
    Flowable,
    Frame,
    Image,
    PageBreak,
    PageTemplate,
    Paragraph,
    Preformatted,
    Spacer,
    Table,
    TableStyle,
)

from src.core.io_utils import atomic_write_json
from src.core.retry import exponential_delay, retry_sync
from src.core.safe_url import SafeRequest, safe_urlopen
from src.exchange.history_store import (
    RECORD_START_S,
    RECORDS_SUFFIX,
    finite,
    read_lines,
)
from src.trading import trade_grader
from src.trading.indicators.bollinger import BollingerBands
from src.trading.indicators.helpers import _window_has_no_range
from src.trading.indicators.types import candles_from_raw
from src.trading.market_cycles import cycle_ends, default_zone_pct, window_points
from src.trading.order_pairing import (
    DEFAULT_MOTD_PCT,
    FOLD_SCRUM,
    OPENING_SIDE,
    SCRUM_FOLD,
    UNPAIRED_CAUSES,
    CyclePair,
    Fill,
    Order,
    motd_pairs,
    side_runs,
    unpaired_cause,
    venue_orders,
)
from src.trading.otd_math import OTD_MAX_PCT, OTD_MIN_PCT
from src.trading.stone_tablets.ra_fetcher import (
    RA_CHUNK_DAYS,
    CoinbasePublicCandles,
    RaCoinbaseAdapter,
    is_transient_http,
)
from tools.build_vwap_deck import ACCENT, BODY_W, MUTE, SLIDE_H, SLIDE_W, Box, Ledger
from tools.build_vwap_deck import MARGIN as SLIDE_MARGIN
from tools.build_vwap_deck import (
    blank,
    emu,
    framed_picture,
    heading,
    source_note,
    table,
    text_box,
)
from tools.design_system import (
    COLORS,
    GRID,
    TYPE,
    apply_rcparams,
    validate_contrast,
)

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator, Mapping, Sequence

    from matplotlib.axes import Axes
    from pptx.presentation import Presentation
    from pptx.slide import Slide

    from src.trading.indicators.types import Candle

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_DOCS_DIR = REPO_ROOT / "docs" / "manual"
DEFAULT_FIGURES_DIR = REPO_ROOT / "docs" / "manual" / "figures"
DEFAULT_OUTPUT = REPO_ROOT / "artifacts" / "manual" / "Acervator-Product-Manual.pdf"


def motd_percent(text: str) -> float:
    """Return ``text`` as a ``--motd`` above ``OTD_MIN_PCT`` and at most ``OTD_MAX_PCT``."""
    value = float(text)
    if not OTD_MIN_PCT < value <= OTD_MAX_PCT:
        refusal = f"{text} is not above {OTD_MIN_PCT:g} and at most {OTD_MAX_PCT:g}"
        raise argparse.ArgumentTypeError(refusal)
    return value


MANIFEST_FILE = "README.md"
PAGES_FOLDER = "manual"
PART_LIST_FILE = "04-manual-parts.md"
PARTS_HEADING = "Parts"
FRONT_MATTER_PART = 0
TOC_LEVELS = (1, 2)
PART_LEVEL = 0
MAX_PASSES = 6
MANIFEST_CELLS = 2

BULLET = "•"
ELLIPSIS = "…"
NUMBER_WORDS = (
    "zero",
    "one",
    "two",
    "three",
    "four",
    "five",
    "six",
    "seven",
    "eight",
    "nine",
    "ten",
    "eleven",
    "twelve",
)

COUNT_PHRASE = re.compile(r"(there are )([A-Za-z]+)( such sections)")
DATED_LABEL = re.compile(r"^\d{4}-\d{2}-\d{2}\b")
CODE_FILE_LABEL = re.compile(
    r"[\w./-]+\.(?:py|pyw|js|mjs|cjs|jsx|ts|tsx|html|css|sh|ps1|spec)\b"
)
HEADING_LINE = re.compile(r"^(#{1,6})\s+(.*)$")
IMAGE_LINE = re.compile(r"^!\[(?P<alt>[^\]]*)\]\((?P<src>[^)]+)\)$")
LINK_CELL = re.compile(r"\[[^\]]+\]\(([^)]+)\)")
SECTION_PART = re.compile(r"\bPart (\d+)\b")
SEPARATOR_CELL = re.compile(r"^:?-{2,}:?$")
HEADING_STYLES = {1: "section", 2: "sub", 3: "sub2", 4: "sub2", 5: "sub2", 6: "sub2"}

FRONT_MATTER = re.compile(r"\A﻿?---[ \t]*\r?\n.*?\r?\n---[ \t]*(?:\r?\n|\Z)", re.S)
FENCE_LINE = re.compile(r"^(?P<mark>`{3,}|~{3,})[ \t]*(?P<info>[^\s`~]*)[ \t]*$")
CODE_SPAN = re.compile(r"(?P<ticks>`+)(?P<code>[^`\n]+)(?P=ticks)(?!`)")
QUOTE_MARK = re.compile(r"^>[ \t]?")
CELL_EDGE = re.compile(r"(?<!\\)\|")
ESCAPED_PIPE = re.compile(r"\\\|")
QUOTED_STRUCTURE = frozenset({"bullet", "code", "diagram", "image", "table"})
LINK_SPAN = re.compile(r"\[([^\]\n]+)\]\([^)\s]+\)")
STRONG_SPAN = re.compile(r"(?<![\w*])\*\*(?!\s)(.+?)(?<!\s)\*\*(?![\w*])")
EMPHASIS_SPAN = re.compile(r"(?<![\w*])\*(?!\s)([^*\n]+?)(?<!\s)\*(?![\w*])")
CODE_MARK = "\x01{}\x02"
CODE_TOKEN = re.compile("\x01(\\d+)\x02")
DIAGRAM_INFO = "mermaid"
DIAGRAM_HEAD = re.compile(r"^(?P<shape>flowchart|graph)\s+(?P<direction>[A-Za-z]{2})\b")
DIAGRAM_NODE = re.compile(
    r"(?P<id>[A-Za-z_]\w*)[ \t]*(?P<open>[\[{(])[ \t]*\"?"
    r"(?P<label>.*?)\"?[ \t]*(?P<close>[\]})])"
)
DIAGRAM_LINK = re.compile(
    r"\s*(?:"
    r"-{2,}>[ \t]*\|[ \t]*\"?(?P<solid_label>[^|]*?)\"?[ \t]*\|"
    r"|-\.[ \t]*\"(?P<dotted_label>[^\"]*)\"[ \t]*\.-*>"
    r"|-\.-*>"
    r"|-{2,}>"
    r")\s*"
)
BREAK_TAG = re.compile(r"<br\s*/?>", re.IGNORECASE)
DIAGRAM_WORD = re.compile(r"\b" + DIAGRAM_INFO + r"\b", re.IGNORECASE)
RAW_TABLE_ROW = re.compile(r"^[ \t]*\|", re.MULTILINE)
RAW_PIPE_RUN = re.compile(r" \| [^|\n]* \| ")

TOC_TITLE = "Contents"
TOC_DESTINATION = "contents-row-{index}"
TOC_DOT_RUN = re.compile(r"^\.+$")
TOC_PAGE_NUMBER = re.compile(r"^\d+$")
# The contents heading and the page number stand beside the rows of the first
# contents page; every later one carries the page number alone.
TOC_TITLE_SPARE = 2
TOC_SPARE = 1
CARRIED_CHARS = 60

# One section per tab. A tab's own name is its heading; a trailing parenthesis
# and a trailing "Tab" are decoration and do not make a second tab.
SUBSYSTEM_DIR = "08-tabs"
TAB_TAIL = re.compile(r"\s*\([^()]*\)\s*$")
TAB_WORD = re.compile(r"\s+Tab$", re.IGNORECASE)
# An update header: the date, the time, then the issues it addressed.
UPDATE_HEADING = re.compile(r"^(\d{4}-\d{2}-\d{2})\s+(\d{2}:\d{2})\s+-\s+\S")

MONO_POINT_FLOOR = 6.0
EDGE_PIECES = 3
LEAKS_REPORTED = 8
TABLE_HEAD_FACE = "Helvetica-Bold"
DEFAULT_DIRECTION = "TD"
DECISION_MARK = "{"
BOX_FACE = "Helvetica"
HUB_FACE = "Helvetica-Bold"
NOTE_FACE = "Helvetica-Oblique"
BOX_POINTS = 7.5
NOTE_POINTS = 6.5
BOX_LEADING = 1.25
CAP_SHARE = 0.72
BOX_PAD_X = 4.0
BOX_PAD_Y = 2.5
ROW_GAP = 3.5
SPINE_GAP = 2 * ROW_GAP
HUB_SHARE = 0.25
STUB_LENGTH = 12.0
RUN_LENGTH = 14.0
ARROW_LENGTH = 5.0
ARROW_HALF = 2.2
LINE_WIDTH = 0.6
ARROW_DASH = (2.0, 2.0)
LABEL_PAD = 1.5
MARKER_GAP = 3.0
MARKER_HEIGHT = NOTE_POINTS * BOX_LEADING + MARKER_GAP
LAYER_GAP = 30.0
NODE_GAP = 12.0
DUMMY_SPAN = 2.0
DUMMY_GAP = 6.0
BOX_WRAPS = (140.0, 96.0)
EDGE_WRAP = 72.0
DECISION_SPREAD = 0.9
DECISION_LIFT = 1 / (1 - 0.5 / DECISION_SPREAD)
PORT_STEP = 5.0
PORT_INSET = 2.0
LOOP_SPAN = 14.0
ORDER_SWEEPS = 8
PLACE_ROUNDS = 8
LABEL_SPOTS = (0.5, 0.4, 0.6, 0.3, 0.7, 0.2, 0.8, 0.1, 0.9)
ACROSS = frozenset({"LR", "RL"})
UNSEEN, OPEN, CLOSED = 0, 1, 2
CONTINUED = "Continued from the previous page."
CONTINUES = "Continued on the next page."
SPLIT_NOTE = (
    "Too large for one page at a readable size, so drawn in {parts} parts:"
    " each box with the boxes its arrows point to."
)
COARSE_BREAK = re.compile(r"(?<=[/ ])")
FINE_BREAK = re.compile(r"(?<=[_.,\-])")


def ink(name: str) -> str:
    """Return the ``COLORS`` hex string named by ``name``."""
    return str(COLORS[name])


def series() -> list[str]:
    """Return the ``COLORS['series']`` entries as hex strings."""
    return [str(colour) for colour in COLORS["series"]]


def size(level: str) -> float:
    """Return the point size ``TYPE[level]`` carries."""
    return float(cast("float", TYPE[level]["size"]))


def space(name: str) -> float:
    """Return the ``GRID`` spacing named by ``name``, in points."""
    return float(GRID[name])


PAGE_SIZE = (
    min(space("page_w_in"), space("page_h_in")) * inch,
    max(space("page_w_in"), space("page_h_in")) * inch,
)
MARGIN = space("margin_in") * inch


def page_frame() -> Frame:
    """Return the ``Frame`` each manual page flows into: ``PAGE_SIZE`` inside ``MARGIN``, with no padding."""
    return Frame(
        MARGIN,
        MARGIN,
        PAGE_SIZE[0] - MARGIN * 2,
        PAGE_SIZE[1] - MARGIN * 2,
        leftPadding=0,
        bottomPadding=0,
        rightPadding=0,
        topPadding=0,
        id="manual",
    )


def frame_room(frame: Frame) -> tuple[float, float]:
    """Return the width and height inside ``frame``'s padding, where its flowables stand."""
    return (
        frame.width - frame.leftPadding - frame.rightPadding,
        frame.height - frame.bottomPadding - frame.topPadding,
    )


FRAME_WIDTH, FRAME_HEIGHT = frame_room(page_frame())


def escape(text: str) -> str:
    """Return ``text`` with the three characters reportlab reads as markup escaped."""
    return text.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def plain(text: str) -> str:
    """Return ``text`` with its code span, link and emphasis markers removed."""
    stripped = CODE_SPAN.sub(r"\g<code>", LINK_SPAN.sub(r"\1", text))
    return EMPHASIS_SPAN.sub(r"\1", STRONG_SPAN.sub(r"\1", stripped))


def _marked_up(segment: str) -> str:
    escaped = LINK_SPAN.sub(r"\1", escape(segment))
    bolded = STRONG_SPAN.sub(r"<b>\1</b>", escaped)
    return EMPHASIS_SPAN.sub(r"<i>\1</i>", bolded)


def inline(text: str) -> str:
    """Return ``text`` as reportlab markup, its code spans set in the mono face.

    A span closes on the same run of backticks that opened it, so a double-tick
    span carries no tick into the page. A link keeps its label and drops its
    target; ``**`` becomes bold and ``*`` italic, both only where the marker hugs
    the word it opens or closes.
    """
    spans: list[str] = []

    def hold(match: re.Match[str]) -> str:
        spans.append(match.group("code"))
        return CODE_MARK.format(len(spans) - 1)

    face = font_name("mono")
    marked = _marked_up(CODE_SPAN.sub(hold, text))
    return CODE_TOKEN.sub(
        lambda token: f'<font face="{face}">'
        f"{escape(spans[int(token.group(1))])}</font>",
        marked,
    )


@dataclass(frozen=True)
class Block:
    """One markdown block.

    ``kind`` is heading, para, quote, bullet, image, table, code or diagram.
    ``rows`` carries the cells of a table and is empty for every other ``kind``.
    """

    kind: str
    text: str
    level: int = 0
    src: str = ""
    rows: tuple[tuple[str, ...], ...] = ()


@dataclass(frozen=True)
class Diagram:
    """One mermaid block: its direction, box labels in first-named order, diamond labels, arrows and cleaned lines."""

    direction: str
    nodes: tuple[str, ...]
    decisions: frozenset[str]
    edges: tuple[tuple[str, str, str, bool], ...]
    source: tuple[str, ...]


@dataclass(frozen=True)
class Part:
    """One row of the ``PARTS_HEADING`` table: a part's number and its title."""

    number: int
    title: str


@dataclass(frozen=True)
class TableRow:
    """One ``README.md`` table row: its table, its heading and that heading's part."""

    table: int
    part: int | None
    cells: list[str]
    heading: str = ""


@dataclass(frozen=True)
class ManifestRow:
    """One ``README.md`` contents row: a part file, its part, and its table."""

    path: Path
    part: int
    table: int = 0


@dataclass(frozen=True)
class TocEntry:
    """One contents row. ``label`` is printed; ``text`` must appear on ``page``."""

    level: int
    label: str
    text: str
    page: int


def part_entry(part: Part) -> TocEntry:
    """Return the page-one ``TocEntry`` that ``body_flowables`` marks for ``part``."""
    return TocEntry(
        level=PART_LEVEL,
        label=plain(f"Part {part.number}  {part.title}"),
        text=plain(part.title),
        page=1,
    )


def heading_entry(level: int, text: str) -> TocEntry:
    """Return the page-one ``TocEntry`` a ``level`` heading reading ``text`` marks."""
    return TocEntry(level=level, label=plain(text), text=plain(text), page=1)


@dataclass(frozen=True)
class Manual:
    """The parts, the cover row, the body rows ``paginate`` renders, and each figure
    file's statement."""

    cover: ManifestRow
    rows: tuple[ManifestRow, ...]
    figures_dir: Path
    parts: tuple[Part, ...]
    statements: tuple[tuple[str, str], ...] = ()


@dataclass(frozen=True)
class DrawnChart:
    """One chart or figure a ``ManualDoc`` drew: its name, page, size and its frame's room, in points."""

    name: str
    page: int
    size: tuple[float, float]
    room: tuple[float, float]


@dataclass(frozen=True)
class BuildResult:
    """The written PDF, its contents rows, and one ``(name, ok, detail)`` per check."""

    output: Path
    entries: tuple[TocEntry, ...]
    checks: tuple[tuple[str, bool, str], ...]

    @property
    def passed(self) -> bool:
        """Return whether every check in ``checks`` reported true."""
        return all(ok for _name, ok, _detail in self.checks)


def split_fences(text: str) -> Iterator[tuple[str, str, str]]:
    """Yield ``(kind, info, body)`` for ``text``, kind ``prose`` or ``fence``.

    A fence body keeps its lines exactly as written and ``info`` names its
    language; an unterminated fence still yields the lines it opened.
    """
    prose: list[str] = []
    body: list[str] = []
    mark = ""
    info = ""
    for line in text.split("\n"):
        if mark:
            if line.strip().startswith(mark):
                yield "fence", info, "\n".join(body)
                mark, info, body = "", "", []
            else:
                body.append(line)
            continue
        opening = FENCE_LINE.match(line)
        if opening:
            yield "prose", "", "\n".join(prose)
            prose = []
            mark, info = opening.group("mark"), opening.group("info")
            continue
        prose.append(line)
    if mark:
        yield "fence", info, "\n".join(body)
    yield "prose", "", "\n".join(prose)


def _pipe_runs(lines: Sequence[str]) -> list[tuple[bool, list[str]]]:
    runs: list[tuple[bool, list[str]]] = []
    for line in lines:
        piped = line.startswith("|")
        if runs and runs[-1][0] == piped:
            runs[-1][1].append(line)
        else:
            runs.append((piped, [line]))
    return runs


def _bullet_blocks(lines: Sequence[str]) -> list[Block]:
    out: list[Block] = []
    for line in lines:
        if line.startswith(("- ", "* ")):
            out.append(Block("bullet", line[2:].strip()))
        elif out:
            out[-1] = Block("bullet", f"{out[-1].text} {line}")
    return out


def _quote_blocks(lines: Sequence[str]) -> list[Block]:
    """Return the blocks of a ``>`` quote, parsed as markdown behind its marker.

    A kind in ``QUOTED_STRUCTURE`` keeps its own kind; every other kind becomes
    one ``quote`` block whose paragraph lines join, so a code span opening on one
    quoted line closes on the next.
    """
    body = "\n".join(QUOTE_MARK.sub("", line) for line in lines)
    out: list[Block] = []
    for block in parse_markdown(body):
        if block.kind in QUOTED_STRUCTURE:
            out.append(block)
        elif block.text:
            out.append(Block("quote", block.text))
    return out


def _run_blocks(lines: Sequence[str]) -> list[Block]:
    heading = HEADING_LINE.match(lines[0])
    if heading:
        return [Block("heading", heading.group(2).strip(), len(heading.group(1)))]
    if lines[0].startswith(">"):
        return _quote_blocks(lines)
    image = IMAGE_LINE.match(lines[0])
    if image:
        return [Block("image", image.group("alt"), src=image.group("src"))]
    if lines[0].startswith(("- ", "* ")):
        return _bullet_blocks(lines)
    return [Block("para", " ".join(lines))]


def _prose_blocks(text: str) -> list[Block]:
    blocks: list[Block] = []
    for chunk in re.split(r"\n[ \t]*\n", text):
        lines = [line.strip() for line in chunk.split("\n") if line.strip()]
        if not lines:
            continue
        for piped, run in _pipe_runs(lines):
            if piped:
                cells = _table_rows("\n".join(run))
                if cells:
                    blocks.append(
                        Block("table", "", rows=tuple(tuple(row) for row in cells))
                    )
            else:
                blocks.extend(_run_blocks(run))
    return blocks


def parse_markdown(text: str) -> list[Block]:
    """Return the blocks of ``text``, joining the lines of a paragraph with a space.

    A pipe table becomes one ``table`` block, a fence a ``code`` block, and a
    mermaid fence a ``diagram`` block whose text stays exactly as written. A
    leading front-matter block carries the mode a page declares to a reviewer
    and yields no block, so it never reaches the page.
    """
    blocks: list[Block] = []
    for kind, info, body in split_fences(FRONT_MATTER.sub("", text, count=1)):
        if kind != "fence":
            blocks.extend(_prose_blocks(body))
        elif info.lower() == DIAGRAM_INFO:
            blocks.append(Block("diagram", body, src=info))
        else:
            blocks.append(Block("code", body, src=info))
    return blocks


def first_heading(text: str) -> str:
    """Return the text of the first heading block in ``text``."""
    for block in parse_markdown(text):
        if block.kind == "heading":
            return block.text
    message = "the document carries no heading"
    raise ValueError(message)


def count_word(total: int) -> str:
    """Return the word ``NUMBER_WORDS`` holds for ``total``, else its digits."""
    return NUMBER_WORDS[total] if 0 <= total < len(NUMBER_WORDS) else str(total)


def _row_cells(row: str) -> list[str]:
    """Return the cells of one pipe table ``row``, splitting on unescaped pipes.

    ``\\|`` carries a pipe inside a cell, so it never ends one and reaches the
    page as the character it names.
    """
    parts = CELL_EDGE.split(row)
    if parts and not parts[0].strip():
        parts = parts[1:]
    if parts and not parts[-1].strip():
        parts = parts[:-1]
    return [ESCAPED_PIPE.sub("|", cell).strip() for cell in parts]


def _table_rows(text: str) -> list[list[str]]:
    rows: list[list[str]] = []
    for line in text.split("\n"):
        stripped = line.strip()
        if not stripped.startswith("|"):
            continue
        cells = _row_cells(stripped)
        if cells and all(SEPARATOR_CELL.match(cell) for cell in cells):
            continue
        rows.append(cells)
    return rows


def _diagram_text(label: str) -> str:
    return plain(BREAK_TAG.sub("\n", label).replace("&quot;", '"')).strip()


def _strip_nodes(
    line: str,
    labels: dict[str, str],
    shapes: dict[str, str],
    order: dict[str, None],
) -> str:
    out: list[str] = []
    position = 0
    for match in DIAGRAM_NODE.finditer(line):
        labels[match.group("id")] = _diagram_text(match.group("label"))
        shapes[match.group("id")] = match.group("open")
        order.setdefault(match.group("id"))
        out.append(line[position : match.start()])
        out.append(match.group("id"))
        position = match.end()
    out.append(line[position:])
    return "".join(out).strip()


def _link_pieces(line: str) -> list[object]:
    pieces: list[object] = []
    position = 0
    for match in DIAGRAM_LINK.finditer(line):
        pieces.append(line[position : match.start()].strip())
        label = match.group("solid_label") or match.group("dotted_label") or ""
        pieces.append((_diagram_text(label), match.group(0).lstrip().startswith("-.")))
        position = match.end()
    pieces.append(line[position:].strip())
    return pieces


def _line_edges(line: str) -> list[tuple[str, str, str, bool]]:
    pieces = _link_pieces(line)
    if len(pieces) < EDGE_PIECES:
        return []
    edges: list[tuple[str, str, str, bool]] = []
    for index in range(0, len(pieces) - 2, 2):
        source = cast("str", pieces[index])
        label, dotted = cast("tuple[str, bool]", pieces[index + 1])
        target = cast("str", pieces[index + 2])
        if source and target:
            edges.append((source, target, label, dotted))
    return edges


def parse_mermaid(text: str) -> Diagram:
    """Return the ``Diagram`` the mermaid block ``text`` describes, each arrow's ends named by box label."""
    labels: dict[str, str] = {}
    shapes: dict[str, str] = {}
    order: dict[str, None] = {}
    links: list[tuple[str, str, str, bool]] = []
    lines: list[str] = []
    direction = DEFAULT_DIRECTION
    for raw in text.split("\n"):
        stripped = raw.strip()
        if not stripped or stripped.startswith("%%"):
            continue
        head = DIAGRAM_HEAD.match(stripped)
        if head and not lines:
            direction = head.group("direction").upper()
            continue
        lines.append(_diagram_text(stripped))
        for link in _line_edges(_strip_nodes(raw, labels, shapes, order)):
            order.setdefault(link[0])
            order.setdefault(link[1])
            links.append(link)
    return Diagram(
        direction=direction,
        nodes=tuple(dict.fromkeys(labels.get(node, node) for node in order)),
        decisions=frozenset(
            labels.get(node, node)
            for node, mark in shapes.items()
            if mark == DECISION_MARK
        ),
        edges=tuple(
            (labels.get(source, source), labels.get(target, target), label, dotted)
            for source, target, label, dotted in links
        ),
        source=tuple(lines),
    )


def sectioned_rows(text: str) -> list[TableRow]:
    """Return each table row outside a fence, numbered by its table.

    ``TableRow.heading`` carries the row's nearest heading, and ``TableRow.part``
    the part that heading names, or None where it names none.
    """
    out: list[TableRow] = []
    section: int | None = None
    title = ""
    table = 0
    for kind, _info, body in split_fences(text):
        if kind != "prose":
            continue
        for line in body.split("\n"):
            heading = HEADING_LINE.match(line.strip())
            if heading:
                title = heading.group(2).strip()
                named = SECTION_PART.search(title)
                section = int(named.group(1)) if named else None
            cells = _table_rows(line)
            if not cells:
                table += 1
                continue
            out.extend(
                TableRow(table=table, part=section, cells=row, heading=title)
                for row in cells
            )
    return out


def _listed_files(readme: Path, docs_dir: Path) -> set[str]:
    """Return the ``docs_dir``-relative names ``readme``'s table rows link."""
    return {
        link.group(1)
        for row in sectioned_rows(readme.read_text(encoding="utf-8"))
        for link in [LINK_CELL.match(row.cells[0])]
        if link
    }


def _refuse_unlisted(readme: Path, docs_dir: Path) -> None:
    """Raise when a markdown file under ``docs_dir`` no ``readme`` row links exists."""
    listed = _listed_files(readme, docs_dir)
    unlisted = sorted(
        item.relative_to(docs_dir).as_posix()
        for item in docs_dir.rglob("*.md")
        if item != readme and item.relative_to(docs_dir).as_posix() not in listed
    )
    if unlisted:
        message = f"{readme.name} omits {', '.join(unlisted)}"
        raise ValueError(message)


def _refuse_backwards_parts(readme: Path, rows: Iterable[ManifestRow]) -> None:
    """Raise when the part numbers of one table of ``readme`` go backwards."""
    tables: dict[int, list[int]] = {}
    for row in rows:
        tables.setdefault(row.table, []).append(row.part)
    for numbers in tables.values():
        if numbers != sorted(numbers):
            message = f"{readme.name} lists parts out of order: {numbers}"
            raise ValueError(message)


def read_manifest(readme: Path, docs_dir: Path) -> list[ManifestRow]:
    """Return the part rows of ``readme``'s tables, ordered by the part each names.

    A row takes the part its second cell names, else the part its heading names,
    and a row left with neither is listed and not rendered.
    """
    rows: list[ManifestRow] = []
    for row in sectioned_rows(readme.read_text(encoding="utf-8")):
        link = LINK_CELL.match(row.cells[0])
        if not link or len(row.cells) < MANIFEST_CELLS:
            continue
        path = docs_dir / link.group(1)
        if not path.is_file():
            message = f"{readme.name} lists {link.group(1)}, absent from {docs_dir}"
            raise FileNotFoundError(message)
        part = int(row.cells[1]) if row.cells[1].isdigit() else row.part
        if part is not None:
            rows.append(ManifestRow(path=path, part=part, table=row.table))
    _refuse_unlisted(readme, docs_dir)
    _refuse_backwards_parts(readme, rows)
    return sorted(rows, key=lambda row: row.part)


def read_parts(readme: Path) -> tuple[Part, ...]:
    """Return each ``Part`` the ``PARTS_HEADING`` table of ``readme`` names, by number.

    ``FRONT_MATTER_PART`` numbers the front matter, and a ``readme`` without that
    table names no ``Part``.
    """
    parts = [
        Part(number=int(row.cells[0]), title=row.cells[1])
        for row in sectioned_rows(readme.read_text(encoding="utf-8"))
        if row.heading == PARTS_HEADING
        and len(row.cells) >= MANIFEST_CELLS
        and row.cells[0].isdigit()
    ]
    return tuple(sorted(parts, key=lambda part: part.number))


def load_manual(
    docs_dir: Path, figures_dir: Path, statements: Sequence[tuple[str, str]] = ()
) -> Manual:
    """Return the ``Manual`` that ``docs_dir`` describes, its first row the cover, with
    ``statements`` by figure file."""
    readme = docs_dir / MANIFEST_FILE
    rows = read_manifest(readme, docs_dir)
    if not rows:
        message = f"{readme} lists no part file"
        raise ValueError(message)
    return Manual(
        cover=rows[0],
        rows=tuple(rows[1:]),
        figures_dir=figures_dir,
        parts=read_parts(readme),
        statements=tuple(statements),
    )


def resolve_figure(src: str, figures_dir: Path, doc_path: Path) -> Path:
    """Return the image ``src`` names, from ``figures_dir`` or beside ``doc_path``."""
    for candidate in (figures_dir / Path(src).name, doc_path.parent / src):
        if candidate.is_file():
            return candidate
    message = f"{doc_path.name} needs figure {src}, absent from {figures_dir}"
    raise FileNotFoundError(message)


def accessible_series() -> list[str]:
    """Return the ``series`` entries clearing the large-text floor on the page ground."""
    return [
        colour
        for colour in series()
        if validate_contrast(colour, ink("bg"), large_text=True)[0]
    ]


def font_name(level: str) -> str:
    """Return the base-14 font matching the family and weight of ``TYPE[level]``."""
    spec = TYPE[level]
    if spec["family"] == "mono":
        return "Courier-Bold" if spec["weight"] == "bold" else "Courier"
    return "Helvetica-Bold" if spec["weight"] == "bold" else "Helvetica"


def build_styles() -> dict[str, ParagraphStyle]:
    """Return one ``ParagraphStyle`` per role, sized and coloured from the tokens."""
    strong = HexColor(ink("ink_strong"))
    mute = HexColor(ink("ink_mute"))
    accent = HexColor(ink("accent"))
    body = HexColor(ink("ink"))
    return {
        "cover": ParagraphStyle(
            "cover",
            fontName=font_name("h1"),
            fontSize=size("h1"),
            leading=size("h1") * 1.2,
            textColor=strong,
            spaceAfter=space("pad_l"),
        ),
        "epigraph": ParagraphStyle(
            "epigraph",
            fontName="Helvetica-Oblique",
            fontSize=size("body") + 1,
            leading=(size("body") + 1) * 1.5,
            textColor=mute,
            leftIndent=space("pad_m"),
            spaceAfter=space("pad_s"),
        ),
        "eyebrow": ParagraphStyle(
            "eyebrow",
            fontName=font_name("cap"),
            fontSize=size("cap"),
            leading=size("cap") * 1.4,
            textColor=mute,
            spaceAfter=space("pad_xs"),
        ),
        "part": ParagraphStyle(
            "part",
            fontName=font_name("h1"),
            fontSize=size("h2") + 6,
            leading=(size("h2") + 6) * 1.2,
            textColor=strong,
            spaceAfter=space("pad_s"),
            keepWithNext=True,
        ),
        "section": ParagraphStyle(
            "section",
            fontName=font_name("h2"),
            fontSize=size("h2"),
            leading=size("h2") * 1.25,
            textColor=strong,
            spaceBefore=space("pad_m"),
            spaceAfter=space("pad_s"),
            keepWithNext=True,
        ),
        "sub": ParagraphStyle(
            "sub",
            fontName=font_name("h3"),
            fontSize=size("h3"),
            leading=size("h3") * 1.3,
            textColor=accent,
            spaceBefore=space("pad_m"),
            spaceAfter=space("pad_xs"),
            keepWithNext=True,
        ),
        "sub2": ParagraphStyle(
            "sub2",
            fontName=font_name("h4"),
            fontSize=size("h4"),
            leading=size("h4") * 1.3,
            textColor=body,
            spaceBefore=space("pad_s"),
            spaceAfter=space("pad_xs"),
            keepWithNext=True,
        ),
        "body": ParagraphStyle(
            "body",
            fontName=font_name("body"),
            fontSize=size("body"),
            leading=size("body") * 1.45,
            textColor=body,
            spaceAfter=space("pad_s"),
        ),
        "quote": ParagraphStyle(
            "quote",
            fontName="Helvetica-Oblique",
            fontSize=size("body"),
            leading=size("body") * 1.5,
            textColor=mute,
            leftIndent=space("pad_m"),
            spaceAfter=space("pad_xs"),
        ),
        "bullet": ParagraphStyle(
            "bullet",
            fontName=font_name("body"),
            fontSize=size("body"),
            leading=size("body") * 1.45,
            textColor=body,
            leftIndent=space("pad_m"),
            bulletIndent=space("pad_s"),
            spaceAfter=space("pad_xs"),
        ),
        "caption": ParagraphStyle(
            "caption",
            fontName=font_name("cap"),
            fontSize=size("cap"),
            leading=size("cap") * 1.4,
            textColor=mute,
            spaceAfter=space("pad_m"),
        ),
        "contents": ParagraphStyle(
            "contents",
            fontName=font_name("h2"),
            fontSize=size("h2"),
            leading=size("h2") * 1.25,
            textColor=strong,
            spaceAfter=space("pad_m"),
        ),
        "mono": ParagraphStyle(
            "mono",
            fontName=font_name("mono"),
            fontSize=size("mono"),
            leading=size("mono") * 1.35,
            textColor=body,
        ),
        "cell": ParagraphStyle(
            "cell",
            fontName=font_name("cap"),
            fontSize=size("cap"),
            leading=size("cap") * 1.3,
            textColor=body,
        ),
        "cell_head": ParagraphStyle(
            "cell_head",
            fontName=TABLE_HEAD_FACE,
            fontSize=size("cap"),
            leading=size("cap") * 1.3,
            textColor=strong,
        ),
    }


class Marked(Paragraph):
    """A ``Paragraph`` the contents lists, with its level, label and page target."""

    def __init__(
        self,
        body: str,
        style: ParagraphStyle,
        level: int,
        label: str,
        target: str,
    ) -> None:
        """Draw ``body`` in ``style`` and record ``level``, ``label`` and ``target``."""
        super().__init__(body, style)
        self.toc_level = level
        self.toc_label = label
        self.toc_target = target


class Rule(Flowable):
    """A hairline drawn in ``colour`` across ``fraction`` of the frame width."""

    def __init__(
        self,
        colour: str,
        thickness: float = 1.4,
        fraction: float = 0.25,
        gap: float = 8.0,
    ) -> None:
        """Hold ``colour``, ``thickness``, ``fraction`` and the ``gap`` beneath."""
        super().__init__()
        self.colour = colour
        self.thickness = thickness
        self.fraction = fraction
        self.gap = gap

    def wrap(self, aW: float, aH: float) -> tuple[float, float]:
        """Take the full available width ``aW`` and stand ``thickness`` plus ``gap`` tall."""
        del aH
        self.width = aW
        return aW, self.thickness + self.gap

    def draw(self) -> None:
        """Stroke the rule at height ``gap`` above the flowable's own origin."""
        self.canv.setStrokeColor(HexColor(self.colour))
        self.canv.setLineWidth(self.thickness)
        self.canv.line(0, self.gap, self.width * self.fraction, self.gap)


def fit(text: str, font: str, points: float, room: float) -> str:
    """Return ``text``, cut to ``room`` with an ellipsis when it is too wide."""
    if room <= 0 or stringWidth(text, font, points) <= room:
        return text
    kept = text
    while kept and stringWidth(kept + ELLIPSIS, font, points) > room:
        kept = kept[:-1]
    return kept.rstrip() + ELLIPSIS


class TocRow(Flowable):
    """One contents line: the label at ``indent``, a dot leader, the page number right.

    Its height never varies with the page number, so the contents keep their
    page count across every pass of ``paginate``.
    """

    def __init__(
        self, entry: TocEntry, indent: float, *, bold: bool, target: str
    ) -> None:
        """Hold ``entry``, its ``indent``, whether the label is ``bold``, and the ``target`` destination its link opens."""
        super().__init__()
        self.entry = entry
        self.target = target
        self.font = "Helvetica-Bold" if bold else "Helvetica"
        self.indent = indent
        self.points = size("body")
        self.leading = self.points * 1.6

    def wrap(self, aW: float, aH: float) -> tuple[float, float]:
        """Take the full available width ``aW`` and stand exactly ``leading`` tall."""
        del aH
        self.width = aW
        return aW, self.leading

    def draw(self) -> None:
        """Draw the label, the dot leader and the right-aligned page number, and link the row to ``target``."""
        self.canv.linkRect(
            "", self.target, (0, 0, self.width, self.leading), relative=1
        )
        number = str(self.entry.page)
        number_width = stringWidth(number, self.font, self.points)
        gap = self.points * 0.6
        room = self.width - self.indent - number_width - gap * 2
        label = fit(self.entry.label, self.font, self.points, room)
        baseline = self.leading - self.points
        self.canv.setFont(self.font, self.points)
        self.canv.setFillColor(HexColor(ink("ink")))
        self.canv.drawString(self.indent, baseline, label)
        self.canv.drawRightString(self.width, baseline, number)
        start = self.indent + stringWidth(label, self.font, self.points) + gap
        end = self.width - number_width - gap
        if end > start:
            dot = stringWidth(".", "Helvetica", self.points)
            self.canv.setFillColor(HexColor(ink("ink_faint")))
            self.canv.setFont("Helvetica", self.points)
            self.canv.drawString(start, baseline, "." * int((end - start) / dot))


class ManualDoc(BaseDocTemplate):
    """A document template recording every ``Marked`` heading in ``landed`` and every chart or figure in ``drawn``."""

    def __init__(self, filename: str, **kwargs: object) -> None:
        """Open ``filename`` and start empty ``landed`` and ``drawn`` lists."""
        super().__init__(filename, **kwargs)
        self.landed: list[TocEntry] = []
        self.drawn: list[DrawnChart] = []

    def afterFlowable(self, flowable: Flowable) -> None:
        """Record a ``Marked`` heading as a ``TocEntry`` at ``TOC_DESTINATION``, and a chart or figure as a ``DrawnChart``."""
        name = chart_name(flowable)
        if name:
            room = frame_room(self.frame)
            size = flowable.wrap(*room)
            self.drawn.append(DrawnChart(name, self.page, size, room))
        if isinstance(flowable, Marked):
            self.canv.bookmarkPage(TOC_DESTINATION.format(index=len(self.landed)))
            self.landed.append(
                TocEntry(
                    level=flowable.toc_level,
                    label=flowable.toc_label,
                    text=flowable.toc_target,
                    page=self.page,
                )
            )


def _furniture(canvas: Canvas, doc: object) -> None:
    del doc
    number = canvas.getPageNumber()
    if number == 1:
        return
    canvas.saveState()
    canvas.setStrokeColor(HexColor(ink("rule")))
    canvas.setLineWidth(0.6)
    canvas.line(MARGIN, MARGIN * 0.75, PAGE_SIZE[0] - MARGIN, MARGIN * 0.75)
    canvas.setFont(font_name("cap"), size("cap"))
    canvas.setFillColor(HexColor(ink("ink_mute")))
    canvas.drawRightString(PAGE_SIZE[0] - MARGIN, MARGIN * 0.4, str(number))
    canvas.restoreState()


def _cover_flowables(manual: Manual, styles: dict[str, ParagraphStyle]) -> list[object]:
    out: list[object] = [Spacer(1, PAGE_SIZE[1] * 0.18)]
    for block in parse_markdown(manual.cover.path.read_text(encoding="utf-8")):
        if block.kind == "heading":
            out.append(Paragraph(inline(block.text), styles["cover"]))
        elif block.kind == "quote":
            out.append(Paragraph(inline(block.text), styles["epigraph"]))
        elif block.kind == "table":
            out.extend(_table_flowables(block, styles))
        else:
            out.append(Paragraph(inline(block.text), styles["body"]))
    return out


def _toc_flowables(
    entries: Sequence[TocEntry], styles: dict[str, ParagraphStyle]
) -> list[object]:
    out: list[object] = [Paragraph(TOC_TITLE, styles["contents"])]
    out.extend(
        TocRow(
            entry,
            indent=entry.level * space("pad_m"),
            bold=entry.level == PART_LEVEL,
            target=TOC_DESTINATION.format(index=index),
        )
        for index, entry in enumerate(entries)
    )
    return out


def _span_width(text: str, points: float, face: str) -> float:
    mono = font_name("mono")
    total = 0.0
    position = 0
    for span in CODE_SPAN.finditer(text):
        total += stringWidth(text[position : span.start()], face, points)
        total += stringWidth(span.group("code"), mono, points)
        position = span.end()
    return total + stringWidth(text[position:], face, points)


def _word_width(text: str, points: float, face: str) -> float:
    words = plain(text).split()
    if not words:
        return 0.0
    return max(stringWidth(word, face, points) for word in words)


def column_widths(rows: Sequence[Sequence[str]]) -> list[float]:
    """Return one width per column, shrunk to ``FRAME_WIDTH`` when the table is wider.

    A column never falls below the width of its longest single word, so a cell
    wraps instead of overflowing the frame.
    """
    points = size("cap")
    pad = space("pad_xs") * 2 + 1.0
    columns = range(len(rows[0]))
    faces = [TABLE_HEAD_FACE, *[font_name("cap")] * (len(rows) - 1)]
    paired = list(zip(rows, faces, strict=True))
    natural = [
        max(_span_width(row[i], points, face) for row, face in paired) + pad
        for i in columns
    ]
    floor = [
        max(_word_width(row[i], points, face) for row, face in paired) + pad
        for i in columns
    ]
    total = sum(natural)
    if total <= FRAME_WIDTH:
        return natural
    slack = FRAME_WIDTH - sum(floor)
    room = sum(n - f for n, f in zip(natural, floor, strict=True))
    if slack <= 0 or room <= 0:
        return [width * FRAME_WIDTH / total for width in natural]
    return [f + (n - f) * slack / room for n, f in zip(natural, floor, strict=True)]


def _rectangular(rows: Sequence[Sequence[str]]) -> list[list[str]]:
    width = max(len(row) for row in rows)
    return [[*row, *([""] * (width - len(row)))] for row in rows]


def _table_flowables(block: Block, styles: dict[str, ParagraphStyle]) -> list[object]:
    rows = _rectangular(block.rows)
    head, *body = rows
    cells: list[list[object]] = [
        [Paragraph(inline(text), styles["cell_head"]) for text in head]
    ]
    cells.extend(
        [Paragraph(inline(text), styles["cell"]) for text in row] for row in body
    )
    table = Table(cells, colWidths=column_widths(rows), repeatRows=1, hAlign="LEFT")
    table.setStyle(
        TableStyle(
            [
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor(ink("rule"))),
                ("BACKGROUND", (0, 0), (-1, 0), HexColor(ink("bg_subtle"))),
                ("LINEBELOW", (0, 0), (-1, 0), 1.0, HexColor(ink("accent"))),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), space("pad_xs")),
                ("RIGHTPADDING", (0, 0), (-1, -1), space("pad_xs")),
                ("TOPPADDING", (0, 0), (-1, -1), space("pad_xs") * 0.75),
                ("BOTTOMPADDING", (0, 0), (-1, -1), space("pad_xs") * 0.75),
            ]
        )
    )
    return [table, Spacer(1, space("pad_s"))]


def _boxed(flowable: Flowable) -> Table:
    box = Table([[flowable]], colWidths=[FRAME_WIDTH], hAlign="LEFT")
    box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), HexColor(ink("bg_subtle"))),
                ("LINEBEFORE", (0, 0), (0, -1), 2.0, HexColor(ink("accent"))),
                ("BOX", (0, 0), (-1, -1), 0.5, HexColor(ink("rule"))),
                ("LEFTPADDING", (0, 0), (-1, -1), space("pad_m")),
                ("RIGHTPADDING", (0, 0), (-1, -1), space("pad_s")),
                ("TOPPADDING", (0, 0), (-1, -1), space("pad_s")),
                ("BOTTOMPADDING", (0, 0), (-1, -1), space("pad_s")),
            ]
        )
    )
    return box


def code_points(lines: Sequence[str], room: float) -> float:
    """Return the point size at which the widest of ``lines`` fits ``room``.

    The size never falls below ``MONO_POINT_FLOOR``, where a longer line wraps
    instead.
    """
    points = size("mono")
    mono = font_name("mono")
    widest = max((stringWidth(line, mono, points) for line in lines), default=0.0)
    if widest <= room or widest <= 0:
        return points
    return max(MONO_POINT_FLOOR, points * room / widest)


def code_capacity(room: float, points: float) -> int:
    """Return how many monospaced characters of ``points`` size fit across ``room``.

    ``room`` and the width of one character are both in points, so the quotient
    is a count of characters.
    """
    per_char = stringWidth("0", font_name("mono"), points) or 1.0
    return int(room / per_char)


def _code_flowables(block: Block, styles: dict[str, ParagraphStyle]) -> list[object]:
    lines = [line.rstrip() for line in block.text.split("\n")]
    while lines and not lines[0].strip():
        lines.pop(0)
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        return []
    room = FRAME_WIDTH - space("pad_m") - space("pad_s")
    points = code_points(lines, room)
    style = ParagraphStyle(
        "code_block", parent=styles["mono"], fontSize=points, leading=points * 1.35
    )
    limit_chars = code_capacity(room, points)
    widest_chars = max(len(line) for line in lines)
    listing = Preformatted(
        "\n".join(lines),
        style,
        maxLineLength=None if widest_chars <= limit_chars else limit_chars,
    )
    tall = style.leading * len(lines) + space("pad_s") * 2 > FRAME_HEIGHT - space(
        "pad_l"
    )
    return [listing if tall else _boxed(listing), Spacer(1, space("pad_s"))]


@dataclass(frozen=True)
class NodeBox:
    """One drawn node: its label lines, its outer size, and whether it is a diamond or the hub."""

    lines: tuple[str, ...]
    width: float
    height: float
    decision: bool = False
    bold: bool = False


def _chars(token: str, face: str, points: float, room: float) -> list[str]:
    """Return ``token`` cut into runs of characters no wider than ``room``."""
    runs: list[str] = []
    run = ""
    for char in token:
        if run and stringWidth(run + char, face, points) > room:
            runs.append(run)
            run = char
        else:
            run += char
    runs.append(run)
    return runs


def _pieces(line: str, face: str, points: float, room: float) -> list[str]:
    """Return ``line`` cut after each slash and space, and finer where a piece is wider than ``room``."""
    pieces: list[str] = []
    for coarse in COARSE_BREAK.split(line):
        if stringWidth(coarse, face, points) <= room:
            pieces.append(coarse)
            continue
        for fine in FINE_BREAK.split(coarse):
            pieces.extend(_chars(fine, face, points, room))
    return pieces


def wrap_label(text: str, face: str, points: float, room: float) -> tuple[str, ...]:
    """Return ``text`` as lines no wider than ``room``, keeping every newline it holds."""
    lines: list[str] = []
    for hard in text.split("\n"):
        line = ""
        for piece in _pieces(hard.strip(), face, points, room):
            if line and stringWidth((line + piece).rstrip(), face, points) > room:
                lines.append(line.rstrip())
                line = piece.lstrip()
            else:
                line += piece
        lines.append(line.rstrip())
    kept = tuple(line for line in lines if line)
    return kept or ("",)


def node_box(
    label: str, room: float, *, decision: bool = False, bold: bool = False
) -> NodeBox:
    """Return the ``NodeBox`` of ``label``, wrapped to stand at most ``room`` points wide."""
    face = HUB_FACE if bold else BOX_FACE
    spread = 2 * DECISION_SPREAD if decision else 1.0
    lines = wrap_label(label, face, BOX_POINTS, (room - 2 * BOX_PAD_X) / spread)
    text_width = max(stringWidth(line, face, BOX_POINTS) for line in lines)
    text_height = BOX_POINTS * BOX_LEADING * len(lines)
    if decision:
        return NodeBox(
            lines,
            2 * (DECISION_SPREAD * text_width + BOX_PAD_X),
            text_height * DECISION_LIFT + 2 * BOX_PAD_Y,
            decision=True,
            bold=bold,
        )
    return NodeBox(
        lines, text_width + 2 * BOX_PAD_X, text_height + 2 * BOX_PAD_Y, bold=bold
    )


def note_lines(label: str) -> tuple[str, ...]:
    """Return the arrow ``label`` wrapped to ``EDGE_WRAP``, or no line when it is empty."""
    return wrap_label(label, NOTE_FACE, NOTE_POINTS, EDGE_WRAP) if label else ()


def note_size(lines: Sequence[str]) -> tuple[float, float]:
    """Return the width and height the arrow label ``lines`` take."""
    if not lines:
        return 0.0, 0.0
    widest = max(stringWidth(line, NOTE_FACE, NOTE_POINTS) for line in lines)
    return widest + 2 * LABEL_PAD, NOTE_POINTS * BOX_LEADING * len(lines)


def _lettering(
    canv: Canvas,
    lines: Sequence[str],
    centre: tuple[float, float],
    face: tuple[str, float],
    tint: str,
) -> None:
    """Draw ``lines`` centred on ``centre`` in the font and size ``face``, coloured ``COLORS[tint]``."""
    font, points = face
    leading = points * BOX_LEADING
    top = centre[1] + leading * len(lines) / 2
    canv.setFillColor(HexColor(ink(tint)))
    canv.setFont(font, points)
    for number, line in enumerate(lines, start=1):
        baseline = top - leading * number + (leading - CAP_SHARE * points) / 2
        canv.drawCentredString(centre[0], baseline, line)


def draw_box(
    canv: Canvas, box: NodeBox, corner: tuple[float, float], *, hub: bool = False
) -> None:
    """Draw ``box`` with its lower left corner at ``corner``, a hub tinted and edged in the accent."""
    x, y = corner
    canv.setLineWidth(LINE_WIDTH)
    canv.setFillColor(HexColor(ink("info_soft" if hub else "bg")))
    canv.setStrokeColor(HexColor(ink("accent" if hub else "ink_mute")))
    if box.decision:
        path = canv.beginPath()
        path.moveTo(x + box.width / 2, y)
        path.lineTo(x + box.width, y + box.height / 2)
        path.lineTo(x + box.width / 2, y + box.height)
        path.lineTo(x, y + box.height / 2)
        path.close()
        canv.drawPath(path, stroke=1, fill=1)
    else:
        canv.rect(x, y, box.width, box.height, stroke=1, fill=1)
    face = (HUB_FACE if box.bold else BOX_FACE, BOX_POINTS)
    _lettering(canv, box.lines, (x + box.width / 2, y + box.height / 2), face, "ink")


def _head(canv: Canvas, tip: tuple[float, float], back: tuple[float, float]) -> None:
    """Fill the arrowhead whose point is ``tip``, aimed along the segment from ``back``."""
    run_x = tip[0] - back[0]
    run_y = tip[1] - back[1]
    length = math.hypot(run_x, run_y) or 1.0
    unit_x = run_x / length
    unit_y = run_y / length
    base_x = tip[0] - unit_x * ARROW_LENGTH
    base_y = tip[1] - unit_y * ARROW_LENGTH
    path = canv.beginPath()
    path.moveTo(*tip)
    path.lineTo(base_x - unit_y * ARROW_HALF, base_y + unit_x * ARROW_HALF)
    path.lineTo(base_x + unit_y * ARROW_HALF, base_y - unit_x * ARROW_HALF)
    path.close()
    canv.drawPath(path, stroke=0, fill=1)


def draw_arrow(
    canv: Canvas,
    points: Sequence[tuple[float, float]],
    *,
    dotted: bool = False,
    head: bool = True,
) -> None:
    """Stroke the line through ``points``, dashed when ``dotted``, with a head at its last point."""
    canv.setLineWidth(LINE_WIDTH)
    canv.setStrokeColor(HexColor(ink("ink_mute")))
    canv.setFillColor(HexColor(ink("ink_mute")))
    canv.setDash(list(ARROW_DASH) if dotted else [])
    path = canv.beginPath()
    path.moveTo(*points[0])
    for point in points[1:]:
        path.lineTo(*point)
    canv.drawPath(path, stroke=1, fill=0)
    canv.setDash([])
    if head:
        _head(canv, points[-1], points[-2])


def draw_note(canv: Canvas, lines: Sequence[str], centre: tuple[float, float]) -> None:
    """Draw the arrow label ``lines`` centred on ``centre`` over a patch of page ground."""
    wide, tall = note_size(lines)
    canv.setFillColor(HexColor(ink("bg")))
    canv.rect(centre[0] - wide / 2, centre[1] - tall / 2, wide, tall, stroke=0, fill=1)
    _lettering(canv, lines, centre, (NOTE_FACE, NOTE_POINTS), "ink_mute")


def _marker(canv: Canvas, text: str, baseline: float) -> None:
    """Draw the continuation ``text`` at ``baseline`` in the arrow label face."""
    canv.setFont(NOTE_FACE, NOTE_POINTS)
    canv.setFillColor(HexColor(ink("ink_mute")))
    canv.drawString(0, baseline, text)


@dataclass(frozen=True)
class Spoke:
    """One butterfly arrow: the box at its far end, its label lines, and whether it is dotted."""

    box: NodeBox
    note: tuple[str, ...]
    dotted: bool


@dataclass(frozen=True)
class Columns:
    """The widths of one left column, left gap, hub, right gap and one right column, and each side's column count."""

    left: float
    left_gap: float
    hub: float
    right_gap: float
    right: float
    left_stub: float
    left_count: int = 1
    right_count: int = 1

    @property
    def width(self) -> float:
        """Return the butterfly's whole width."""
        return (
            (self.left + self.left_gap) * self.left_count
            + self.hub
            + (self.right_gap + self.right) * self.right_count
        )


def _stack_height(spokes: Sequence[Spoke]) -> float:
    """Return the height of ``spokes`` stacked with ``ROW_GAP`` between them."""
    if not spokes:
        return 0.0
    return sum(spoke.box.height for spoke in spokes) + ROW_GAP * (len(spokes) - 1)


def _halves(
    spokes: Sequence[Spoke], count: int
) -> list[tuple[Sequence[Spoke], Sequence[Spoke]]]:
    """Return ``spokes`` cut into at most ``count`` columns in reading order, each split above and below the spine."""
    if not spokes:
        return []
    rows = math.ceil(len(spokes) / count)
    columns: list[tuple[Sequence[Spoke], Sequence[Spoke]]] = []
    for start in range(0, len(spokes), rows):
        column = spokes[start : start + rows]
        above = _cut(column)
        columns.append((column[:above], column[above:]))
    return columns


def _cut(column: Sequence[Spoke]) -> int:
    """Return how many boxes of ``column`` stand above the spine so both stacks come nearest equal height."""
    count = len(column)
    whole = sum(spoke.box.height for spoke in column)
    best = (math.inf, 0)
    held = 0.0
    for cut in range(count + 1):
        top = held + ROW_GAP * (cut - 1) if cut else 0.0
        bottom = whole - held + ROW_GAP * (count - cut - 1) if cut < count else 0.0
        best = min(best, (max(top, bottom), -cut))
        if cut < count:
            held += column[cut].box.height
    return -best[1]


def _side_height(spokes: Sequence[Spoke], count: int) -> float:
    """Return the height ``spokes`` take in ``count`` columns, each column split round ``SPINE_GAP`` past one column."""
    if count <= 1:
        return _stack_height(spokes)
    return max(
        (
            2 * max(_stack_height(above), _stack_height(below)) + SPINE_GAP
            for above, below in _halves(spokes, count)
        ),
        default=0.0,
    )


def _fitting(spokes: Sequence[Spoke], room: float, count: int = 1) -> int:
    """Return how many leading ``spokes`` fit within ``room`` when they stand in ``count`` columns."""
    if count > 1:
        for fitted in range(len(spokes), 0, -1):
            if _side_height(spokes[:fitted], count) <= room:
                return fitted
        return 0
    used = -ROW_GAP
    for fitted, spoke in enumerate(spokes):
        used += spoke.box.height + ROW_GAP
        if used > room:
            return fitted
    return len(spokes)


def _stacked(spokes: Sequence[Spoke], top: float) -> list[tuple[Spoke, float]]:
    """Return each of ``spokes`` with its box centre, stacked down from ``top``."""
    placed: list[tuple[Spoke, float]] = []
    for spoke in spokes:
        placed.append((spoke, top - spoke.box.height / 2))
        top -= spoke.box.height + ROW_GAP
    return placed


def _placed_columns(
    spokes: Sequence[Spoke], count: int, area: float
) -> list[list[tuple[Spoke, float]]]:
    """Return each column of ``spokes`` with every box centre, the spine at half ``area`` past one column."""
    if count <= 1:
        return [_stacked(spokes, area - (area - _stack_height(spokes)) / 2)]
    spine = area / 2
    return [
        _stacked(above, spine + SPINE_GAP / 2 + _stack_height(above))
        + _stacked(below, spine - SPINE_GAP / 2)
        for above, below in _halves(spokes, count)
    ]


def _bus(canv: Canvas, x: float, rows: Sequence[float]) -> None:
    """Stroke the upright line at ``x`` that joins the highest and lowest of ``rows``."""
    low, high = min(rows), max(rows)
    if high > low:
        draw_arrow(canv, ((x, low), (x, high)), head=False)


class ButterflyDrawing(Flowable):
    """One part of a butterfly, which splits between rows where it runs past the frame."""

    def __init__(
        self,
        form: str,
        hub: NodeBox,
        sides: tuple[tuple[Spoke, ...], tuple[Spoke, ...]],
        columns: Columns,
        part: int = 1,
        *,
        continued: bool = False,
        continues: bool = False,
    ) -> None:
        """Hold the ``hub``, the left and right ``sides``, the shared ``columns`` and this part's place."""
        super().__init__()
        self.form = form
        self.hub = hub
        self.left, self.right = sides
        self.columns = columns
        self.part = part
        self.continued = continued
        self.continues = continues

    def _area(self) -> float:
        """Return the height of this part's boxes and arrows."""
        return max(
            _side_height(self.left, self.columns.left_count),
            _side_height(self.right, self.columns.right_count),
            self.hub.height,
        )

    def _markers(self, *, continues: bool) -> float:
        """Return the height the continuation lines take."""
        return MARKER_HEIGHT * (int(self.continued) + int(continues))

    def wrap(self, aW: float, aH: float) -> tuple[float, float]:
        """Return the width ``columns`` sets and the height of every row and marker."""
        del aW, aH
        self.width = self.columns.width
        self.height = self._area() + self._markers(continues=self.continues)
        return self.width, self.height

    def split(self, aW: float, aH: float, /) -> list[Flowable]:
        """Return the rows that fit ``aH`` as one part and the rest as the next, else no part."""
        del aW
        room = aH - self._markers(continues=True)
        left_rows = _fitting(self.left, room, self.columns.left_count)
        right_rows = _fitting(self.right, room, self.columns.right_count)
        whole = left_rows == len(self.left) and right_rows == len(self.right)
        if whole or self.hub.height > room or left_rows + right_rows == 0:
            return []
        first = (self.left[:left_rows], self.right[:right_rows])
        rest = (self.left[left_rows:], self.right[right_rows:])
        return [
            ButterflyDrawing(
                self.form,
                self.hub,
                first,
                self.columns,
                self.part,
                continued=self.continued,
                continues=True,
            ),
            ButterflyDrawing(
                self.form, self.hub, rest, self.columns, self.part + 1, continued=True
            ),
        ]

    def draw(self) -> None:
        """Draw the continuation lines, then this part's boxes and arrows as one form."""
        canv = self.canv
        area = self._area()
        floor_y = MARKER_HEIGHT if self.continues else 0.0
        if self.continued:
            _marker(canv, CONTINUED, floor_y + area + MARKER_GAP)
        if self.continues:
            _marker(canv, CONTINUES, MARKER_GAP / 2)
        name = f"{self.form}_{self.part}"
        canv.beginForm(name, 0, 0, self.width, area)
        self._draw_area(canv, area)
        canv.endForm()
        canv.saveState()
        canv.translate(0, floor_y)
        canv.doForm(name)
        canv.restoreState()

    def _draw_area(self, canv: Canvas, area: float) -> None:
        """Draw the hub, each left box with its arrow in, and each right box with its arrow out."""
        columns = self.columns
        hub_x = (columns.left + columns.left_gap) * columns.left_count
        hub_y = area / 2
        draw_box(canv, self.hub, (hub_x, hub_y - self.hub.height / 2), hub=True)
        if self.left:
            self._draw_left(canv, area, hub_x)
        if self.right:
            self._draw_right(canv, area, hub_x + columns.hub)

    def _draw_left(self, canv: Canvas, area: float, hub_x: float) -> None:
        """Draw each left column's boxes and stubs, its upright line, and the spine into the hub at ``hub_x``."""
        columns = self.columns
        hub_y = area / 2
        placed = _placed_columns(self.left, columns.left_count, area)
        buses: list[float] = []
        for slot, column in enumerate(placed, start=columns.left_count - len(placed)):
            edge = slot * (columns.left + columns.left_gap) + columns.left
            bus = edge + columns.left_stub
            for spoke, row in column:
                corner = (edge - spoke.box.width, row - spoke.box.height / 2)
                draw_box(canv, spoke.box, corner)
                stub = ((edge, row), (bus, row))
                draw_arrow(canv, stub, dotted=spoke.dotted, head=False)
                self._note(canv, spoke, (edge + bus) / 2, row)
            _bus(canv, bus, [*(row for _spoke, row in column), hub_y])
            buses.append(bus)
        draw_arrow(canv, ((buses[0], hub_y), (hub_x, hub_y)))

    def _draw_right(self, canv: Canvas, area: float, start: float) -> None:
        """Draw the spine out of the hub at ``start``, then each right column's upright line, arrows and boxes."""
        columns = self.columns
        hub_y = area / 2
        placed = _placed_columns(self.right, columns.right_count, area)
        pitch = columns.right_gap + columns.right
        last_bus = start + (len(placed) - 1) * pitch + STUB_LENGTH
        draw_arrow(canv, ((start, hub_y), (last_bus, hub_y)), head=False)
        for slot, column in enumerate(placed):
            bus = start + slot * pitch + STUB_LENGTH
            ends = start + slot * pitch + columns.right_gap
            _bus(canv, bus, [*(row for _spoke, row in column), hub_y])
            for spoke, row in column:
                draw_box(canv, spoke.box, (ends, row - spoke.box.height / 2))
                draw_arrow(canv, ((bus, row), (ends, row)), dotted=spoke.dotted)
                self._note(canv, spoke, (bus + ends) / 2, row)

    @staticmethod
    def _note(canv: Canvas, spoke: Spoke, middle: float, row: float) -> None:
        """Draw ``spoke``'s label just above its arrow at ``middle``, when it has one."""
        if spoke.note:
            tall = note_size(spoke.note)[1]
            draw_note(canv, spoke.note, (middle, row + tall / 2 + LINE_WIDTH))


def _natural(
    links: Sequence[tuple[str, str, bool]], decisions: frozenset[str]
) -> float:
    """Return the widest box ``links`` need with no label wrapped."""
    return max(
        (
            node_box(node, math.inf, decision=node in decisions).width
            for node, _label, _dotted in links
        ),
        default=0.0,
    )


def _side_rooms(spare: float, left: float, right: float) -> tuple[float, float]:
    """Return the room each side column takes of ``spare``, neither more than it needs."""
    if left + right <= spare:
        return left, right
    half = spare / 2
    if left <= half:
        return left, spare - left
    if right <= half:
        return spare - right, right
    return half, half


def _spokes(
    links: Sequence[tuple[str, str, bool]], room: float, decisions: frozenset[str]
) -> tuple[Spoke, ...]:
    """Return one ``Spoke`` per link, its box wrapped to ``room``."""
    return tuple(
        Spoke(
            node_box(node, room, decision=node in decisions), note_lines(label), dotted
        )
        for node, label, dotted in links
    )


def butterfly(
    form: str,
    hub: str,
    sides: tuple[Sequence[tuple[str, str, bool]], Sequence[tuple[str, str, bool]]],
    room: float,
    decisions: frozenset[str],
) -> ButterflyDrawing:
    """Return ``hub``'s butterfly: the first side's boxes point into it, and it points to the second side's."""
    inward, outward = sides
    hub_box = node_box(hub, room * HUB_SHARE, decision=hub in decisions, bold=True)
    left_notes = [note_size(note_lines(label))[0] for _node, label, _d in inward]
    right_notes = [note_size(note_lines(label))[0] for _node, label, _d in outward]
    left_stub = max([STUB_LENGTH, *(wide + 2 * LABEL_PAD for wide in left_notes)])
    right_run = max(
        [RUN_LENGTH, *(wide + ARROW_LENGTH + LABEL_PAD for wide in right_notes)]
    )
    left_gap = left_stub + RUN_LENGTH if inward else 0.0
    right_gap = STUB_LENGTH + right_run if outward else 0.0
    spare = room - hub_box.width - left_gap - right_gap
    left_room, right_room = _side_rooms(
        spare, _natural(inward, decisions), _natural(outward, decisions)
    )
    left = _spokes(inward, left_room, decisions)
    right = _spokes(outward, right_room, decisions)
    columns = Columns(
        left=max((spoke.box.width for spoke in left), default=0.0),
        left_gap=left_gap,
        hub=hub_box.width,
        right_gap=right_gap,
        right=max((spoke.box.width for spoke in right), default=0.0),
        left_stub=left_stub,
    )
    standing = ButterflyDrawing(form, hub_box, (left, right), columns)
    tall = max(_stack_height(left), _stack_height(right), hub_box.height)
    if tall <= columns.width:
        return standing
    shortest = _shortest_sides(
        sides, (left_gap, right_gap), room - hub_box.width, decisions
    )
    if shortest is None or max(shortest.height, hub_box.height) >= tall:
        return standing
    wrapped = Columns(
        left=max((spoke.box.width for spoke in shortest.left), default=0.0),
        left_gap=left_gap,
        hub=hub_box.width,
        right_gap=right_gap,
        right=max((spoke.box.width for spoke in shortest.right), default=0.0),
        left_stub=left_stub,
        left_count=shortest.counts[0],
        right_count=shortest.counts[1],
    )
    return ButterflyDrawing(form, hub_box, (shortest.left, shortest.right), wrapped)


@dataclass(frozen=True)
class _Sides:
    """Both butterfly sides' spokes, each side's column count, and the height they take."""

    left: tuple[Spoke, ...]
    right: tuple[Spoke, ...]
    counts: tuple[int, int]
    height: float


def _shortest_sides(
    sides: tuple[Sequence[tuple[str, str, bool]], Sequence[tuple[str, str, bool]]],
    gaps: tuple[float, float],
    room: float,
    decisions: frozenset[str],
) -> _Sides | None:
    """Return the column counts that make both ``sides`` shortest within ``room``, the fewest columns breaking a tie."""
    inward, outward = sides
    naturals = (_natural(inward, decisions), _natural(outward, decisions))
    best: _Sides | None = None
    for left_count in range(1, max(len(inward), 1) + 1):
        for right_count in range(1, max(len(outward), 1) + 1):
            spare = room - left_count * gaps[0] - right_count * gaps[1]
            left_room, right_room = _side_rooms(
                spare, left_count * naturals[0], right_count * naturals[1]
            )
            wraps = (left_room / left_count, right_room / right_count)
            narrow = [
                bool(links) and wrap < min(natural, BOX_WRAPS[-1])
                for links, wrap, natural in zip(sides, wraps, naturals, strict=True)
            ]
            if narrow[0] and right_count == 1:
                return best
            if any(narrow):
                break
            left = _spokes(inward, wraps[0], decisions)
            right = _spokes(outward, wraps[1], decisions)
            height = max(
                _side_height(left, left_count), _side_height(right, right_count)
            )
            if best is None or (height, left_count + right_count) < (
                best.height,
                sum(best.counts),
            ):
                best = _Sides(left, right, (left_count, right_count), height)
    return best


@dataclass(frozen=True)
class Route:
    """One placed arrow: its points from tail to head, its label and label centre, and its dash."""

    points: tuple[tuple[float, float], ...]
    note: tuple[str, ...]
    note_at: tuple[float, float]
    dotted: bool


@dataclass(frozen=True)
class Layout:
    """A placed layered diagram: each box with its lower left corner, each route, and its size."""

    boxes: tuple[tuple[NodeBox, tuple[float, float]], ...]
    routes: tuple[Route, ...]
    width: float
    height: float


def _back_edges(count: int, arcs: Sequence[tuple[int, int]]) -> set[int]:
    """Return the indices of ``arcs`` that close a loop in a depth-first walk from each node in order."""
    outgoing: dict[int, list[tuple[int, int]]] = {}
    for index, (tail, head) in enumerate(arcs):
        outgoing.setdefault(tail, []).append((head, index))
    state = [UNSEEN] * count
    flipped: set[int] = set()
    for root in range(count):
        if state[root] != UNSEEN:
            continue
        state[root] = OPEN
        stack = [(root, iter(outgoing.get(root, [])))]
        while stack:
            node, pending = stack[-1]
            for head, index in pending:
                if state[head] == OPEN:
                    flipped.add(index)
                elif state[head] == UNSEEN:
                    state[head] = OPEN
                    stack.append((head, iter(outgoing.get(head, []))))
                    break
            else:
                state[node] = CLOSED
                stack.pop()
    return flipped


def _ranks(count: int, arcs: Sequence[tuple[int, int]]) -> list[int]:
    """Return each node's layer: its longest path from a source, each source beside its nearest target."""
    incoming = [0] * count
    targets: dict[int, list[int]] = {}
    for tail, head in arcs:
        incoming[head] += 1
        targets.setdefault(tail, []).append(head)
    rank = [0] * count
    waiting = list(incoming)
    ready = [node for node in range(count) if not incoming[node]]
    while ready:
        node = ready.pop(0)
        for head in targets.get(node, []):
            rank[head] = max(rank[head], rank[node] + 1)
            waiting[head] -= 1
            if not waiting[head]:
                ready.append(head)
    for node in range(count):
        if not incoming[node] and node in targets:
            rank[node] = min(rank[head] for head in targets[node]) - 1
    return rank


def _inversions(values: Sequence[int]) -> int:
    """Return how many pairs in ``values`` stand in decreasing order."""
    tree = [0] * (max(values, default=0) + 2)
    count = 0
    for seen, value in enumerate(values):
        index = value + 1
        not_above = 0
        while index > 0:
            not_above += tree[index]
            index -= index & -index
        count += seen - not_above
        index = value + 1
        while index < len(tree):
            tree[index] += 1
            index += index & -index
    return count


def _crossings(layers: Sequence[list[int]], below: dict[int, list[int]]) -> int:
    """Return how many segment pairs cross between every two neighbouring layers."""
    total = 0
    for upper_layer, lower_layer in zip(layers, layers[1:], strict=False):
        place = {node: position for position, node in enumerate(lower_layer)}
        ends = sorted(
            (top, place[bottom])
            for top, node in enumerate(upper_layer)
            for bottom in below.get(node, [])
        )
        total += _inversions([bottom for _top, bottom in ends])
    return total


def _barycentre(linked: Sequence[int], place: dict[int, int], fallback: int) -> float:
    """Return the centre of the ``linked`` positions in ``place``, else ``fallback``."""
    spots = [place[node] for node in linked if node in place]
    count = len(spots)
    return sum(spots) / count if count else float(fallback)


def _order(layers: list[list[int]], chains: Sequence[list[int]]) -> None:
    """Reorder each layer in place by its neighbours, keeping the order with the fewest crossings."""
    above: dict[int, list[int]] = {}
    below: dict[int, list[int]] = {}
    for chain in chains:
        for upper, lower in zip(chain, chain[1:], strict=False):
            below.setdefault(upper, []).append(lower)
            above.setdefault(lower, []).append(upper)
    best = [list(layer) for layer in layers]
    fewest = _crossings(layers, below)
    for sweep in range(ORDER_SWEEPS):
        downward = sweep % 2 == 0
        steps = range(1, len(layers)) if downward else range(len(layers) - 2, -1, -1)
        for step in steps:
            fixed = layers[step - 1] if downward else layers[step + 1]
            place = {node: position for position, node in enumerate(fixed)}
            linked = above if downward else below
            keys = {
                node: _barycentre(linked.get(node, []), place, position)
                for position, node in enumerate(layers[step])
            }
            layers[step].sort(key=keys.__getitem__)
        crossed = _crossings(layers, below)
        if crossed < fewest:
            fewest = crossed
            best = [list(layer) for layer in layers]
    layers[:] = best


def _isotonic(values: Sequence[float]) -> list[float]:
    """Return the non-decreasing sequence nearest ``values`` in squared distance, by pooling adjacent violators."""
    blocks: list[list[float]] = []
    for value in values:
        blocks.append([value, 1.0])
        while len(blocks) > 1 and blocks[-2][0] > blocks[-1][0]:
            upper_level, upper_weight = blocks.pop()
            lower_level, lower_weight = blocks.pop()
            weight = lower_weight + upper_weight
            pooled = lower_level * lower_weight + upper_level * upper_weight
            blocks.append([pooled / weight, weight])
    fitted: list[float] = []
    for level, weight in blocks:
        fitted.extend([level] * int(weight))
    return fitted


def _gap(first: int, second: int, real: int) -> float:
    """Return the gap between neighbours ``first`` and ``second``, narrower beside a placeholder."""
    return NODE_GAP if first < real and second < real else DUMMY_GAP


def _pack(
    layer: Sequence[int],
    wanted: Sequence[float],
    across: Sequence[float],
    real: int,
    centre: list[float],
) -> None:
    """Set the ``centre`` of each node of ``layer`` nearest ``wanted``, keeping its order and gaps."""
    offsets: list[float] = []
    reach = 0.0
    for position, node in enumerate(layer):
        if position:
            previous = layer[position - 1]
            reach += (across[previous] + across[node]) / 2 + _gap(previous, node, real)
        offsets.append(reach)
    shifted = [want - offset for want, offset in zip(wanted, offsets, strict=True)]
    for node, level, offset in zip(layer, _isotonic(shifted), offsets, strict=True):
        centre[node] = level + offset


def _place(
    layers: Sequence[list[int]],
    chains: Sequence[list[int]],
    across: Sequence[float],
    real: int,
) -> list[float]:
    """Return each node's centre across its layer, drawn toward its neighbours with no overlap."""
    neighbours: dict[int, list[int]] = {}
    for chain in chains:
        for upper, lower in zip(chain, chain[1:], strict=False):
            neighbours.setdefault(upper, []).append(lower)
            neighbours.setdefault(lower, []).append(upper)
    centre = [0.0] * len(across)
    for layer in layers:
        _pack(layer, [0.0] * len(layer), across, real, centre)
    for _round in range(PLACE_ROUNDS):
        for layer in [*layers, *layers[::-1]]:
            wanted: list[float] = []
            for node in layer:
                near = neighbours.get(node, [])
                count = len(near)
                total = sum(centre[other] for other in near)
                wanted.append(total / count if count else centre[node])
            _pack(layer, wanted, across, real, centre)
    low = min(
        (centre[node] - across[node] / 2 for layer in layers for node in layer),
        default=0.0,
    )
    return [level - low for level in centre]


def _spread(count: int, span: float, decision: bool) -> list[float]:
    """Return ``count`` port offsets centred on a box side ``span`` points long."""
    if decision or count < 2:
        return [0.0] * count
    step = min(PORT_STEP, (span - 2 * PORT_INSET) / (count - 1))
    return [(slot - (count - 1) / 2) * step for slot in range(count)]


def _overlaps(
    first: tuple[tuple[float, float], tuple[float, float]],
    second: tuple[tuple[float, float], tuple[float, float]],
) -> bool:
    """Return whether two rectangles, each a centre and a half size, overlap."""
    (x1, y1), (w1, h1) = first
    (x2, y2), (w2, h2) = second
    return abs(x1 - x2) < w1 + w2 and abs(y1 - y2) < h1 + h2


@dataclass(frozen=True)
class _Plan:
    """A layered diagram's layer for each node, its layers, each arc's chain of nodes, and its flipped arcs."""

    layer_of: list[int]
    layers: list[list[int]]
    chains: list[list[int]]
    flipped: set[int]


def _plan(count: int, flows: Sequence[tuple[int, int]]) -> _Plan:
    """Return the layers of ``count`` nodes joined by ``flows``, a placeholder node in each layer an arrow skips."""
    flipped = _back_edges(count, flows)
    arcs = [
        (head, tail) if index in flipped else (tail, head)
        for index, (tail, head) in enumerate(flows)
    ]
    rank = _ranks(count, arcs)
    layer_of = list(rank)
    chains: list[list[int]] = []
    for tail, head in arcs:
        chain = [tail]
        for step in range(rank[tail] + 1, rank[head]):
            layer_of.append(step)
            chain.append(len(layer_of) - 1)
        chain.append(head)
        chains.append(chain)
    layers: list[list[int]] = [[] for _ in range(max(layer_of, default=0) + 1)]
    for node, layer in enumerate(layer_of):
        layers[layer].append(node)
    return _Plan(layer_of, layers, chains, flipped)


@dataclass(frozen=True)
class _Placed:
    """Every node's size and centre along and across the layers, and where its layer starts and ends."""

    along: list[float]
    across: list[float]
    middle: list[float]
    level: list[float]
    start: list[float]
    end: list[float]


def _channels(
    plan: _Plan,
    flows: Sequence[tuple[int, int, tuple[str, ...], bool]],
    horizontal: bool,
) -> list[float]:
    """Return the gap after each layer, widened to stack every arrow label set in it."""
    channel = [LAYER_GAP] * max(len(plan.layers) - 1, 0)
    for index, chain in enumerate(plan.chains):
        wide, tall = note_size(flows[index][2])
        if wide:
            first = plan.layer_of[chain[-2] if index in plan.flipped else chain[0]]
            channel[first] += (wide if horizontal else tall) + 2 * LABEL_PAD
    return channel


def _breadth(layer: Sequence[int], across: Sequence[float], real: int) -> float:
    """Return the room ``layer`` needs across, its nodes side by side with their gaps."""
    total = 0.0
    for position, node in enumerate(layer):
        total += across[node]
        if position:
            total += _gap(layer[position - 1], node, real)
    return total


def _fits_page(
    size: tuple[float, float], frame: tuple[float, float], floor: float
) -> bool:
    """Return whether a drawing of ``size`` fits ``frame`` with labels of ``floor`` points or more."""
    wide, tall = size
    return (
        wide * floor <= frame[0] * BOX_POINTS and tall * floor <= frame[1] * BOX_POINTS
    )


def _to_page(
    point: tuple[float, float], horizontal: bool, size: tuple[float, float]
) -> tuple[float, float]:
    """Return the page position of ``point``, given along and across the layers of a drawing ``size``."""
    along, across = point
    return (along, size[1] - across) if horizontal else (across, size[1] - along)


def _routes(
    plan: _Plan,
    flows: Sequence[tuple[int, int, tuple[str, ...], bool]],
    boxes: Sequence[NodeBox],
    placed: _Placed,
    horizontal: bool,
) -> list[Route]:
    """Return one ``Route`` per flow, run along each layer and slanted between layers, labels kept clear."""
    leaving: dict[int, list[int]] = {}
    arriving: dict[int, list[int]] = {}
    for index, chain in enumerate(plan.chains):
        leaving.setdefault(chain[0], []).append(index)
        arriving.setdefault(chain[-1], []).append(index)
    ports: dict[tuple[int, int], float] = {}
    for end, groups, neighbour in ((0, leaving, 1), (1, arriving, -2)):
        for node, indices in groups.items():
            ranked = sorted(
                (placed.level[plan.chains[index][neighbour]], index)
                for index in indices
            )
            span = boxes[node].height if horizontal else boxes[node].width
            offsets = _spread(len(ranked), span, boxes[node].decision)
            for (_level, index), offset in zip(ranked, offsets, strict=True):
                ports[index, end] = offset
    paths: list[list[tuple[float, float]]] = []
    for index, chain in enumerate(plan.chains):
        path = _path(chain, (ports[index, 0], ports[index, 1]), placed)
        if index in plan.flipped:
            path.reverse()
        paths.append(path)
    taken = [
        (
            (placed.middle[node], placed.level[node]),
            (placed.along[node] / 2, placed.across[node] / 2),
        )
        for node in range(len(boxes))
    ]
    taken += [(path[-1], (ARROW_LENGTH, ARROW_LENGTH)) for path in paths]
    routes: list[Route] = []
    for index, path in enumerate(paths):
        note = flows[index][2]
        spot = _note_spot((path[1], path[2]), note, taken, horizontal)
        routes.append(Route(tuple(path), note, spot, flows[index][3]))
    return routes


def _path(
    chain: Sequence[int], ports: tuple[float, float], placed: _Placed
) -> list[tuple[float, float]]:
    """Return a chain's points: straight along every layer it crosses, slanted only in the gaps between."""
    tail, head = chain[0], chain[-1]
    leave = placed.middle[tail] + placed.along[tail] / 2
    enter = placed.middle[head] - placed.along[head] / 2
    out_level = placed.level[tail] + ports[0]
    in_level = placed.level[head] + ports[1]
    points = [
        (leave, out_level),
        (max(placed.end[tail], leave + 2 * ARROW_LENGTH), out_level),
    ]
    for node in chain[1:-1]:
        points.append((placed.start[node], placed.level[node]))
        points.append((placed.end[node], placed.level[node]))
    points.append((min(placed.start[head], enter - 2 * ARROW_LENGTH), in_level))
    points.append((enter, in_level))
    return points


def _stretched(
    boxes: Sequence[NodeBox], chains: Sequence[list[int]], horizontal: bool
) -> list[NodeBox]:
    """Return ``boxes``, each side lengthened until its arrow ends stand ``PORT_STEP`` apart."""
    ends = [[0, 0] for _ in boxes]
    for chain in chains:
        ends[chain[0]][0] += 1
        ends[chain[-1]][1] += 1
    out: list[NodeBox] = []
    for box, (leaving, arriving) in zip(boxes, ends, strict=True):
        need = (max(leaving, arriving) - 1) * PORT_STEP + 2 * PORT_INSET
        if box.decision:
            out.append(box)
        elif horizontal:
            out.append(NodeBox(box.lines, box.width, max(box.height, need)))
        else:
            out.append(NodeBox(box.lines, max(box.width, need), box.height))
    return out


def _note_spot(
    segment: tuple[tuple[float, float], tuple[float, float]],
    note: tuple[str, ...],
    taken: list[tuple[tuple[float, float], tuple[float, float]]],
    horizontal: bool,
) -> tuple[float, float]:
    """Return the first spot along ``segment`` where ``note`` clears every rectangle in ``taken``."""
    start, end = segment
    wide, tall = note_size(note)
    half = (wide / 2, tall / 2) if horizontal else (tall / 2, wide / 2)
    spots = [
        (start[0] + share * (end[0] - start[0]), start[1] + share * (end[1] - start[1]))
        for share in LABEL_SPOTS
    ]
    if not note:
        return spots[0]
    for spot in spots:
        if not any(_overlaps((spot, half), other) for other in taken):
            taken.append((spot, half))
            return spot
    taken.append((spots[0], half))
    return spots[0]


def _loops(
    loops: Sequence[tuple[int, int, tuple[str, ...], bool]],
    boxes: Sequence[NodeBox],
    placed: _Placed,
    horizontal: bool,
) -> list[Route]:
    """Return one ``Route`` per arrow from a box to itself, looped out past the box's far side."""
    routes: list[Route] = []
    turns: dict[int, int] = {}
    for node, _target, note, dotted in loops:
        turns[node] = turns.get(node, 0) + 1
        box = boxes[node]
        reach = (box.width if horizontal else box.height) / 4
        edge = placed.level[node] + (box.height if horizontal else box.width) / 2
        far = edge + LOOP_SPAN * turns[node]
        middle = placed.middle[node]
        points = (
            (middle - reach, edge),
            (middle - reach, far),
            (middle + reach, far),
            (middle + reach, edge),
        )
        wide, tall = note_size(note)
        depth = tall if horizontal else wide
        spot = (middle, far + depth / 2 + LABEL_PAD)
        routes.append(Route(points, note, spot, dotted))
    return routes


def layered(
    diagram: Diagram,
    horizontal: bool,
    wrap: float,
    fit: tuple[tuple[float, float], float],
) -> Layout | None:
    """Return ``diagram`` in layers, left to right when ``horizontal``, or None when it cannot fit readably."""
    frame, floor = fit
    names = list(diagram.nodes)
    number = {name: index for index, name in enumerate(names)}
    links = [
        (number[source], number[target], note_lines(label), dotted)
        for source, target, label, dotted in diagram.edges
    ]
    flows = [link for link in links if link[0] != link[1]]
    loops = [link for link in links if link[0] == link[1]]
    boxes = [node_box(name, wrap, decision=name in diagram.decisions) for name in names]
    loop_room = [0.0] * len(names)
    for node, _target, note, _dotted in loops:
        wide, tall = note_size(note)
        loop_room[node] += LOOP_SPAN + (tall if horizontal else wide) + LABEL_PAD
    plan = _plan(len(names), [(tail, head) for tail, head, _note, _dotted in flows])
    boxes = _stretched(boxes, plan.chains, horizontal)
    dummies = len(plan.layer_of) - len(names)
    along = [box.width if horizontal else box.height for box in boxes]
    across = [
        (box.height if horizontal else box.width) + 2 * room
        for box, room in zip(boxes, loop_room, strict=True)
    ]
    along += [0.0] * dummies
    across += [DUMMY_SPAN] * dummies
    channel = _channels(plan, flows, horizontal)
    extent = [
        max((along[node] for node in layer), default=0.0) for layer in plan.layers
    ]
    length = sum(extent) + sum(channel)
    breadth = max(
        (_breadth(layer, across, len(names)) for layer in plan.layers), default=0.0
    )
    bound = (length, breadth) if horizontal else (breadth, length)
    if not _fits_page(bound, frame, floor):
        return None
    _order(plan.layers, plan.chains)
    level = _place(plan.layers, plan.chains, across, len(names))
    starts: list[float] = []
    cursor = 0.0
    for index, size in enumerate(extent):
        starts.append(cursor)
        cursor += size + (channel[index] if index < len(channel) else 0.0)
    middle = [starts[layer] + extent[layer] / 2 for layer in plan.layer_of]
    deep = max(
        (level[node] + across[node] / 2 for node in range(len(level))), default=0.0
    )
    size_on_page = (cursor, deep) if horizontal else (deep, cursor)
    if not _fits_page(size_on_page, frame, floor):
        return None
    start = [starts[layer] for layer in plan.layer_of]
    end = [starts[layer] + extent[layer] for layer in plan.layer_of]
    placed = _Placed(along, across, middle, level, start, end)
    routes = _routes(plan, flows, boxes, placed, horizontal)
    routes += _loops(loops, boxes, placed, horizontal)
    corners: list[tuple[NodeBox, tuple[float, float]]] = []
    for index, box in enumerate(boxes):
        centre = _to_page((middle[index], level[index]), horizontal, size_on_page)
        corners.append((box, (centre[0] - box.width / 2, centre[1] - box.height / 2)))
    paged = tuple(
        Route(
            tuple(_to_page(point, horizontal, size_on_page) for point in route.points),
            route.note,
            _to_page(route.note_at, horizontal, size_on_page),
            route.dotted,
        )
        for route in routes
    )
    return Layout(tuple(corners), paged, size_on_page[0], size_on_page[1])


class LayeredDrawing(Flowable):
    """A whole layered diagram drawn at ``factor`` as one form."""

    def __init__(self, form: str, layout: Layout, factor: float) -> None:
        """Hold the form name, the placed ``layout`` and the ``factor`` it is drawn at."""
        super().__init__()
        self.form = form
        self.layout = layout
        self.factor = factor

    def wrap(self, aW: float, aH: float) -> tuple[float, float]:
        """Return the layout's size times ``factor``."""
        del aW, aH
        self.width = self.layout.width * self.factor
        self.height = self.layout.height * self.factor
        return self.width, self.height

    def draw(self) -> None:
        """Draw every route, then every box, then every arrow label, as one form."""
        canv = self.canv
        canv.beginForm(self.form, 0, 0, self.width, self.height)
        canv.scale(self.factor, self.factor)
        for route in self.layout.routes:
            draw_arrow(canv, route.points, dotted=route.dotted)
        for box, corner in self.layout.boxes:
            draw_box(canv, box, corner)
        for route in self.layout.routes:
            if route.note:
                draw_note(canv, route.note, route.note_at)
        canv.endForm()
        canv.doForm(self.form)


@dataclass(frozen=True)
class Drawing:
    """The flowables that draw one diagram, and the note a split drawing opens with."""

    parts: tuple[Flowable, ...]
    note: str


def _hub(diagram: Diagram) -> str | None:
    """Return the first box every arrow touches, when no arrow returns to its own box."""
    edges = diagram.edges
    if not edges or any(source == target for source, target, _l, _d in edges):
        return None
    touched = {name for source, target, _l, _d in edges for name in (source, target)}
    if set(diagram.nodes) - touched:
        return None
    for node in diagram.nodes:
        if all(node in (source, target) for source, target, _l, _d in edges):
            return node
    return None


def _factor(layout: Layout, frame: tuple[float, float]) -> float:
    """Return the factor that fits ``layout`` inside ``frame``, never above one."""
    return min(
        1.0, frame[0] / max(layout.width, 1.0), frame[1] / max(layout.height, 1.0)
    )


def _fan_out(diagram: Diagram, form: str, room: float) -> list[Flowable]:
    """Return one butterfly per box with arrows out, and one per box with no arrow at all."""
    parts: list[Flowable] = []
    for node in diagram.nodes:
        outward = [
            (target, label, dotted)
            for source, target, label, dotted in diagram.edges
            if source == node
        ]
        touched = any(
            node in (source, target) for source, target, _l, _d in diagram.edges
        )
        if outward or not touched:
            name = f"{form}_{len(parts) + 1}"
            parts.append(butterfly(name, node, ((), outward), room, diagram.decisions))
    return parts


def draw_diagram(
    diagram: Diagram, form: str, frame: tuple[float, float], floor: float
) -> Drawing:
    """Return ``diagram`` drawn whole and scaled to ``frame`` with labels of ``floor`` points or more, else split."""
    across = diagram.direction in ACROSS
    hub = _hub(diagram)
    if across and hub is not None:
        inward = [(s, label, dot) for s, t, label, dot in diagram.edges if t == hub]
        outward = [(t, label, dot) for s, t, label, dot in diagram.edges if s == hub]
        part = butterfly(
            f"{form}_1", hub, (inward, outward), frame[0], diagram.decisions
        )
        return Drawing((part,), "")
    for horizontal in (across, not across):
        layouts = [
            layered(diagram, horizontal, wrap, (frame, floor)) for wrap in BOX_WRAPS
        ]
        readable = [layout for layout in layouts if layout is not None]
        if readable:
            best = max(readable, key=lambda layout: _factor(layout, frame))
            whole = LayeredDrawing(f"{form}_1_1", best, _factor(best, frame))
            return Drawing((whole,), "")
    parts = _fan_out(diagram, form, frame[0])
    return Drawing(tuple(parts), SPLIT_NOTE.format(parts=len(parts)))


CHART_CHECK = "charts in frame"


def chart_name(flowable: Flowable) -> str:
    """Return a drawn chart's form name, a figure's file name, or an empty string for any other ``flowable``."""
    if isinstance(flowable, ButterflyDrawing):
        return f"{flowable.form}_{flowable.part}"
    if isinstance(flowable, LayeredDrawing):
        return flowable.form
    if isinstance(flowable, Image):
        return Path(flowable.filename).name
    return ""


def _inside(size: float, room: float) -> bool:
    return size <= room or math.isclose(size, room)


def verify_charts_fit(drawn: Sequence[DrawnChart]) -> tuple[bool, str]:
    """Return whether each of ``drawn`` stands inside its frame's room, naming the widest and the tallest."""
    if not drawn:
        return False, "no chart or figure was drawn"
    over = [
        chart
        for chart in drawn
        if not (
            _inside(chart.size[0], chart.room[0])
            and _inside(chart.size[1], chart.room[1])
        )
    ]
    widest = max(drawn, key=lambda chart: chart.size[0])
    tallest = max(drawn, key=lambda chart: chart.size[1])
    return not over, (
        f"{len(drawn)} charts and figures drawn, {len(over)} past their frame's room;"
        f" the widest, {widest.name} on page {widest.page}, {widest.size[0]:.2f} of"
        f" {widest.room[0]:.2f} points; the tallest, {tallest.name} on page"
        f" {tallest.page}, {tallest.size[1]:.2f} of {tallest.room[1]:.2f} points"
    )


def _diagram_flowables(
    block: Block, name: str, styles: dict[str, ParagraphStyle]
) -> list[object]:
    diagram = parse_mermaid(block.text)
    if not diagram.nodes:
        listing = Preformatted("\n".join(diagram.source), styles["mono"])
        return [_boxed(listing), Spacer(1, space("pad_s"))]
    drawing = draw_diagram(diagram, name, (FRAME_WIDTH, FRAME_HEIGHT), MONO_POINT_FLOOR)
    out: list[object] = []
    if drawing.note:
        out.append(Paragraph(escape(drawing.note), styles["caption"]))
    for index, part in enumerate(drawing.parts):
        if index:
            out.append(Spacer(1, space("pad_s")))
        out.append(part)
    out.append(Spacer(1, space("pad_s")))
    return out


def _figure_flowables(
    block: Block,
    doc_path: Path,
    figures_dir: Path,
    styles: dict[str, ParagraphStyle],
    statement: str = "",
) -> list[object]:
    image = Image(str(resolve_figure(block.src, figures_dir, doc_path)))
    scale = min(
        1.0,
        FRAME_WIDTH / float(image.imageWidth),
        FRAME_HEIGHT / float(image.imageHeight),
    )
    image.drawWidth = image.imageWidth * scale
    image.drawHeight = image.imageHeight * scale
    out: list[object] = [image]
    if block.text:
        image.keepWithNext = True
        caption = Paragraph(inline(block.text), styles["caption"])
        caption.keepWithNext = bool(statement)
        out.append(caption)
    if statement:
        image.keepWithNext = True
        said = Paragraph(escape(statement), styles["caption"])
        room = STATEMENT_LINES * styles["caption"].leading
        if said.wrap(FRAME_WIDTH, FRAME_HEIGHT)[1] > room:
            message = (
                f"the statement under {block.src} takes more than {STATEMENT_LINES}"
                " lines"
            )
            raise ValueError(message)
        out.append(said)
    return out


def _heading_flowable(block: Block, styles: dict[str, ParagraphStyle]) -> object:
    style = styles[HEADING_STYLES[min(block.level, max(HEADING_STYLES))]]
    if block.level not in TOC_LEVELS:
        return Paragraph(inline(block.text), style)
    entry = heading_entry(block.level, block.text)
    return Marked(
        inline(block.text),
        style,
        level=entry.level,
        label=entry.label,
        target=entry.text,
    )


def _text_flowables(block: Block, styles: dict[str, ParagraphStyle]) -> list[object]:
    if block.kind == "heading":
        return [_heading_flowable(block, styles)]
    if block.kind == "quote":
        return [Paragraph(inline(block.text), styles["quote"])]
    if block.kind == "bullet":
        return [Paragraph(inline(block.text), styles["bullet"], bulletText=BULLET)]
    return [Paragraph(inline(block.text), styles["body"])]


def _block_flowables(
    block: Block,
    row: ManifestRow,
    manual: Manual,
    styles: dict[str, ParagraphStyle],
) -> list[object]:
    if block.kind == "image":
        statement = dict(manual.statements).get(Path(block.src).name, "")
        return _figure_flowables(block, row.path, manual.figures_dir, styles, statement)
    if block.kind == "table":
        return _table_flowables(block, styles)
    if block.kind == "code":
        return _code_flowables(block, styles)
    return _text_flowables(block, styles)


def diagram_name(page: Path, ordinal: int) -> str:
    """Return the form name of the ``ordinal``-th diagram on ``page``, unique across the manual."""
    stem = re.sub(r"[^A-Za-z0-9]+", "-", f"{page.parent.name}-{page.stem}")
    return f"diagram_{stem}_{ordinal}"


def _file_flowables(
    row: ManifestRow, manual: Manual, styles: dict[str, ParagraphStyle]
) -> list[object]:
    out: list[object] = []
    drawn = 0
    for block in parse_markdown(row.path.read_text(encoding="utf-8")):
        if block.kind == "diagram":
            drawn += 1
            name = diagram_name(row.path, drawn)
            out.extend(_diagram_flowables(block, name, styles))
        else:
            out.extend(_block_flowables(block, row, manual, styles))
    return out


def body_flowables(manual: Manual, styles: dict[str, ParagraphStyle]) -> list[object]:
    """Return the flowables for every part of ``manual``, each starting a new page.

    Every part but ``FRONT_MATTER_PART`` opens on its number, its title and a ``Rule``.
    """
    palette = accessible_series()
    out: list[object] = []
    for part in manual.parts:
        out.append(PageBreak())
        if part.number != FRONT_MATTER_PART:
            out.append(Paragraph(escape(f"Part {part.number}"), styles["eyebrow"]))
            entry = part_entry(part)
            out.append(
                Marked(
                    inline(part.title),
                    styles["part"],
                    level=entry.level,
                    label=entry.label,
                    target=entry.text,
                )
            )
            out.append(Rule(palette[(part.number - 1) % len(palette)]))
        for row in manual.rows:
            if row.part == part.number:
                out.extend(_file_flowables(row, manual, styles))
    return out


def planned_entries(manual: Manual) -> list[TocEntry]:
    """Return one ``TocEntry`` per heading ``body_flowables`` marks, all on page one.

    ``part_entry`` builds a row for each part but ``FRONT_MATTER_PART``, and
    ``heading_entry`` one for each ``TOC_LEVELS`` heading ``parse_markdown`` reads.
    """
    entries: list[TocEntry] = []
    for part in manual.parts:
        if part.number != FRONT_MATTER_PART:
            entries.append(part_entry(part))
        for row in manual.rows:
            if row.part != part.number:
                continue
            entries.extend(
                heading_entry(block.level, block.text)
                for block in parse_markdown(row.path.read_text(encoding="utf-8"))
                if block.kind == "heading" and block.level in TOC_LEVELS
            )
    return entries


def manual_doc(output: Path, title: str) -> ManualDoc:
    """Return a ``ManualDoc`` titled ``title`` writing ``output``, one ``page_frame`` with ``_furniture``."""
    output.parent.mkdir(parents=True, exist_ok=True)
    doc = ManualDoc(
        str(output),
        pagesize=PAGE_SIZE,
        leftMargin=MARGIN,
        rightMargin=MARGIN,
        topMargin=MARGIN,
        bottomMargin=MARGIN,
        title=title,
    )
    frame = page_frame()
    doc.addPageTemplates([PageTemplate(id="manual", frames=[frame], onPage=_furniture)])
    return doc


def render_once(
    manual: Manual,
    entries: Sequence[TocEntry],
    output: Path,
    styles: dict[str, ParagraphStyle],
) -> ManualDoc:
    """Write ``output`` with ``entries`` as its contents, returning the ``ManualDoc`` that drew it."""
    doc = manual_doc(output, "Acervator Product Manual")
    story = _cover_flowables(manual, styles)
    story.append(PageBreak())
    story.extend(_toc_flowables(entries, styles))
    story.extend(body_flowables(manual, styles))
    doc.build(story)
    return doc


def write_page_pdf(
    page: Path, figures_dir: Path, output: Path, title: str
) -> tuple[int, list[DrawnChart]]:
    """Render the markdown file ``page`` alone to ``output``, returning its page count and each ``DrawnChart``."""
    row = ManifestRow(path=page, part=FRONT_MATTER_PART)
    manual = Manual(cover=row, rows=(row,), figures_dir=figures_dir, parts=())
    doc = manual_doc(output, title)
    doc.build(_file_flowables(row, manual, build_styles()))
    return len(PdfReader(str(output)).pages), doc.drawn


def paginate(manual: Manual, output: Path) -> ManualDoc:
    """Re-render ``output`` until each contents row names its heading's page, returning the last ``ManualDoc``, or raise past ``MAX_PASSES``."""
    styles = build_styles()
    entries = planned_entries(manual)
    plan = [(entry.level, entry.label) for entry in entries]
    for _ in range(MAX_PASSES):
        doc = render_once(manual, entries, output, styles)
        landed = doc.landed
        if [(entry.level, entry.label) for entry in landed] != plan:
            message = "the rendered headings differ from the planned contents"
            raise RuntimeError(message)
        if landed == entries:
            return doc
        entries = landed
    message = f"contents page numbers did not settle in {MAX_PASSES} passes"
    raise RuntimeError(message)


def _normalise(text: str) -> str:
    return re.sub(r"\s+", " ", text).strip()


def _pdf_page_texts(pdf_path: Path) -> list[str]:
    reader = PdfReader(str(pdf_path))
    return [page.extract_text() or "" for page in reader.pages]


def _pdf_page_prose(pdf_path: Path) -> list[tuple[str, str]]:
    """Return per page its whole text and the run of it set in a prose face.

    A code block and a mermaid fallback are set in the ``font_name`` mono family;
    every heading, paragraph, bullet, caption and table cell is not.
    """
    family = font_name("mono").split("-")[0]
    pages: list[tuple[str, str]] = []
    for page in PdfReader(str(pdf_path)).pages:
        prose: list[str] = []

        def keep(
            text: str,
            _matrix: object,
            _text_matrix: object,
            font: object,
            _points: object,
            sink: list[str] = prose,
        ) -> None:
            face = str(font.get("/BaseFont", "")) if isinstance(font, dict) else ""
            if family not in face:
                sink.append(text)

        whole = page.extract_text(visitor_text=keep) or ""
        pages.append((whole, "".join(prose)))
    return pages


def toc_row_miss(pages: Sequence[str], text: str, page: int) -> str:
    """Return why ``page`` of ``pages`` does not carry ``text``, empty when it does.

    ``fit`` cuts an over-wide contents label and marks the cut with ``ELLIPSIS``,
    so only the kept prefix is looked for.
    """
    if not 1 <= page <= len(pages):
        return f"{text!r} names page {page} of {len(pages)}"
    carried = _normalise(pages[page - 1])
    wanted = _normalise(text).removesuffix(ELLIPSIS).strip()
    if wanted and wanted not in carried:
        return (
            f"{text!r} is not on page {page}, "
            f"which carries {carried[:CARRIED_CHARS]!r}"
        )
    return ""


def _toc_page_rows(text: str) -> tuple[list[tuple[str, int]], int]:
    """Return one ``(label, page)`` per ``TocRow`` on a page, and its other lines.

    ``TocRow`` draws a label, a right-aligned page number and a dot leader, which
    ``_pdf_page_texts`` returns as three consecutive lines.
    """
    rows: list[tuple[str, int]] = []
    label = ""
    spare = 0
    for raw in text.split("\n"):
        line = raw.strip()
        if not line or TOC_DOT_RUN.match(line):
            continue
        if TOC_PAGE_NUMBER.match(line):
            if not label:
                spare += 1
                continue
            rows.append((label, int(line)))
            label = ""
            continue
        spare += 1 if label else 0
        label = line
    return rows, spare + (1 if label else 0)


def read_toc_rows(pages: Sequence[str]) -> list[tuple[str, int]]:
    """Return every contents row a written manual prints, in printed order.

    The run opens on the page whose text carries ``TOC_TITLE`` on a line of its
    own and closes at the first page that is not made of contents rows.
    """
    start = next(
        (index for index, text in enumerate(pages) if TOC_TITLE in text.split("\n")),
        -1,
    )
    if start < 0:
        return []
    rows: list[tuple[str, int]] = []
    for index in range(start, len(pages)):
        found, spare = _toc_page_rows(pages[index])
        if not found or spare > (TOC_TITLE_SPARE if index == start else TOC_SPARE):
            break
        rows.extend(found)
    return rows


def row_shows(printed: str, label: str) -> bool:
    """Return whether ``printed`` shows ``label`` whole, or cut by ``fit``."""
    shown = _normalise(printed)
    whole = _normalise(label)
    if shown.endswith(ELLIPSIS):
        return whole.startswith(shown.removesuffix(ELLIPSIS).rstrip())
    return shown == whole


def contents_misses(
    pages: Sequence[str], entries: Sequence[TocEntry]
) -> tuple[int, list[str]]:
    """Return how many rows ``read_toc_rows`` finds in ``pages``, and each miss.

    Each entry takes the next row ``row_shows`` matches, and ``toc_row_miss``
    judges the page that row names.
    """
    rows = read_toc_rows(pages)
    misses: list[str] = []
    at = 0
    for entry in entries:
        stray = at + 1 < len(rows) and not row_shows(rows[at][0], entry.label)
        if stray and row_shows(rows[at + 1][0], entry.label):
            misses.append(f"contents row {rows[at][0]!r} names no heading")
            at += 1
        if at < len(rows) and row_shows(rows[at][0], entry.label):
            miss = toc_row_miss(pages, entry.text, rows[at][1])
            if miss:
                misses.append(miss)
            at += 1
        else:
            misses.append(f"{entry.label!r} has no contents row")
    misses.extend(f"contents row {label!r} names no heading" for label, _ in rows[at:])
    return len(rows), misses


def pages_beside(pdf_path: Path) -> Path | None:
    """Return the ``PAGES_FOLDER`` beside ``pdf_path`` if it holds ``MANIFEST_FILE``."""
    folder = pdf_path.parent / PAGES_FOLDER
    return folder if (folder / MANIFEST_FILE).is_file() else None


def written_toc_misses(
    pdf_path: Path, docs_dir: Path | None = None
) -> tuple[int, list[str]]:
    """Return how many contents rows ``pdf_path`` prints, and each row or heading miss.

    ``contents_misses`` reads the headings of ``docs_dir`` or ``pages_beside``;
    with neither, ``toc_row_miss`` judges each row alone.
    """
    pages = _pdf_page_texts(pdf_path)
    source = docs_dir or pages_beside(pdf_path)
    if source is None:
        rows = read_toc_rows(pages)
        return len(rows), [
            miss for label, page in rows if (miss := toc_row_miss(pages, label, page))
        ]
    manual = load_manual(source, DEFAULT_FIGURES_DIR)
    return contents_misses(pages, planned_entries(manual))


def tab_key(label: str) -> str:
    """Return ``label`` reduced to the tab it names, with any tail parenthesis gone."""
    core = TAB_TAIL.sub("", _normalise(plain(label)))
    return TAB_WORD.sub("", core).strip().casefold()


def tab_names(docs_dir: Path) -> set[str]:
    """Return one ``tab_key`` per per-tab page under ``docs_dir``, the index apart."""
    pages = docs_dir / SUBSYSTEM_DIR
    if not pages.is_dir():
        return set()
    return {
        tab_key(first_heading(path.read_text(encoding="utf-8")))
        for path in sorted(pages.glob("*.md"))
        if path.name != MANIFEST_FILE
    }


def repeated_tab_rows(pdf_path: Path, docs_dir: Path) -> tuple[int, list[str]]:
    """Return how many contents rows ``pdf_path`` prints and which name one tab twice.

    A row counts only when ``tab_key`` puts it in ``tab_names``, so a subheading
    shared across the per-tab pages is not a repeat of the tab above it.
    """
    rows = read_toc_rows(_pdf_page_texts(pdf_path))
    wanted = tab_names(docs_dir)
    seen: dict[str, list[tuple[str, int]]] = {}
    for label, page in rows:
        key = tab_key(label)
        if key in wanted:
            seen.setdefault(key, []).append((label, page))
    return len(rows), [
        f"{key!r} is named by {len(found)} contents sections: "
        + ", ".join(f"{label!r} on page {page}" for label, page in found)
        for key, found in sorted(seen.items())
        if len(found) > 1
    ]


def update_entries(text: str) -> list[tuple[int, str, str]]:
    """Return one ``(line, stamp, heading)`` per dated update heading in ``text``.

    ``story.entries`` reads the dates, the same reader ``DOC007`` runs, so one
    parser serves the chronicle and the tab pages; ``UPDATE_HEADING`` keeps only
    the headings carrying a time as well, which is what an update header adds.
    """
    from dev_harness.harness.rules.story import entries

    out: list[tuple[int, str, str]] = []
    for entry in entries(text):
        stamp = UPDATE_HEADING.match(entry.heading)
        if stamp:
            out.append(
                (entry.line, f"{entry.day.isoformat()} {stamp.group(2)}", entry.heading)
            )
    return out


def heading_parents(text: str) -> dict[int, int]:
    """Return each heading line of ``text`` mapped to the line of its parent heading.

    A parent is the nearest heading above at a shallower level, and 0 where none
    is above; lines inside a ``FENCE_LINE`` block are code, not headings.
    """
    parents: dict[int, int] = {}
    open_levels: list[tuple[int, int]] = []
    in_fence = False
    for offset, line in enumerate(text.split("\n")):
        if FENCE_LINE.match(line):
            in_fence = not in_fence
            continue
        heading = HEADING_LINE.match(line) if not in_fence else None
        if not heading:
            continue
        level = len(heading.group(1))
        while open_levels and open_levels[-1][0] >= level:
            open_levels.pop()
        parents[offset + 1] = open_levels[-1][1] if open_levels else 0
        open_levels.append((level, offset + 1))
    return parents


def backward_update_rows(path: Path) -> list[str]:
    """Return why a dated update heading of ``path`` precedes another in its section.

    ``heading_parents`` decides the section, so a stamp is compared only with the
    updates sharing its parent heading, never with the updates of another tab.
    """
    text = path.read_text(encoding="utf-8")
    parents = heading_parents(text)
    out: list[str] = []
    latest: dict[int, tuple[int, str, str]] = {}
    for row in update_entries(text):
        section = parents.get(row[0], 0)
        previous = latest.get(section)
        if previous is not None and row[1] < previous[1]:
            out.append(
                f"line {row[0]}: the update stamped {row[1]} follows the one "
                f"stamped {previous[1]} at line {previous[0]}. Updates under a "
                f"tab run forward."
            )
        if previous is None or row[1] >= previous[1]:
            latest[section] = row
    return out


def verify_toc_pages(pdf_path: Path, entries: Sequence[TocEntry]) -> tuple[bool, str]:
    """Return whether ``contents_misses`` finds one row per entry, each on its page."""
    rows, misses = contents_misses(_pdf_page_texts(pdf_path), entries)
    if misses:
        return (
            False,
            f"{len(misses)} misses over {rows} contents rows; first - {misses[0]}",
        )
    return True, f"{rows} contents rows land on the page they name, one per heading"


def verify_contents_map(entries: Sequence[TocEntry]) -> tuple[bool, str]:
    """Return whether no ``TocEntry`` label opens with a ``DATED_LABEL`` date.

    A label that names a ``CODE_FILE_LABEL`` file fails it too.
    """
    dated = [entry.label for entry in entries if DATED_LABEL.match(entry.label)]
    coded = [entry.label for entry in entries if CODE_FILE_LABEL.search(entry.label)]
    if dated or coded:
        shown = "; ".join((dated + coded)[:LEAKS_REPORTED])
        return (
            False,
            f"{len(dated)} rows open with a date and {len(coded)} name a code file; "
            f"first {LEAKS_REPORTED} - {shown}",
        )
    return (
        True,
        f"{len(entries)} contents rows, none opens with a date or names a code file",
    )


def verify_sections_present(
    pdf_path: Path, rows: Iterable[ManifestRow]
) -> tuple[bool, str]:
    """Return whether the first heading of every manifest row is in the PDF text."""
    listed = list(rows)
    text = _normalise(" ".join(_pdf_page_texts(pdf_path)))
    missing = [
        row.path.name
        for row in listed
        if _normalise(plain(first_heading(row.path.read_text(encoding="utf-8"))))
        not in text
    ]
    if missing:
        return False, f"listed but absent from the PDF: {', '.join(missing)}"
    return True, f"{len(listed)} listed sections present"


def verify_no_raw_markup(pdf_path: Path) -> tuple[bool, str]:
    """Return whether the pages of ``_pdf_page_prose`` carry no markdown markup.

    A backtick, a ``RAW_TABLE_ROW`` and a ``RAW_PIPE_RUN`` are read over the
    prose alone, where a code block quotes each as source; ``DIAGRAM_WORD``
    reads the whole page, where an unparsed diagram falls back to the mono face.
    """
    pages = _pdf_page_prose(pdf_path)
    leaks: list[str] = []
    total = 0
    for number, (whole, prose) in enumerate(pages, start=1):
        for name, hits in (
            ("backtick", prose.count("`")),
            ("mermaid source", len(DIAGRAM_WORD.findall(whole))),
            ("markdown table row", len(RAW_TABLE_ROW.findall(prose))),
            ("pipe run", len(RAW_PIPE_RUN.findall(prose))),
        ):
            if hits:
                total += hits
                leaks.append(f"page {number}: {hits} {name}")
    if leaks:
        shown = "; ".join(leaks[:LEAKS_REPORTED])
        return (
            False,
            f"{total} leaks over {len(leaks)} rows; first {LEAKS_REPORTED} - {shown}",
        )
    return True, f"{len(pages)} pages carry no raw markup"


def verify_part_numbers(parts: Iterable[Part]) -> tuple[bool, str]:
    """Return whether the part numbers run up from ``FRONT_MATTER_PART`` with no gap."""
    numbers = [part.number for part in parts]
    if not numbers:
        return False, f"no {PARTS_HEADING} table names a part"
    last = FRONT_MATTER_PART + len(numbers) - 1
    if numbers == list(range(FRONT_MATTER_PART, last + 1)):
        return True, f"front matter, then parts 1 to {last}, contiguous"
    repeated = sorted({n for n in numbers if numbers.count(n) > 1})
    if repeated:
        return False, f"part number repeated: {repeated}"
    return False, f"part numbers {numbers} are not {FRONT_MATTER_PART} to {last}"


def verify_count_word(text: str, total: int) -> tuple[bool, str]:
    """Return whether the ``COUNT_PHRASE`` count word of ``text`` names ``total`` parts."""
    found = COUNT_PHRASE.search(text)
    if not found:
        return False, f"{PART_LIST_FILE} carries no 'there are ... such sections' count"
    if found.group(2) == count_word(total):
        return True, f"count word '{found.group(2)}' matches {total} parts"
    return False, f"count word '{found.group(2)}' against {total} parts"


EVIDENCE_DIR = REPO_ROOT / "artifacts" / "evidence-input"
TRANSACTIONS_FOLDER = "transactions"
TABLETS_DIR = REPO_ROOT / "stone_tablets"
CANDLE_CACHE_FOLDER = "five_minute_candles"
BASELINE_DAY = datetime.fromtimestamp(RECORD_START_S, tz=timezone.utc)
LIVE_EVIDENCE_EXPORT_DAY = datetime(2026, 9, 27, tzinfo=timezone.utc).date()
QUOTE_ASSETS = frozenset({"USD", "USDC"})
BUY_KINDS = frozenset({"Advanced Trade Buy", "Buy"})
SELL_KINDS = frozenset({"Advanced Trade Sell", "Sell"})
EXPORT_HEADER_CELL = "Transaction Type"
EXPORT_COLUMNS = frozenset(
    {
        "Timestamp",
        EXPORT_HEADER_CELL,
        "Asset",
        "Quantity Transacted",
        "Price at Transaction",
    },
)
FEE_CELL = "Fees and/or Spread"
FIGURE_SIZE = (11.0, 8.0)
FIGURE_DPI = 150
DAY_MS = 86_400_000
LOG_AXIS_SPAN = 8.0
PRICE_LOG_SUBS = (1.0, 2.0, 3.0, 5.0, 7.0)
PRICE_LABEL_DIGITS = 6
CHART_BAND = BollingerBands(period=20, std_dev=2.0)
BAND_BAR_MS = 300_000
BAND_BAR_NAME = "five-minute"
BAND_FILL_ALPHA = 0.55
STEP_DOT_MAX_FILLS = 30
COMBINED_BASES = 8
RANKED_BASES = 38
SANS_X_HEIGHT_EM = 1120 / 2048
DOT_PT = size("cap") * SANS_X_HEIGHT_EM
ORDER_MARKER_PT = size("h2") / 2
ORDER_EDGE_PT = 0.4
DATA_LINE_PT = 1.4
PRESERVED_PEN = 3
AXIS_LEGEND_AT = (0.5, -0.16)
BUY_PEN = 0
SELL_PEN = 5
DECK_TITLE = "Ekthelius's Prototyping Trading Evidence"
DEFAULT_DECK = (
    REPO_ROOT / "docs" / "prototyping-evidence" / "Prototyping-Trading-Evidence.pptx"
)
RATIO_MIN_SIDE_FILLS = 4
WORKED_BUYS = ((10.0, 1.0), (20.0, 3.0))
STORE_MARKETS = "*/*" + RECORDS_SUFFIX
MARKET_NOTE = re.compile(r" on (?P<market>\S+) at ")
EMU_PER_INCH = Inches(1)
EMU_PER_PIXEL = EMU_PER_INCH // FIGURE_DPI
SLIDE_CHART_TOP = Inches(1.76)


@dataclass(frozen=True)
class ChartFrame:
    """One chart picture's width and height in pixels at ``FIGURE_DPI``."""

    width_px: int
    height_px: int

    def inches(self) -> tuple[float, float]:
        """Return the frame's width and height in inches at ``FIGURE_DPI``."""
        return self.width_px / FIGURE_DPI, self.height_px / FIGURE_DPI


@dataclass(frozen=True)
class LegendSpot:
    """Where a legend's ``loc`` corner sits on its figure, and its ``columns``."""

    x: float
    y: float
    loc: Literal["lower center", "upper left"]
    columns: int


@dataclass(frozen=True)
class BaseLayout:
    """Where ``_draw_vwap`` puts the three panels and the two legends on ``frame``."""

    frame: ChartFrame
    price: tuple[float, float, float, float]
    pairs: tuple[float, float, float, float]
    units: tuple[float, float, float, float]
    legend: LegendSpot
    pairs_legend: LegendSpot


@dataclass(frozen=True)
class CombinedLayout:
    """Where ``_draw_combined`` puts its axis, its legend and its note on ``frame``."""

    frame: ChartFrame
    panel: tuple[float, float, float, float]
    legend: LegendSpot
    note: tuple[float, float]


STATEMENT_LINES = 4


def page_text_room() -> float:
    """Return the points the tallest heading, a two-line caption and a ``STATEMENT_LINES``
    statement take beside a chart."""
    styles = build_styles()
    heading_pt = max(
        styles[name].spaceBefore + styles[name].leading + styles[name].spaceAfter
        for name in set(HEADING_STYLES.values())
    )
    caption = styles["caption"]
    return heading_pt + (2 + STATEMENT_LINES) * caption.leading + caption.spaceAfter


PAGE_CHART = ChartFrame(
    round(FRAME_WIDTH / inch * FIGURE_DPI),
    math.floor((FRAME_HEIGHT - page_text_room()) / inch * FIGURE_DPI),
)
PAGE_COMBINED = ChartFrame(PAGE_CHART.width_px, 5 * FIGURE_DPI)
SLIDE_CHART = ChartFrame(12 * FIGURE_DPI, round(4.4 * FIGURE_DPI))
PAGE_BASE = BaseLayout(
    PAGE_CHART,
    price=(0.15, 0.50, 0.80, 0.44),
    pairs=(0.15, 0.29, 0.80, 0.13),
    units=(0.15, 0.10, 0.80, 0.09),
    legend=LegendSpot(0.5, 0.005, "lower center", 3),
    pairs_legend=LegendSpot(0.55, 0.235, "lower center", 2),
)
SLIDE_BASE = BaseLayout(
    SLIDE_CHART,
    price=(0.09, 0.565, 0.60, 0.345),
    pairs=(0.09, 0.29, 0.60, 0.12),
    units=(0.09, 0.09, 0.60, 0.10),
    legend=LegendSpot(0.72, 0.91, "upper left", 1),
    pairs_legend=LegendSpot(0.72, 0.42, "upper left", 1),
)
PAGE_COMBINED_LAYOUT = CombinedLayout(
    PAGE_COMBINED,
    panel=(0.12, 0.32, 0.83, 0.53),
    legend=LegendSpot(0.535, 0.07, "lower center", 4),
    note=(0.12, 0.015),
)
SLIDE_COMBINED_LAYOUT = CombinedLayout(
    SLIDE_CHART,
    panel=(0.08, 0.15, 0.69, 0.71),
    legend=LegendSpot(0.79, 0.86, "upper left", 1),
    note=(0.08, 0.02),
)
DECK_FRAME = Box(
    emu(SLIDE_MARGIN + (BODY_W - SLIDE_CHART.width_px * EMU_PER_PIXEL) // 2),
    SLIDE_CHART_TOP,
    emu(SLIDE_CHART.width_px * EMU_PER_PIXEL),
    emu(SLIDE_CHART.height_px * EMU_PER_PIXEL),
)
DECK_STATEMENT = Box(
    SLIDE_MARGIN,
    emu(DECK_FRAME.top + DECK_FRAME.height + Inches(0.04)),
    BODY_W,
    emu(SLIDE_H - Inches(0.58) - DECK_FRAME.top - DECK_FRAME.height),
)
DECK_STATEMENT_SIZES = (13, 12, 11, 10, 9, 8, 7)
PORTFOLIO_FOLDER = "portfolio"
PORTFOLIO_FILE_DAY = re.compile(r"(\d{4})-(\d{2})-(\d{2})")
PORTFOLIO_LINE_FLOOR = 0.6
PORTFOLIO_LINE_SHARE = 0.5
PORTFOLIO_MONTH_FLOOR = 0.5
PORTFOLIO_MONTH_GAP_PX = 20
PORTFOLIO_MONTH_MIN_PX = 10
PORTFOLIO_OPENING_SHARE = 0.05
PORTFOLIO_OPENING_DAYS = 4
PORTFOLIO_RISE_SHARE = 0.05
PORTFOLIO_LINE_PT = 1.8
PORTFOLIO_NAMED = ("A01", "A03", "A14", "A15")
PORTFOLIO_NAMED_FIGURE = "portfolio_named.png"
PERSPECTIVE_FIGURE = "portfolio_perspective.png"
PERSPECTIVE_TITLE = "Portfolio perspective"
PERSPECTIVE_LINE_PT = 0.8
PERSPECTIVE_LABEL_SIZES = (6.0, 5.0, 4.0)
PERSPECTIVE_LABEL_PAD_PX = 2.0
PERSPECTIVE_OUTLINE_PT = 1.2
PERSPECTIVE_PEN_LEVELS = 16
PORTFOLIO_LINE_RGB = (1.0, 1.0, 1.0)
TARGET_ASSET_KEY = "target_asset"
SRGB_KNEE = 0.04045
SRGB_SLOPE = 12.92
SRGB_OFFSET = 0.055
SRGB_GAMMA = 2.4
OKLAB_LMS = np.array(
    (
        (0.4122214708, 0.5363325363, 0.0514459929),
        (0.2119034982, 0.6806995451, 0.1073969566),
        (0.0883024619, 0.2817188376, 0.6299787005),
    )
)
OKLAB_LAB = np.array(
    (
        (0.2104542553, 0.7936177850, -0.0040720468),
        (1.9779984951, -2.4285922050, 0.4505937099),
        (0.0259040371, 0.7827717662, -0.8086757660),
    )
)
PRECISION_FOLDER = "precision"
PRECISION_INDEX = "index.csv"
PRECISION_EXAMPLES_DIR = DEFAULT_DECK.parent / "precision-examples"
PRECISION_NAME = re.compile(
    r"Acervator Precision Example (?P<number>\d+)(?P<letter>[a-z]?)(?: [^/\\]+)?\.png"
)
CAPTURE_AREA = Box(SLIDE_MARGIN, Inches(1.1), BODY_W, Inches(5.84))
NEIGHBOUR_STEPS = ((0, 1), (1, -1), (1, 0), (1, 1))


@dataclass(frozen=True)
class PortfolioChart:
    """The ``PORTFOLIO_FOLDER`` picture, its line's box in pixels, and the days that
    box's edges stand for."""

    name: str
    pixels: np.ndarray
    left: int
    right: int
    top: int
    bottom: int
    first_day: datetime
    last_day: datetime
    month_names: tuple[int, ...]
    first_rise: int | None


@dataclass(frozen=True)
class Perspective:
    """Each active target asset Live loaded after its ``launch`` line, with its daily
    ``closes`` on the ``PortfolioChart`` days."""

    launch: datetime
    closes: tuple[tuple[str, tuple[tuple[datetime, float], ...]], ...]

    def drawn(self) -> list[tuple[str, tuple[tuple[datetime, float], ...]]]:
        """Return each asset holding a close, with its closes."""
        return [(asset, held) for asset, held in self.closes if held]

    def missing(self) -> list[str]:
        """Return each asset holding no close."""
        return [asset for asset, held in self.closes if not held]


@dataclass(frozen=True)
class RecordEntry:
    """One record ``fill``, the ``market`` it traded on, and its venue ``order_id``."""

    fill: Fill
    market: str
    order_id: str


@dataclass(frozen=True)
class RecordOrder:
    """One base order from ``BASELINE_DAY``: market, side, units, dollars, first and last
    fill second, and fee."""

    market: str
    side: str
    units: float
    dollars: float
    opened: float
    closed: float
    fee: float = 0.0

    @property
    def price(self) -> float:
        """Return the order's dollars over its units."""
        return self.dollars / self.units


@dataclass(frozen=True)
class GateReading:
    """One gate log decision: its second, bot, side, action, Target Balance anchor, and
    whether an archive holds it."""

    at: float
    bot: str
    side: str
    action: str
    anchor: float
    archived: bool = False


MONEY_FIRST_BUY = "first buy"
MONEY_RISE = "rise to the opening reading"
MONEY_CHANGE = "Target Balance change"
MONEY_RETURN = "Extractor Tranche return"


@dataclass(frozen=True)
class MoneyIn:
    """``dollars`` of one ``kind`` from ``start`` to ``end`` seconds, and HODL's units at
    the span's highest and lowest price."""

    dollars: float
    start: float
    end: float
    units_low: float
    units_high: float
    kind: str = MONEY_CHANGE

    @property
    def dated(self) -> bool:
        """True where one reading dates the sum."""
        return self.start == self.end

    @property
    def is_whole_cents(self) -> bool:
        """True where ``dollars`` is a whole number of cents."""
        return math.isclose(self.dollars * 100, whole_cents(self.dollars), abs_tol=1e-6)


@dataclass(frozen=True)
class HodlRow:
    """One base's HODL money in, HODL's units at both ends, the bot's units, last close
    and readings."""

    label: str
    asset: str
    money_in: tuple[MoneyIn, ...]
    settled: bool
    hodl_low: float
    hodl_high: float
    bot_units: float
    last_price: float
    priced_at: datetime = BASELINE_DAY
    first_reading: GateReading | None = None
    last_reading: GateReading | None = None
    steady: float | None = None
    bot_net_usd: float = 0.0
    fee_rate: float = 0.0
    returns: tuple[MoneyIn, ...] = ()


@dataclass(frozen=True)
class HodlComparison:
    """Each base's ``HodlRow`` and, across the rows with a last price, HODL's dollars at
    both ends and the bots' dollars."""

    rows: tuple[HodlRow, ...]
    priced: tuple[HodlRow, ...]
    hodl_low_usd: float
    hodl_high_usd: float
    bots_usd: float
    last_day: datetime = BASELINE_DAY
    bots_net_usd: float = 0.0


@dataclass(frozen=True)
class HeldClose:
    """One candle close of a base: its opening ``at``, the bot's ``units`` then, and
    the ``close``."""

    at: datetime
    units: float
    close: float

    @property
    def usd(self) -> float:
        """Return ``units`` times ``close``, the held value at this close."""
        return self.units * self.close


@dataclass(frozen=True)
class HeldFall:
    """One base's ``closes`` read from ``first_at`` to ``last_at``, and its deepest
    fall's ``peak`` and ``low``."""

    label: str
    asset: str
    closes: int = 0
    first_at: datetime = BASELINE_DAY
    last_at: datetime = BASELINE_DAY
    peak: HeldClose | None = None
    low: HeldClose | None = None


CAUSE_RISE = "the price rose"
CAUSE_HELD = "less held value than the money in"
CAUSE_ONE_BUY = "one buy, below the opening Target Balance"
CAUSE_UNDATED = "undated money in"
CAUSE_NO_UNITS = "no units held"
CAUSE_NONE = "no cause in the records"


@dataclass(frozen=True)
class FewerCause:
    """One ``HodlRow`` whose HODL holds more units than its bot, with the bot's last
    buy and later sales."""

    row: HodlRow
    side: str
    buys: int = 0
    last_buy: float | None = None
    sales_after: int = 0
    last_sale: float | None = None

    @property
    def money_usd(self) -> float:
        """Return HODL's money in, the dollars of every ``MoneyIn`` of ``row``."""
        return math.fsum(one.dollars for one in self.row.money_in)

    @property
    def held_usd(self) -> float:
        """Return the bot's held value, ``row.bot_units`` times ``row.last_price``."""
        return self.row.bot_units * self.row.last_price

    def mean_price(self, hodl_units: float) -> float:
        """Return the mean price HODL paid a unit, fee included, while holding
        ``hodl_units``."""
        return self.money_usd / hodl_units if hodl_units > 0.0 else 0.0

    def price_part(self, hodl_units: float) -> float:
        """Return ``row.last_price`` over the mean price HODL paid a unit while holding
        ``hodl_units``."""
        money = self.money_usd
        return self.row.last_price * hodl_units / money if money > 0.0 else 0.0

    @property
    def reasons(self) -> tuple[str, ...]:
        """Return each cause putting HODL ahead at every end of ``row``'s range where
        ``side`` leads."""
        found: list[str] = [CAUSE_UNDATED] if self.side == "across" else []
        ends = [self.row.hodl_high]
        if self.side == "more":
            ends.append(self.row.hodl_low)
        if self.row.bot_units <= 0.0:
            found.append(CAUSE_NO_UNITS)
        elif all(self.price_part(units) > 1.0 for units in ends):
            found.append(CAUSE_RISE)
        if 0.0 < self.held_usd < self.money_usd:
            topped = any(one.kind == MONEY_RISE for one in self.row.money_in)
            found.append(CAUSE_ONE_BUY if topped and self.buys == 1 else CAUSE_HELD)
        return tuple(found) or (CAUSE_NONE,)


@dataclass(frozen=True)
class BaseRow:
    """One base's fill counts and the two ends of its buy VWAP trajectory."""

    label: str
    fills: int
    buys: int
    sells: int
    first_buy_vwap: float
    final_buy_vwap: float
    sell_vwap: float
    opened: datetime
    closed: datetime


@dataclass(frozen=True)
class RecordWindow:
    """The UTC span the record covers, from ``opens`` up to and not including
    ``ends``."""

    opens: datetime
    ends: datetime


@dataclass(frozen=True)
class StoreMarket:
    """One History store market file's ``market`` name, ``base``, ``market_rows`` and
    venue."""

    market: str
    base: str
    rows: tuple[dict[str, Any], ...]
    exchange: str = ""


@dataclass(frozen=True)
class StoreReading:
    """The market ``files`` ``read_store`` read, the dollar ``markets`` among them, the
    ``unread`` lines, and every file's ``rows``."""

    files: int
    markets: tuple[StoreMarket, ...]
    unread: int
    rows: tuple[dict[str, Any], ...] = ()


@dataclass(frozen=True)
class RecordReading:
    """The record's sources, counts and ``window``, which ``record_reading`` reads
    once."""

    store_files: int
    unread_lines: int
    earlier_fills: int
    fills: int
    bases: int
    opened: datetime
    closed: datetime
    window: RecordWindow
    store_fills: int
    read_at: datetime


@dataclass(frozen=True)
class Evidence:
    """The record's labels, fills, reading, candle rows, ``HodlComparison`` and base fill
    counts, read once for ``write_evidence_figures`` and ``write_evidence_deck``."""

    exports: int
    labels: dict[str, str]
    fills: list[Fill]
    reading: RecordReading
    candles: dict[str, list[list[float]]]
    filled_candles: dict[str, list[list[float]]]
    pairs: tuple[tuple[str, BasePairs], ...] = ()
    market_cycles: tuple[tuple[str, int], ...] = ()
    live_evidence_fills: tuple[Fill, ...] = ()
    hodl: HodlComparison = HodlComparison((), (), 0.0, 0.0, 0.0)
    falls: tuple[HeldFall, ...] = ()
    causes: tuple[FewerCause, ...] = ()
    base_fills: tuple[tuple[str, int], ...] = ()


@dataclass(frozen=True)
class BandTally:
    """``candle_band`` entries across a chart's ``window_candles``, and the fills at
    their edges."""

    bands: int
    flat: int
    banded: int
    upper: int
    lower: int
    upper_sells: int
    lower_buys: int

    def __add__(self, other: BandTally) -> BandTally:
        """Return the field-by-field sum of two ``BandTally`` counts."""
        return BandTally(
            *(getattr(self, f.name) + getattr(other, f.name) for f in fields(self))
        )


EMPTY_TALLY = BandTally(0, 0, 0, 0, 0, 0, 0)


@dataclass(frozen=True)
class BandBar:
    """A ``CHART_BAND`` entry at candle opening ``start_ms``, with its ``flat`` flag."""

    start_ms: int
    upper: float
    middle: float
    lower: float
    flat: bool


@dataclass(frozen=True)
class PrecisionCapture:
    """One ``PRECISION_INDEX`` row's example number, letter, ticker, picture bytes and
    ``picture_pixels``."""

    number: int
    letter: str
    ticker: str
    png: bytes
    size_px: tuple[int, int]

    @property
    def example(self) -> str:
        """Return the example's ``number`` with its ``letter``, such as ``26b``."""
        return f"{self.number}{self.letter}"


@dataclass(frozen=True)
class DeckSource:
    """The ``Evidence``, its ``pictures``, its fills grouped by label, one ``BaseRow``
    per label, and any ``PortfolioChart`` and ``Perspective``."""

    evidence: Evidence
    pictures: dict[str, bytes]
    groups: dict[str, list[Fill]]
    rows: dict[str, BaseRow]
    portfolio: PortfolioChart | None = None
    perspective: Perspective | None = None


def parse_money(text: str) -> float:
    """Return the number a money cell holds, reading a parenthesised value as negative."""
    cell = (text or "").strip().replace("$", "").replace(",", "")
    if not cell:
        return 0.0
    negative = cell.startswith("(") and cell.endswith(")")
    if negative:
        cell = cell[1:-1]
    try:
        value = float(cell)
    except ValueError:
        return 0.0
    return -value if negative else value


def parse_stamp(text: str) -> datetime:
    """Return the UTC datetime an export timestamp cell holds."""
    cell = (text or "").strip().replace(" UTC", "+00:00").replace("Z", "+00:00")
    when = datetime.fromisoformat(cell)
    return when if when.tzinfo else when.replace(tzinfo=timezone.utc)


def _body_row(header: list[str], cells: list[str], line: int) -> dict[str, str]:
    """Return ``cells`` keyed by ``header``, refusing a ``line`` of another width."""
    if len(cells) != len(header):
        message = f"line {line} holds {len(cells)} cells against {len(header)}"
        raise ValueError(message)
    return dict(zip(header, cells, strict=True))


def export_rows(src: Path) -> list[dict[str, str]]:
    """Return an export's body rows, keyed by the row holding ``EXPORT_COLUMNS``."""
    with src.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        for header in reader:
            if set(header) >= EXPORT_COLUMNS:
                return [
                    _body_row(header, cells, reader.line_num)
                    for cells in reader
                    if cells
                ]
    columns = ", ".join(sorted(EXPORT_COLUMNS))
    message = f"no row of the export holds every column of {columns}"
    raise ValueError(message)


def market_fills(src: Path) -> tuple[list[tuple[Fill, str]], Counter[str]]:
    """Return each fill with the market its ``MARKET_NOTE`` names, and the drop causes,
    refusing a non-positive price or quantity."""
    held: list[tuple[Fill, str]] = []
    drops: Counter[str] = Counter()
    for number, row in enumerate(export_rows(src), 1):
        kind = row[EXPORT_HEADER_CELL]
        asset = row["Asset"].strip().upper()
        if kind in BUY_KINDS:
            side = "buy"
        elif kind in SELL_KINDS:
            side = "sell"
        else:
            drops[kind] += 1
            continue
        if asset in QUOTE_ASSETS:
            drops["quote cash leg"] += 1
            continue
        price = parse_money(row["Price at Transaction"])
        qty = abs(parse_money(row["Quantity Transacted"]))
        if not (0.0 < price < math.inf and 0.0 < qty < math.inf):
            message = f"body row {number} carries no positive price and quantity"
            raise ValueError(message)
        named = MARKET_NOTE.search(row.get("Notes", ""))
        fill = Fill(
            asset=asset,
            when=parse_stamp(row["Timestamp"]),
            side=side,
            price=price,
            qty=qty,
            fee=parse_money(row.get(FEE_CELL, "")),
        )
        held.append((fill, named.group("market").upper() if named else ""))
    return held, drops


def load_fills(src: Path) -> tuple[list[Fill], Counter[str]]:
    """Return the fills ``market_fills`` reads from ``src``, and the drop causes."""
    held, drops = market_fills(src)
    return [fill for fill, _ in held], drops


def trajectory(
    fills: Sequence[Fill],
) -> tuple[list[datetime], list[float], list[float], list[float]]:
    """Return times and the running buy VWAP, sell VWAP and net units."""
    ordered = sorted(fills, key=lambda f: f.when)
    times: list[datetime] = []
    buy_v: list[float] = []
    sell_v: list[float] = []
    held: list[float] = []
    bn = bd = sn = sd = pos = 0.0
    for fill in ordered:
        if fill.side == "buy":
            bn += fill.price * fill.qty
            bd += fill.qty
            pos += fill.qty
        else:
            sn += fill.price * fill.qty
            sd += fill.qty
            pos -= fill.qty
        times.append(fill.when)
        buy_v.append(bn / bd if bd > 0 else float("nan"))
        sell_v.append(sn / sd if sd > 0 else float("nan"))
        held.append(pos)
    return times, buy_v, sell_v, held


def base_labels(fills: Sequence[Fill]) -> dict[str, str]:
    """Return each base's A-label, ranked by fill count and then by first appearance."""
    counts: Counter[str] = Counter(fill.asset for fill in fills)
    return {asset: f"A{n:02d}" for n, (asset, _) in enumerate(counts.most_common(), 1)}


def export_files(evidence_dir: Path) -> list[Path]:
    """Return every venue export in the ``TRANSACTIONS_FOLDER`` of ``evidence_dir``."""
    return sorted((evidence_dir / TRANSACTIONS_FOLDER).glob("*.csv"))


def newest_export(indexed: Mapping[Path, list[Fill]]) -> Path:
    """Return the export whose last fill is the most recent."""
    return max(indexed, key=lambda p: max(f.when for f in indexed[p]))


def label_export(indexed: Mapping[Path, list[Fill]]) -> Path:
    """Return the oldest export with ``RANKED_BASES`` bases, else the newest export."""
    ranked = [
        path
        for path, fills in indexed.items()
        if len({fill.asset for fill in fills}) >= RANKED_BASES
    ]
    if not ranked:
        return newest_export(indexed)
    return min(ranked, key=lambda p: max(f.when for f in indexed[p]))


def labels_across(indexed: Mapping[Path, list[Fill]]) -> dict[str, str]:
    """Return each base's A-label, ``label_export`` ranking the bases it carries and
    ``extend_labels`` numbering the rest from the newest export."""
    pinned = base_labels(indexed[label_export(indexed)])
    return extend_labels(pinned, indexed[newest_export(indexed)])


def extend_labels(labels: Mapping[str, str], fills: Sequence[Fill]) -> dict[str, str]:
    """Return ``labels`` with each base of ``fills`` they lack numbered next, ordered by
    its first fill."""
    first_fill: dict[str, datetime] = {}
    counts: Counter[str] = Counter()
    for fill in fills:
        if fill.asset in labels:
            continue
        counts[fill.asset] += 1
        first_fill[fill.asset] = min(fill.when, first_fill.get(fill.asset, fill.when))
    arrived = sorted(first_fill, key=lambda a: (first_fill[a], -counts[a], a))
    out = dict(labels)
    for n, asset in enumerate(arrived, len(labels) + 1):
        out[asset] = f"A{n:02d}"
    return out


def candle_file(store: Path, asset: str) -> Path:
    """Return the file under ``store`` holding one base's five-minute candles."""
    return store / f"{asset.upper()}_5m_2026_coinbase.json"


def stored_candles(path: Path) -> list[list[float]]:
    """Return the ``candles`` rows of the file at ``path``, oldest first, or none."""
    if not path.is_file():
        return []
    body = json.loads(path.read_text(encoding="utf-8"))
    rows = [[float(cell) for cell in row] for row in body.get("candles", [])]
    rows.sort(key=lambda row: row[0])
    return rows


def tablet_candles(asset: str) -> list[list[float]]:
    """Return one base's five-minute Stone Tablet candles, oldest first."""
    return stored_candles(candle_file(TABLETS_DIR, asset))


def cache_candles(asset: str, cache_dir: Path) -> list[list[float]]:
    """Return one base's five-minute candles from ``cache_dir``, oldest first."""
    return stored_candles(candle_file(cache_dir, asset))


def fill_slots(
    rows: Sequence[list[float]],
    extra: Sequence[Sequence[float]],
) -> list[list[float]]:
    """Return ``rows`` with each ``extra`` row in a slot it lacks, oldest first."""
    held = {row[0] for row in rows}
    out = list(rows)
    for row in extra:
        if row[0] not in held:
            held.add(row[0])
            out.append(list(row))
    out.sort(key=lambda row: row[0])
    return out


def close_at(rows: Sequence[Sequence[float]], ts_ms: int) -> float:
    """Return the close of the last candle at or before ts_ms, or 0.0 when none is."""
    index = bisect_right([row[0] for row in rows], float(ts_ms)) - 1
    return float(rows[index][4]) if index >= 0 else 0.0


def file_day(path: Path) -> datetime | None:
    """Return the UTC day ``PORTFOLIO_FILE_DAY`` finds in ``path``'s name, or None."""
    found = PORTFOLIO_FILE_DAY.search(path.stem)
    if found is None:
        return None
    year, month, day = (int(part) for part in found.groups())
    try:
        return datetime(year, month, day, tzinfo=timezone.utc)
    except ValueError:
        return None


def portfolio_picture(evidence_dir: Path) -> tuple[Path, datetime] | None:
    """Return the newest picture under ``PORTFOLIO_FOLDER`` by its ``file_day``, with
    that day, or None."""
    dated: list[tuple[datetime, Path]] = []
    for path in (evidence_dir / PORTFOLIO_FOLDER).glob("*.png"):
        day = file_day(path)
        if day is not None:
            dated.append((day, path))
    if not dated:
        return None
    day, path = max(dated)
    return path, day


def group_root(parent: list[int], at: int) -> int:
    """Return the root of cell ``at`` in ``parent``, halving each path it walks."""
    while parent[at] != at:
        parent[at] = parent[parent[at]]
        at = parent[at]
    return at


def bright_groups(mask: np.ndarray) -> list[list[tuple[int, int]]]:
    """Return each group of true ``mask`` cells joined side to side or corner to corner,
    as row and column pairs."""
    rows, columns = np.nonzero(mask)
    cells = [
        (int(row), int(column))
        for row, column in zip(rows.tolist(), columns.tolist(), strict=True)
    ]
    index = {cell: at for at, cell in enumerate(cells)}
    parent = list(range(len(cells)))
    for at, (row, column) in enumerate(cells):
        for step_row, step_column in NEIGHBOUR_STEPS:
            near = index.get((row + step_row, column + step_column))
            if near is not None:
                parent[group_root(parent, near)] = group_root(parent, at)
    groups: dict[int, list[tuple[int, int]]] = {}
    for at, cell in enumerate(cells):
        groups.setdefault(group_root(parent, at), []).append(cell)
    return list(groups.values())


def line_cells(pixels: np.ndarray) -> list[tuple[int, int]]:
    """Return the ``bright_groups`` group of ``PORTFOLIO_LINE_FLOOR`` cells that
    spans the most columns."""
    groups = bright_groups(pixels.min(axis=2) >= PORTFOLIO_LINE_FLOOR)
    if not groups:
        return []
    return max(groups, key=lambda cells: len({column for _, column in cells}))


def month_centres(pixels: np.ndarray, bottom: int) -> tuple[int, ...]:
    """Return the middle column of each ``PORTFOLIO_MONTH_MIN_PX`` wide run of
    ``PORTFOLIO_MONTH_FLOOR`` columns below row ``bottom``."""
    band = pixels[bottom + 1 :].max(axis=2) >= PORTFOLIO_MONTH_FLOOR
    runs: list[list[int]] = []
    for column in (int(at) for at in np.nonzero(band.any(axis=0))[0].tolist()):
        if runs and column - runs[-1][-1] <= PORTFOLIO_MONTH_GAP_PX:
            runs[-1].append(column)
        else:
            runs.append([column])
    return tuple(
        round((run[0] + run[-1]) / 2)
        for run in runs
        if run[-1] - run[0] >= PORTFOLIO_MONTH_MIN_PX
    )


def first_rise(cells: Sequence[tuple[int, int]], top: int, bottom: int) -> int | None:
    """Return the first column where the line's top stands ``PORTFOLIO_RISE_SHARE``
    of its height above its opening level."""
    tops: dict[int, int] = {}
    for row, column in cells:
        tops[column] = min(row, tops.get(column, row))
    ordered = sorted(tops)
    if not ordered:
        return None
    opening = ordered[: max(1, round(len(ordered) * PORTFOLIO_OPENING_SHARE))]
    level = Counter(tops[column] for column in opening).most_common(1)[0][0]
    reached = False
    for column in ordered:
        reached = reached or tops[column] == level
        if reached and level - tops[column] >= PORTFOLIO_RISE_SHARE * (bottom - top):
            return column
    return None


def read_portfolio(evidence_dir: Path) -> PortfolioChart | None:
    """Return the ``portfolio_picture`` as a ``PortfolioChart`` from ``BASELINE_DAY``
    to its file's day, or None."""
    from matplotlib.image import imread

    found = portfolio_picture(evidence_dir)
    if found is None:
        return None
    path, last_day = found
    pixels = np.asarray(imread(path), dtype=float)
    if pixels.ndim == 2:
        pixels = np.stack([pixels] * 3, axis=2)
    pixels = pixels[:, :, :3]
    cells = line_cells(pixels)
    columns = [column for _, column in cells]
    rows = [row for row, _ in cells]
    wide = len(set(columns)) >= PORTFOLIO_LINE_SHARE * pixels.shape[1]
    if not wide or last_day <= BASELINE_DAY:
        return None
    top, bottom = min(rows), max(rows)
    return PortfolioChart(
        name=path.name,
        pixels=pixels,
        left=min(columns),
        right=max(columns),
        top=top,
        bottom=bottom,
        first_day=BASELINE_DAY,
        last_day=last_day,
        month_names=month_centres(pixels, bottom),
        first_rise=first_rise(cells, top, bottom),
    )


def variables_files(trade_dir: Path) -> list[Path]:
    """Return ``VARIABLES_LOG_NAME`` under ``trade_dir`` after each rotated file, oldest
    first."""
    from src.core.log_paths import VARIABLES_LOG_NAME
    from src.core.logging_engine import numbered_backups

    log = trade_dir / VARIABLES_LOG_NAME
    older = [log.with_name(f"{log.name}.{number}") for number in numbered_backups(log)]
    return [*older, log] if log.is_file() else older


def loaded_target(data: Mapping[str, Any]) -> str:
    """Return the upper-case ``TARGET_ASSET_KEY`` of a loaded line's first settings
    entry, or an empty string."""
    from src.trading.container.fleet_changes import SETTINGS_HISTORY_KEY, SETTINGS_KEY

    history = data.get(SETTINGS_HISTORY_KEY)
    first = history[0] if isinstance(history, list) and history else None
    settings = first.get(SETTINGS_KEY) if isinstance(first, dict) else None
    target = settings.get(TARGET_ASSET_KEY) if isinstance(settings, dict) else None
    return str(target).upper() if target else ""


def active_targets(trade_dir: Path) -> tuple[datetime, tuple[str, ...]] | None:
    """Return the newest launch line's time and each target asset loaded after it in
    ``variables_files``, or None."""
    from src.core.trading_variables import KIND_KEY, LAUNCH_LINE, LOADED_LINE

    launch: datetime | None = None
    targets: list[str] = []
    for path in variables_files(trade_dir):
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                try:
                    row = json.loads(line)
                    data = row["data"]
                    kind = data[KIND_KEY]
                    if kind == LAUNCH_LINE:
                        launch, targets = parse_stamp(str(row["timestamp"])), []
                    elif kind == LOADED_LINE and launch is not None:
                        targets.append(loaded_target(data))
                except (ValueError, KeyError, TypeError, AttributeError):
                    continue
    if launch is None:
        return None
    return launch, tuple(dict.fromkeys(target for target in targets if target))


def read_perspective(
    chart: PortfolioChart, evidence: Evidence, trade_dir: Path, cache_dir: Path
) -> Perspective | None:
    """Return each ``active_targets`` asset's ``portfolio_closes`` on ``chart``, from
    ``evidence`` or its tablet and ``cache_dir``, or None."""
    active = active_targets(trade_dir)
    if active is None:
        return None
    launch, targets = active
    closes = []
    for asset in sorted(targets):
        rows = evidence.filled_candles.get(asset)
        if rows is None:
            rows = fill_slots(tablet_candles(asset), cache_candles(asset, cache_dir))
        closes.append((asset, tuple(portfolio_closes(chart, rows))))
    return Perspective(launch, tuple(closes))


def read_precision(
    evidence_dir: Path, examples_dir: Path = PRECISION_EXAMPLES_DIR
) -> list[PrecisionCapture]:
    """Return each ``PRECISION_INDEX`` row whose ``PRECISION_NAME`` picture is in
    ``examples_dir``, or none without the index."""
    index = evidence_dir / PRECISION_FOLDER / PRECISION_INDEX
    if not index.is_file():
        return []
    with index.open(encoding="utf-8-sig", newline="") as handle:
        rows = list(csv.DictReader(handle))
    captures: list[PrecisionCapture] = []
    for row in rows:
        name = row.get("treated_file") or ""
        named = PRECISION_NAME.fullmatch(name)
        path = examples_dir / name
        if named is None or not path.is_file():
            continue
        png = path.read_bytes()
        captures.append(
            PrecisionCapture(
                int(named["number"]),
                named["letter"],
                (row.get("ticker") or "").strip().upper(),
                png,
                picture_pixels(png),
            )
        )
    return captures


def portfolio_span(chart: PortfolioChart) -> timedelta:
    """Return the time from the start of ``chart.first_day`` to the end of
    ``chart.last_day``."""
    return chart.last_day + timedelta(days=1) - chart.first_day


def portfolio_day(chart: PortfolioChart, column: float) -> datetime:
    """Return the moment ``column`` of ``chart`` stands for, each day the same width."""
    span_part = (column - chart.left) / (chart.right - chart.left)
    return chart.first_day + span_part * portfolio_span(chart)


def portfolio_column(chart: PortfolioChart, when: datetime) -> float:
    """Return the column of ``chart`` that ``when`` falls on, each day the same
    width."""
    span_part = (when - chart.first_day) / portfolio_span(chart)
    return chart.left + span_part * (chart.right - chart.left)


def portfolio_days(chart: PortfolioChart) -> str:
    """Return ``chart.first_day`` to ``chart.last_day`` as the slides and lines write
    them."""
    return f"{long_day(chart.first_day)} to {long_day(chart.last_day)}"


def portfolio_closes(
    chart: PortfolioChart, rows: Sequence[Sequence[float]]
) -> list[tuple[datetime, float]]:
    """Return each UTC day's last candle close in ``rows`` within ``portfolio_span``,
    with that candle's time."""
    start_ms = chart.first_day.timestamp() * 1000
    end_ms = start_ms + portfolio_span(chart).total_seconds() * 1000
    closes: dict[int, tuple[datetime, float]] = {}
    for row in rows:
        if start_ms <= row[0] < end_ms:
            closes[int(row[0] // DAY_MS)] = (utc_ms(row[0]), float(row[4]))
    return [closes[day] for day in sorted(closes)]


GATE_ANCHOR_FIELD = '"anchor_target_balance"'


def gate_readings(
    trade_dir: Path, markets: Sequence[StoreMarket], ends: datetime
) -> dict[str, list[GateReading]]:
    """Return each store market's gate decisions before ``ends`` that read a Target
    Balance, oldest first, from the ``gate_log_files`` under ``trade_dir``."""
    from src.core.log_paths import GATE_ARCHIVE_DIR_NAME, gate_log_files

    wanted = {
        (one.exchange, one.market.replace("-", "/")): one.market for one in markets
    }
    cutoff = ends.timestamp()
    out: dict[str, list[GateReading]] = {}
    for path in gate_log_files(trade_dir):
        archived = path.parent.name == GATE_ARCHIVE_DIR_NAME
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if GATE_ANCHOR_FIELD not in line:
                    continue
                reading = gate_reading(line, cutoff)
                if reading is None:
                    continue
                market = wanted.get(reading[0])
                if market is not None:
                    found = reading[1]
                    out.setdefault(market, []).append(
                        GateReading(
                            found.at,
                            found.bot,
                            found.side,
                            found.action,
                            found.anchor,
                            archived,
                        )
                    )
    for held in out.values():
        held.sort(key=lambda one: one.at)
    return out


def gate_reading(
    line: str, cutoff: float
) -> tuple[tuple[str, str], GateReading] | None:
    """Return the venue and symbol a gate log ``line`` names with its ``GateReading``, or
    None without an anchor before ``cutoff``."""
    try:
        held = json.loads(line)
        at = parse_stamp(str(held["timestamp"])).timestamp()
    except (ValueError, KeyError, TypeError):
        return None
    data = held.get("data")
    snapshot = data.get("compounding_snapshot") if isinstance(data, dict) else None
    if not isinstance(snapshot, dict) or at >= cutoff:
        return None
    anchor = finite(snapshot.get("anchor_target_balance"))
    if anchor is None:
        return None
    where = (str(held.get("exchange") or ""), str(data.get("symbol") or ""))
    return where, GateReading(
        at,
        str(held.get("bot_id") or ""),
        str(data.get("side") or "").upper(),
        str(data.get("trade_action") or ""),
        anchor,
    )


def record_orders(entries: Sequence[RecordEntry]) -> dict[str, list[RecordOrder]]:
    """Return each base's record orders from ``BASELINE_DAY``: a store order joins its
    fills, and an export fill stands alone."""
    baseline = BASELINE_DAY.timestamp()
    grouped: dict[tuple[str, str], list[Fill]] = {}
    out: dict[str, list[RecordOrder]] = {}
    for entry in entries:
        fill = entry.fill
        stamp = fill.when.timestamp()
        if stamp < baseline:
            continue
        if entry.order_id:
            grouped.setdefault((entry.market, entry.order_id), []).append(fill)
            continue
        out.setdefault(fill.asset, []).append(
            RecordOrder(
                entry.market,
                fill.side,
                fill.qty,
                fill.price * fill.qty,
                stamp,
                stamp,
                fill.fee,
            )
        )
    for (market, _order_id), fills in grouped.items():
        out.setdefault(fills[0].asset, []).append(
            RecordOrder(
                market,
                fills[0].side,
                math.fsum(one.qty for one in fills),
                math.fsum(one.price * one.qty for one in fills),
                min(one.when.timestamp() for one in fills),
                max(one.when.timestamp() for one in fills),
                math.fsum(one.fee for one in fills),
            )
        )
    for orders in out.values():
        orders.sort(key=lambda one: (one.closed, one.opened, one.side))
    return out


def whole_cents(dollars: float) -> int:
    """Return ``dollars`` rounded to whole cents."""
    return round(dollars * 100)


def window_extremes(
    rows: Sequence[Sequence[float]], start: float, end: float
) -> tuple[float, float]:
    """Return the highest high and lowest low of ``rows`` opening from ``start`` to
    ``end``, else both ends' closes."""
    opens = [row[0] for row in rows]
    inside = rows[
        bisect_left(opens, start * 1000.0) : bisect_right(opens, end * 1000.0)
    ]
    if inside:
        return max(float(row[2]) for row in inside), min(
            float(row[3]) for row in inside
        )
    closes = (close_at(rows, int(start * 1000)), close_at(rows, int(end * 1000)))
    return max(closes), min(closes)


def hodl_sum(
    dollars: float,
    start: float,
    end: float,
    rows: Sequence[Sequence[float]],
    fee_rate: float = 0.0,
    kind: str = MONEY_CHANGE,
) -> MoneyIn:
    """Return ``dollars`` as a ``MoneyIn`` net of ``fee_rate``, priced at the ``end`` close
    or the span's extremes."""
    cost = 1.0 + fee_rate
    if start == end:
        price = close_at(rows, int(end * 1000)) * cost
        units = dollars / price if price > 0 else 0.0
        return MoneyIn(dollars, start, end, units, units, kind)
    high, low = window_extremes(rows, start, end)
    at_high = dollars / (high * cost) if high > 0 else 0.0
    at_low = dollars / (low * cost) if low > 0 else 0.0
    return MoneyIn(
        dollars, start, end, min(at_high, at_low), max(at_high, at_low), kind
    )


def net_buys_usd(orders: Sequence[RecordOrder]) -> float:
    """Return what ``orders`` bought with fees, less what they sold after fees, in
    dollars."""
    return math.fsum(
        one.dollars + one.fee if one.side == "buy" else one.fee - one.dollars
        for one in orders
    )


def buy_fee_rate(orders: Sequence[RecordOrder]) -> float:
    """Return the fees the buys in ``orders`` paid over the dollars they bought, or 0.0."""
    buys = [one for one in orders if one.side == "buy"]
    bought = math.fsum(one.dollars for one in buys)
    return math.fsum(one.fee for one in buys) / bought if bought > 0 else 0.0


EXTRACTOR_RETURN_MARK = "EXTRACTOR TRANCHE CONTAINED: +$"
EXTRACTOR_RETURN_LINE = re.compile(
    r"^EXTRACTOR TRANCHE CONTAINED: \+\$(?P<usd>\d+(?:\.\d+)?) from "
)
RETURN_TOLERANCE_USD = 0.0001


def extractor_returns(
    trade_dir: Path, ends: datetime
) -> dict[str, list[tuple[float, float]]]:
    """Return each bot's Extractor Tranche returns before ``ends``, second and dollars,
    from the diagnostics logs."""
    from src.trading.scrumming.restart_restore import (
        BOT_LOG_CATEGORY,
        DIAGNOSTICS_FILES,
    )

    cutoff = ends.timestamp()
    out: dict[str, list[tuple[float, float]]] = {}
    for path in sorted(trade_dir.glob(DIAGNOSTICS_FILES)):
        with path.open(encoding="utf-8", errors="replace") as handle:
            for line in handle:
                if EXTRACTOR_RETURN_MARK not in line:
                    continue
                try:
                    held = json.loads(line)
                    at = parse_stamp(str(held["timestamp"])).timestamp()
                    found = EXTRACTOR_RETURN_LINE.match(str(held["data"]["message"]))
                except (ValueError, KeyError, TypeError):
                    continue
                if found is None or at >= cutoff:
                    continue
                if held.get("category") != BOT_LOG_CATEGORY:
                    continue
                out.setdefault(str(held.get("bot_id") or ""), []).append(
                    (at, float(found["usd"]))
                )
    return out


def hodl_money_in(
    first: RecordOrder,
    readings: Sequence[GateReading],
    rows: Sequence[Sequence[float]],
    fee_rate: float = 0.0,
    returns: Mapping[str, Sequence[tuple[float, float]]] | None = None,
) -> tuple[tuple[MoneyIn, ...], tuple[MoneyIn, ...], bool]:
    """Return HODL's money in from ``first``, the Extractor Tranche returns left out of it,
    and whether the first buy fits."""
    paid = first.dollars + first.fee
    money = [
        MoneyIn(
            paid, first.closed, first.closed, first.units, first.units, MONEY_FIRST_BUY
        )
    ]
    if not readings:
        return tuple(money), (), True
    landed = returns or {}
    left_out: list[MoneyIn] = []
    place = max(bisect_right([one.at for one in readings], first.closed) - 1, 0)
    opening = readings[place]
    if whole_cents(paid) < whole_cents(opening.anchor):
        rise = opening.anchor - paid
        if opening.at <= first.closed:
            units = rise / (first.price * (1.0 + fee_rate))
            money.append(
                MoneyIn(rise, first.closed, first.closed, units, units, MONEY_RISE)
            )
        else:
            money.append(
                hodl_sum(rise, first.closed, opening.at, rows, fee_rate, MONEY_RISE)
            )
    for before, after in pairwise(readings[place:]):
        move = after.anchor - before.anchor
        if not move:
            continue
        arrived = [
            usd for at, usd in landed.get(after.bot, ()) if before.at < at <= after.at
        ]
        if arrived:
            back = math.fsum(arrived)
            left_out.append(MoneyIn(back, before.at, after.at, 0.0, 0.0, MONEY_RETURN))
            move -= back
            if abs(move) <= RETURN_TOLERANCE_USD * len(arrived):
                continue
        start = before.at if before.archived and not after.archived else after.at
        money.append(hodl_sum(move, start, after.at, rows, fee_rate))
    return (
        tuple(money),
        tuple(left_out),
        whole_cents(first.dollars) <= whole_cents(opening.anchor),
    )


def hodl_comparison(
    orders: Mapping[str, Sequence[RecordOrder]],
    readings: Mapping[str, Sequence[GateReading]],
    labels: Mapping[str, str],
    candles: Mapping[str, list[list[float]]],
    ends: datetime,
    returns: Mapping[str, Sequence[tuple[float, float]]] | None = None,
) -> HodlComparison:
    """Return each labelled base's ``HodlRow`` and the dollars HODL and the bots hold at
    each base's close before ``ends``."""
    end_ms = int(ends.timestamp() * 1000) - 1
    rows: list[HodlRow] = []
    for asset, label in sorted(labels.items(), key=lambda pair: pair[1]):
        held = orders.get(asset) or []
        buys = [one for one in held if one.side == "buy"]
        if not buys:
            continue
        markets = {one.market for one in held}
        read = sorted(
            (one for market in markets for one in readings.get(market, ())),
            key=lambda one: one.at,
        )
        closes = candles.get(asset) or []
        fee_rate = buy_fee_rate(held)
        money, left_out, settled = hodl_money_in(
            buys[0], read, closes, fee_rate, returns
        )
        place = bisect_right([row[0] for row in closes], float(end_ms)) - 1
        anchors = {one.anchor for one in read}
        rows.append(
            HodlRow(
                label,
                asset,
                money,
                settled,
                max(0.0, math.fsum(one.units_low for one in money)),
                max(0.0, math.fsum(one.units_high for one in money)),
                math.fsum(
                    one.units if one.side == "buy" else -one.units for one in held
                ),
                float(closes[place][4]) if place >= 0 else 0.0,
                utc_ms(closes[place][0]) if place >= 0 else BASELINE_DAY,
                read[0] if read else None,
                read[-1] if read else None,
                anchors.pop() if len(anchors) == 1 else None,
                net_buys_usd(held),
                fee_rate,
                left_out,
            )
        )
    priced = tuple(row for row in rows if row.last_price > 0)
    return HodlComparison(
        tuple(rows),
        priced,
        math.fsum(row.hodl_low * row.last_price for row in priced),
        math.fsum(row.hodl_high * row.last_price for row in priced),
        math.fsum(row.bot_units * row.last_price for row in priced),
        ends - timedelta(days=1),
        math.fsum(row.bot_net_usd for row in priced),
    )


def deepest_fall(
    row: HodlRow,
    orders: Sequence[RecordOrder],
    rows: Sequence[Sequence[float]],
    end_ms: int,
) -> HeldFall:
    """Return ``row``'s ``HeldFall``: the closes of ``rows`` up to ``end_ms`` from its
    first order, and its deepest fall."""
    if not orders:
        return HeldFall(row.label, row.asset)
    first_ms = int(orders[0].closed * 1000)
    opens = [candle[0] for candle in rows]
    span = rows[
        bisect_left(opens, first_ms - first_ms % BAND_BAR_MS) : bisect_right(
            opens, end_ms
        )
    ]
    if not span:
        return HeldFall(row.label, row.asset)
    held_units = 0.0
    step = 0
    top: HeldClose | None = None
    best: tuple[HeldClose, HeldClose] | None = None
    for candle in span:
        shut_s = (candle[0] + BAND_BAR_MS) / 1000.0
        while step < len(orders) and orders[step].closed < shut_s:
            one = orders[step]
            held_units += one.units if one.side == "buy" else -one.units
            step += 1
        here = HeldClose(utc_ms(candle[0]), held_units, float(candle[4]))
        if top is None or here.usd > top.usd:
            top = here
            continue
        drop = top.usd - here.usd
        if top.usd > 0.0 and (
            best is None or drop * best[0].usd > (best[0].usd - best[1].usd) * top.usd
        ):
            best = (top, here)
    peak, low = best or (None, None)
    return HeldFall(
        row.label,
        row.asset,
        len(span),
        utc_ms(span[0][0]),
        utc_ms(span[-1][0]),
        peak,
        low,
    )


def held_falls(
    orders: Mapping[str, Sequence[RecordOrder]],
    hodl: HodlComparison,
    candles: Mapping[str, list[list[float]]],
    ends: datetime,
) -> tuple[HeldFall, ...]:
    """Return a ``HeldFall`` for each ``hodl.rows`` base from its record orders and
    candles before ``ends``."""
    end_ms = int(ends.timestamp() * 1000) - 1
    return tuple(
        deepest_fall(
            row, orders.get(row.asset) or (), candles.get(row.asset) or [], end_ms
        )
        for row in hodl.rows
    )


def fewer_causes(
    hodl: HodlComparison, orders: Mapping[str, Sequence[RecordOrder]]
) -> tuple[FewerCause, ...]:
    """Return a ``FewerCause`` for each ``hodl.rows`` base whose ``hodl_side`` reads
    more or across."""
    out: list[FewerCause] = []
    for row in hodl.rows:
        side = hodl_side(row.hodl_low, row.hodl_high, row.bot_units)
        if side not in ("more", "across"):
            continue
        traded = orders.get(row.asset) or ()
        buys = [one.closed for one in traded if one.side == "buy"]
        last_buy = max(buys) if buys else None
        sales = [
            one.closed
            for one in traded
            if one.side == "sell" and (last_buy is None or one.closed > last_buy)
        ]
        out.append(
            FewerCause(
                row,
                side,
                len(buys),
                last_buy,
                len(sales),
                max(sales) if sales else None,
            )
        )
    return tuple(out)


def spoken_list(items: Sequence[str]) -> str:
    """Return ``items`` joined with commas and a last ``and``."""
    if len(items) < 2:
        return "".join(items)
    return f"{', '.join(items[:-1])} and {items[-1]}"


def counted(count: int, one: str, many: str) -> str:
    """Return ``count`` beside ``one`` where it is 1, else beside ``many``."""
    return f"{count} {one if count == 1 else many}"


def long_day(when: datetime) -> str:
    """Return ``when`` as a day, a full month name and a year, with no leading zero."""
    return f"{when:%d %B %Y}".lstrip("0")


def units_text(value: float) -> str:
    """Return ``value`` units whole with commas from 1,000, to two places from 1, else
    to six figures."""
    size = abs(value)
    if size >= 1000:
        return f"{value:,.0f}"
    if size >= 1:
        return f"{value:,.2f}".rstrip("0").rstrip(".")
    return f"{value:.6g}"


def when_day(seconds: float) -> str:
    """Return the UTC day ``seconds`` fall on, as ``day_label`` writes it."""
    return day_label(datetime.fromtimestamp(seconds, tz=timezone.utc))


def amount_text(dollars: float) -> str:
    """Return ``dollars`` with a dollar sign, commas and cents, after less where below
    zero."""
    text = f"${abs(dollars):,.2f}"
    return f"less {text}" if dollars < 0 else text


def range_text(low_text: str, high_text: str) -> str:
    """Return ``low_text`` to ``high_text``, or one of them where both read the same."""
    return low_text if low_text == high_text else f"{low_text} to {high_text}"


def hodl_side(low: float, high: float, held: float) -> str:
    """Return how HODL's ``low`` to ``high`` stands against ``held``: fewer, more, the same
    or across."""
    if math.isclose(low, held, rel_tol=1e-9) and math.isclose(high, held, rel_tol=1e-9):
        return "the same"
    if high < held:
        return "fewer"
    if low > held:
        return "more"
    return "across"


UNIT_SIDES = {
    "fewer": "fewer units than the bot",
    "more": "more units than the bot",
    "the same": "the same units as the bot",
    "across": "from fewer to more units than the bot across its range",
}
VALUE_SIDES = {
    "fewer": "less value than the bots",
    "more": "more value than the bots",
    "the same": "the same value as the bots",
    "across": "from less to more value than the bots across its range",
}


MONEY_LISTED = 4


def money_words(changes: Sequence[MoneyIn]) -> str:
    """Return each Target Balance change in ``changes`` with its dollars and days, with
    over ``MONEY_LISTED`` dated ones summed."""
    dated = [one for one in changes if one.dated]
    summed = len(dated) > MONEY_LISTED
    parts: list[tuple[float, str]] = []
    if summed:
        parts.append(
            (
                dated[0].end,
                f"{amount_text(math.fsum(one.dollars for one in dated))} in"
                f" {len(dated)} changes from {when_day(dated[0].end)} to"
                f" {when_day(dated[-1].end)}",
            )
        )
    for one in changes:
        if one.dated and summed:
            continue
        parts.append((one.end, f"{amount_text(one.dollars)} {span_words(one)}"))
    return spoken_list([text for _, text in sorted(parts, key=lambda part: part[0])])


def span_words(money: MoneyIn) -> str:
    """Return the UTC day ``money`` is bought on, or the days or times it spans."""
    if money.dated:
        return f"on {when_day(money.end)}"
    if when_day(money.start) != when_day(money.end):
        return f"between {when_day(money.start)} and {when_day(money.end)}"
    start = datetime.fromtimestamp(money.start, tz=timezone.utc)
    end = datetime.fromtimestamp(money.end, tz=timezone.utc)
    return f"between {start:%H:%M} and {end:%H:%M} UTC on {when_day(money.end)}"


def unsettled_words(row: HodlRow) -> str:
    """Return the sentence naming what the records show where the opening Target
    Balance reading sits below the first buy."""
    if row.first_reading is None or row.last_reading is None:
        return ""
    if row.steady is not None:
        return (
            "The records cannot settle the money in: every Target Balance reading from"
            f" {when_day(row.first_reading.at)} to {when_day(row.last_reading.at)}"
            f" reads {amount_text(row.steady)}, below the first buy."
        )
    return (
        "The records cannot settle the money in: the Target Balance reading of"
        f" {when_day(row.first_reading.at)} reads"
        f" {amount_text(row.first_reading.anchor)}, below the first buy."
    )


def hodl_statement(
    row: HodlRow, last_day: datetime, account_dollars: bool = False
) -> str:
    """Return ``row``'s HODL statement: label and comparison, or with ``account_dollars``
    the asset, money in, units and dollars."""
    end = long_day(last_day)
    changes = row.money_in[1:]
    undated = [one for one in changes if not one.dated]
    if not account_dollars:
        side = UNIT_SIDES[hodl_side(row.hodl_low, row.hodl_high, row.bot_units)]
        said = (
            f"{row.label}: from the first buy in his trade record, HODL, buying his first"
            f" buy and each Target Balance increase on its date, holds {side} on {end}."
        )
        if changes:
            count = counted(
                len(changes), "Target Balance change", "Target Balance changes"
            )
            said += f" Its money in is the first buy and {count} the gate log shows"
            if undated:
                said += (
                    f", {len(undated)} of them where the log holds no Target Balance"
                    " reading, so HODL is a range"
                )
            said += "."
        else:
            said += " Its money in is the first buy alone."
        said += spent_words(
            row.bot_net_usd, math.fsum(one.dollars for one in row.money_in)
        )
        if not row.settled:
            said += (
                " The records cannot settle its money in, because its first buy is above"
                " its first Target Balance reading."
            )
        return said
    asset = row.asset
    first = row.money_in[0]
    held = (
        f"{range_text(units_text(row.hodl_low), units_text(row.hodl_high))} {asset}"
        f" on {end}"
    )
    bot = f"{units_text(row.bot_units)} {asset}"
    if row.last_price > 0:
        worth = range_text(
            amount_text(row.hodl_low * row.last_price),
            amount_text(row.hodl_high * row.last_price),
        )
        held += f", worth {worth} at the recorded candle close on {day_label(row.priced_at)}"
        bot += f", worth {amount_text(row.bot_units * row.last_price)}"
    said = (
        f"{asset} ({row.label}): from the first buy in your trade record,"
        f" {amount_text(first.dollars)} with its fee on {when_day(first.end)}, HODL,"
        " buying your first buy and each Target Balance increase on its date, holds"
        f" {held}; the bot holds {bot}.{net_words(row.bot_net_usd)}"
    )
    if changes:
        said += (
            " The money in follows the gate log's Target Balance: the first buy, then"
            f" {money_words(changes)}."
        )
    else:
        said += f" The money in is the {amount_text(first.dollars)} first buy alone."
    if undated:
        said += (
            " In a span with no reading, HODL buys at the highest and lowest recorded"
            " price."
        )
    if changes:
        said += f" Each later buy pays the bot's buy fee rate, {row.fee_rate:.2%}."
    said += return_words(row.returns, untied_changes(row), account_dollars=True)
    if not row.settled:
        said += f" {unsettled_words(row)}"
    return said


def untied_changes(row: HodlRow) -> list[MoneyIn]:
    """Return ``row``'s money-in Target Balance changes not in whole cents."""
    return [
        one
        for one in row.money_in
        if one.kind == MONEY_CHANGE and not one.is_whole_cents
    ]


def net_words(net_usd: float, portfolio: bool = False) -> str:
    """Return the sentence giving the bot's buys, fees in, less its sales over the same
    dates."""
    owner, pronoun = ("the bots'", "their") if portfolio else ("the bot's", "its")
    if net_usd >= 0:
        return (
            f" Your trade record shows {owner} buys less {pronoun} sales at"
            f" {amount_text(net_usd)} over the same dates."
        )
    return (
        f" Your trade record shows {owner} sales above {pronoun} buys by"
        f" {amount_text(-net_usd)} over the same dates."
    )


def spent_side(net_usd: float, money_usd: float) -> str:
    """Return how ``net_usd`` stands against ``money_usd`` in whole cents: more, less or
    the same."""
    if whole_cents(net_usd) == whole_cents(money_usd):
        return "the same"
    return "more" if net_usd > money_usd else "less"


SPENT_SIDES = {"more": "more than", "less": "less than", "the same": "the same as"}


def spent_words(net_usd: float, money_usd: float, portfolio: bool = False) -> str:
    """Return the sentence on whether the bot's buys less its sales come to more or less
    than HODL's money in."""
    owner = (
        "The bots' buys less their sales"
        if portfolio
        else "The bot's buys less its sales"
    )
    side = SPENT_SIDES[spent_side(net_usd, money_usd)]
    return (
        f" {owner}, in his trade record over the same dates, come to {side} that money"
        " in."
    )


def return_words(
    returns: Sequence[MoneyIn], untied: Sequence[MoneyIn], account_dollars: bool = False
) -> str:
    """Return the sentences on Extractor Tranche returns left out of the money in and
    untied changes kept in it."""
    said = ""
    if returns:
        count = counted(
            len(returns), "Extractor Tranche return", "Extractor Tranche returns"
        )
        back = math.fsum(one.dollars for one in returns)
        amount = f"{amount_text(back)} in " if account_dollars else ""
        said += f" HODL's money in leaves out {amount}{count}, which are accumulation."
    if untied:
        one = len(untied) == 1
        said += (
            f" {len(untied)} small Target Balance"
            f" {'change carries' if one else 'changes carry'} fractions of a cent, the"
            " shape an Extractor Tranche return leaves; no log reaches back far enough"
            f" to tell, so {'it counts' if one else 'they count'} as money in."
        )
    return said


def hodl_portfolio_statement(
    hodl: HodlComparison, account_dollars: bool = False
) -> str:
    """Return the HODL statement across ``hodl.priced``: the value comparison, or with
    ``account_dollars`` the dollars and money in."""
    rows = hodl.priced
    end = long_day(hodl.last_day)
    changes = [one for row in rows for one in row.money_in[1:]]
    undated = [one for one in changes if not one.dated]
    unsettled = [row for row in rows if not row.settled]
    returns = [one for row in rows for one in row.returns]
    untied = [one for row in rows for one in untied_changes(row)]
    owner = "your" if account_dollars else "his"
    opening = (
        f"Across the {len(rows)} assets, from each first buy in {owner} trade record,"
        " HODL, buying each first buy and each Target Balance increase on its date,"
        " holds"
    )
    if not account_dollars:
        side = VALUE_SIDES[
            hodl_side(hodl.hodl_low_usd, hodl.hodl_high_usd, hodl.bots_usd)
        ]
        count = counted(len(changes), "Target Balance change", "Target Balance changes")
        said = (
            f"{opening} {side} on {end}, at each asset's last recorded candle close."
            f" Its money in is {len(rows)} first buys and {count} the gate log shows"
        )
        if undated:
            said += (
                f", {len(undated)} of them where the log holds no Target Balance"
                " reading, so HODL is a range"
            )
        said += "."
        said += spent_words(
            hodl.bots_net_usd,
            math.fsum(one.dollars for row in rows for one in row.money_in),
            portfolio=True,
        )
    else:
        worth = range_text(
            amount_text(hodl.hodl_low_usd), amount_text(hodl.hodl_high_usd)
        )
        firsts = math.fsum(row.money_in[0].dollars for row in rows)
        dated = math.fsum(one.dollars for one in changes if one.dated)
        said = (
            f"{opening} {worth} on {end}, at each asset's last recorded candle close up"
            f" to {end}. Your trade record shows the bots holding"
            f" {amount_text(hodl.bots_usd)} at the same closes."
            f"{net_words(hodl.bots_net_usd, portfolio=True)} The money in is"
            f" {amount_text(firsts)} of first buys, fees included, and"
            f" {amount_text(dated)} of Target Balance changes the gate log dates"
        )
        if undated:
            said += (
                f", plus {amount_text(math.fsum(one.dollars for one in undated))} it"
                " cannot date, bought at the highest and at the lowest recorded price"
                " where the log holds no Target Balance reading"
            )
        said += (
            ". Each HODL buy after an asset's first pays that bot's own buy fee rate in"
            " your trade record."
        )
    said += return_words(returns, untied, account_dollars)
    if unsettled:
        said += (
            " The records cannot settle the money in for"
            f" {counted(len(unsettled), 'asset', 'assets')}, whose first buy is above the"
            " first Target Balance reading."
        )
    return said


def market_window(
    candles: Mapping[str, list[list[float]]],
) -> tuple[int, int, list[tuple[str, float]]]:
    """Return the window every base reaching the baseline day shares, and each base's
    close-to-close change across it."""
    baseline_ms = int(BASELINE_DAY.timestamp() * 1000)
    reaching = {
        asset: rows
        for asset, rows in candles.items()
        if rows and rows[0][0] <= baseline_ms
    }
    if not reaching:
        return 0, 0, []
    start = max(int(rows[0][0]) for rows in reaching.values())
    end = min(int(rows[-1][0]) for rows in reaching.values())
    changes: list[tuple[str, float]] = []
    for asset, rows in reaching.items():
        first = close_at(rows, start)
        last = close_at(rows, end)
        if first > 0.0 and last > 0.0:
            changes.append((asset, last / first - 1.0))
    return start, end, changes


def leg_ratios(
    candles: Mapping[str, list[list[float]]],
    assets: Sequence[str],
    from_ms: int,
    to_ms: int,
) -> list[float]:
    """Return each base's close at to_ms over its close at from_ms."""
    out: list[float] = []
    for asset in assets:
        rows = candles.get(asset) or []
        opening = close_at(rows, from_ms)
        closing = close_at(rows, to_ms)
        if opening > 0.0 and closing > 0.0:
            out.append(closing / opening)
    return out


def month_starts(start_ms: int, end_ms: int) -> list[int]:
    """Return every UTC month start strictly between start_ms and end_ms."""
    opening = datetime.fromtimestamp(start_ms / 1000.0, tz=timezone.utc)
    year, month = opening.year, opening.month
    out: list[int] = []
    while True:
        month += 1
        if month > 12:
            year, month = year + 1, 1
        stamp = int(datetime(year, month, 1, tzinfo=timezone.utc).timestamp() * 1000)
        if stamp >= end_ms:
            return out
        out.append(stamp)


def regime_turn(
    candles: Mapping[str, list[list[float]]],
    assets: Sequence[str],
    start_ms: int,
    end_ms: int,
) -> int:
    """Return the month start whose equal-weight index since start_ms is lowest."""
    boundaries = month_starts(start_ms, end_ms)
    if not boundaries:
        return end_ms
    return min(
        boundaries,
        key=lambda stamp: (
            lambda legs: sum(legs) / len(legs) if legs else float("inf")
        )(leg_ratios(candles, assets, start_ms, stamp)),
    )


def _save(figure: Figure, target: Path) -> str:
    """Write figure to target at its own dpi on the page ground, then clear its artists."""
    target.parent.mkdir(parents=True, exist_ok=True)
    figure.savefig(target, facecolor=ink("bg"), bbox_inches="tight", dpi="figure")
    figure.clear()
    return "wrote"


def _chart_figure(frame: ChartFrame) -> Figure:
    """Return an Agg ``Figure`` of ``frame``'s size at ``FIGURE_DPI``, on the page
    ground."""
    apply_rcparams()
    figure = Figure(figsize=frame.inches(), dpi=FIGURE_DPI, facecolor=ink("bg"))
    FigureCanvasAgg(figure)
    return figure


def picture_pixels(png: bytes) -> tuple[int, int]:
    """Return the width and height in pixels that ``SlideImage`` reads from picture
    bytes ``png``."""
    width_px, height_px = SlideImage.from_blob(png).size
    return int(width_px), int(height_px)


def chart_png(figure: Figure, frame: ChartFrame) -> bytes:
    """Return ``figure`` as PNG bytes of ``frame``'s pixels, refusing any artist drawn
    past the frame's edge."""
    width_in, height_in = frame.inches()
    drawn = figure.get_tightbbox()
    buffer = BytesIO()
    figure.savefig(buffer, format="png", facecolor=ink("bg"), dpi=FIGURE_DPI)
    figure.clear()
    png = buffer.getvalue()
    pixels = picture_pixels(png)
    inside = (
        drawn.x0 >= 0.0
        and drawn.y0 >= 0.0
        and drawn.x1 <= width_in
        and drawn.y1 <= height_in
    )
    if not inside or pixels != (frame.width_px, frame.height_px):
        message = (
            f"a chart of {pixels[0]} by {pixels[1]} pixels drawn from"
            f" {drawn.x0:.3f} to {drawn.x1:.3f} by {drawn.y0:.3f} to {drawn.y1:.3f}"
            f" inches leaves its {width_in:g} by {height_in:g} inch frame"
        )
        raise ValueError(message)
    return png


def asset_figure_name(kind: str, label: str) -> str:
    """Return the file name a per-asset figure of ``kind`` carries for ``label``."""
    return f"{kind}_{label.lower()}.png"


def utc_ms(stamp_ms: float) -> datetime:
    """Return the UTC datetime that ``stamp_ms`` epoch milliseconds name."""
    return datetime.fromtimestamp(stamp_ms / 1000.0, tz=timezone.utc)


def bar_start_ms(when: datetime) -> int:
    """Return the opening, in epoch ms, of the ``BAND_BAR_MS`` bar holding ``when``."""
    stamp_ms = int(when.timestamp() * 1000)
    return stamp_ms - stamp_ms % BAND_BAR_MS


def bar_time(when: datetime) -> datetime:
    """Return the ``bar_start_ms`` of ``when`` as a UTC datetime."""
    return utc_ms(bar_start_ms(when))


def chart_window(fills: Sequence[Fill]) -> tuple[int, int]:
    """Return the ``bar_start_ms`` of the earliest and the latest of ``fills``."""
    return (
        bar_start_ms(min(fill.when for fill in fills)),
        bar_start_ms(max(fill.when for fill in fills)),
    )


def window_candles(
    rows: Sequence[Sequence[float]],
    fills: Sequence[Fill],
) -> list[Candle]:
    """Return the ``chart_window`` ``rows`` as ``Candle``, led by band warm-up rows."""
    start_ms, end_ms = chart_window(fills)
    stamps = [row[0] for row in rows]
    first = max(bisect_left(stamps, start_ms) - (CHART_BAND.period - 1), 0)
    return candles_from_raw(rows[first : bisect_right(stamps, end_ms)])


def candle_band(candles: Sequence[Candle]) -> list[BandBar]:
    """Return a ``BandBar`` for every one of ``candles`` that ``CHART_BAND`` covers."""
    closes = [candle.close for candle in candles]
    span = CHART_BAND.period
    return [
        BandBar(
            start_ms=int(candle.timestamp),
            upper=entry[0],
            middle=entry[1],
            lower=entry[2],
            flat=_window_has_no_range(closes[index - span + 1 : index + 1]),
        )
        for index, (candle, entry) in enumerate(
            zip(candles, CHART_BAND.bands(list(candles)), strict=True),
        )
        if entry is not None
    ]


def market_cycle_count(rows: Sequence[Sequence[float]], fills: Sequence[Fill]) -> int:
    """Return how many ``cycle_ends`` the ``window_points`` of ``fills``' chart window
    hold at ``default_zone_pct``."""
    if not fills:
        return 0
    candles = window_candles(rows, fills)
    start_ms, _ = chart_window(fills)
    first = bisect_left([candle.timestamp for candle in candles], start_ms)
    return len(cycle_ends(window_points(candles, default_zone_pct(), first)))


def lacking_spans(
    rows: Sequence[Sequence[float]],
    start_ms: int,
    end_ms: int,
) -> list[tuple[int, int]]:
    """Return the first and last opening of each stretch of ``start_ms`` to ``end_ms``
    before the first or after the last of ``rows``."""
    if not rows:
        return [(start_ms, end_ms)]
    first_ms = int(rows[0][0])
    last_ms = int(rows[-1][0])
    spans: list[tuple[int, int]] = []
    if start_ms < first_ms:
        spans.append((start_ms, min(first_ms - BAND_BAR_MS, end_ms)))
    if end_ms > last_ms:
        spans.append((max(last_ms + BAND_BAR_MS, start_ms), end_ms))
    return spans


def uncovered_spans(
    rows: Sequence[Sequence[float]],
    fills: Sequence[Fill],
) -> list[tuple[int, int]]:
    """Return the first and last opening of each ``chart_window`` gap in ``rows``."""
    return lacking_spans(rows, *chart_window(fills))


def uncovered_text(spans: Sequence[tuple[int, int]]) -> str:
    """Return the dates ``spans`` from ``uncovered_spans`` name, or an empty string."""
    if not spans:
        return ""
    dates = ", ".join(
        f"{day_label(utc_ms(first))} to {day_label(utc_ms(last))}"
        for first, last in spans
    )
    return f"no {BAND_BAR_NAME} candles {dates}"


@dataclass(frozen=True)
class BoundReading:
    """One ``direction``'s ``pairs`` against ``lower`` and its ``unpaired`` causes."""

    direction: str
    lower_side: str
    lower: int
    pairs: int
    unpaired: tuple[tuple[str, int], ...]


@dataclass(frozen=True)
class BasePairs:
    """One base's ``venue_orders``, ``motd_pct`` and the ``motd_pairs`` they form."""

    orders: tuple[Order, ...]
    motd_pct: float
    pairs: tuple[CyclePair, ...]


def base_pairs(orders: Sequence[Order], motd_pct: float) -> BasePairs:
    """Return ``orders``, ``motd_pct`` and their ``motd_pairs`` as one ``BasePairs``."""
    return BasePairs(tuple(orders), motd_pct, motd_pairs(orders, motd_pct))


def bound_reading(base: BasePairs, direction: str) -> BoundReading:
    """Return ``base``'s ``direction`` pairs against the smaller side of its orders."""
    sells = sum(1 for order in base.orders if order.side == "sell")
    side = "sell" if sells <= len(base.orders) - sells else "buy"
    held = [pair for pair in base.pairs if pair.direction == direction]
    paired = {pair.scrum if side == "sell" else pair.fold for pair in held}
    opens = OPENING_SIDE[direction] == side
    runs = side_runs(base.orders)
    causes: Counter[str] = Counter()
    for at, run in enumerate(runs):
        if run[0].side != side:
            continue
        beside_at = at + 1 if opens else at - 1
        beside = runs[beside_at] if 0 <= beside_at < len(runs) else []
        causes.update(
            unpaired_cause(order, run, beside, base.motd_pct, opens=opens)
            for order in run
            if order not in paired
        )
    return BoundReading(
        direction,
        f"{side}s",
        sum(1 for order in base.orders if order.side == side),
        len(held),
        tuple((cause, causes[cause]) for cause in UNPAIRED_CAUSES),
    )


def sale_usd(pair: CyclePair) -> float:
    """Return what ``pair.scrum`` raised on ``pair.units``, after its share of the sale fee."""
    return pair.units * (pair.scrum.price - pair.scrum.fee / pair.scrum.qty)


def unit_cost_usd(order: Order) -> float:
    """Return what ``order`` paid per unit: its ``price`` plus its ``fee`` spread over ``qty``."""
    return order.price + order.fee / order.qty


def gain_usd(pair: CyclePair) -> float:
    """Return ``sale_usd`` less what ``pair.fold`` paid to buy ``pair.units`` back."""
    return sale_usd(pair) - pair.units * unit_cost_usd(pair.fold)


def captured_usd(pair: CyclePair) -> float:
    """Return the cost of ``pair.extra_units`` the pair's own ``gain_usd`` could pay."""
    return min(pair.extra_units * unit_cost_usd(pair.fold), max(0.0, gain_usd(pair)))


def sale_share_pct(pair: CyclePair, usd: float) -> float:
    """Return ``usd`` as a percent of ``pair.units`` at the ``pair.scrum`` price."""
    return usd / (pair.units * pair.scrum.price) * 100.0


def split_hundredths(gain: float, captured: float) -> tuple[int, int, int]:
    """Return ``gain``, ``captured`` and ``gain`` less ``captured``, in hundredths."""
    gain_hundredths = round(gain * 100)
    captured_hundredths = round(captured * 100)
    return gain_hundredths, captured_hundredths, gain_hundredths - captured_hundredths


def split_dollars(pairs: Sequence[CyclePair]) -> list[str]:
    """Return the summed gain, captured and preserved of ``pairs`` as dollar cells."""
    cents = split_hundredths(
        math.fsum(gain_usd(pair) for pair in pairs),
        math.fsum(captured_usd(pair) for pair in pairs),
    )
    return [f"${value / 100:,.2f}" for value in cents]


def label_candles(
    labels: Mapping[str, str],
    candles: Mapping[str, list[list[float]]],
) -> dict[str, list[list[float]]]:
    """Return ``candles`` keyed by each base's label in ``labels``."""
    return {label: candles.get(asset) or [] for asset, label in labels.items()}


def _draw_candles(axis: Axes, candles: Sequence[Candle]) -> None:
    """Draw each of ``candles`` as a line from its low to its high at its opening."""
    if not candles:
        return
    axis.vlines(
        np.asarray([utc_ms(candle.timestamp) for candle in candles]),
        [candle.low for candle in candles],
        [candle.high for candle in candles],
        color=ink("ink_faint"),
        linewidth=0.6,
        zorder=1,
        label=f"{BAND_BAR_NAME} candles ({len(candles):,})",
    )


def _draw_band(axis: Axes, band: Sequence[BandBar]) -> str:
    """Shade the ``candle_band`` channel on axis and return the title note naming it."""
    if not band:
        return "no band"
    stamps = np.asarray([utc_ms(bar.start_ms) for bar in band])
    setting = f"Bollinger {CHART_BAND.period} / {CHART_BAND.std_dev:g}"
    axis.fill_between(
        stamps,
        [bar.lower for bar in band],
        [bar.upper for bar in band],
        color=ink("rule"),
        alpha=BAND_FILL_ALPHA,
        linewidth=0.0,
        zorder=0,
        label=f"{setting} sigma",
    )
    for line, style, depth in (
        ([bar.upper for bar in band], "-", 1.5),
        ([bar.lower for bar in band], "-", 1.5),
        ([bar.middle for bar in band], (0, (4, 3)), 0.4),
    ):
        axis.plot(stamps, line, color=ink("ink_mute"), lw=0.4, ls=style, zorder=depth)
    return f"{setting} on {BAND_BAR_NAME} candles"


ORDER_MARKS = {
    "buy": ("^", BUY_PEN, "Fold, the buy order"),
    "sell": ("v", SELL_PEN, "Scrum, the sell order"),
}


def _draw_orders(axis: Axes, orders: Sequence[Order]) -> dict[str, str]:
    """Mark each Fold as an up triangle, each Scrum as a down triangle, and return each side's pen."""
    pens: dict[str, str] = {}
    for side, (marker, pen_at, name) in ORDER_MARKS.items():
        own = [order for order in orders if order.side == side]
        pens[side] = series()[pen_at]
        axis.plot(
            np.asarray([bar_time(order.when) for order in own]),
            [order.price for order in own],
            linestyle="none",
            marker=marker,
            markersize=ORDER_MARKER_PT,
            markeredgewidth=ORDER_EDGE_PT,
            markeredgecolor=ink("bg"),
            color=pens[side],
            zorder=2,
            label=f"{name} ({len(own):,})",
        )
    return pens


def _draw_pairs(gains: Axes, pairs: Sequence[CyclePair], cycles: int) -> None:
    """Mark each ``gain_usd`` of ``pairs`` on ``gains`` at its later order, its stem split at ``captured_usd``."""
    gains.axhline(0.0, color=ink("ink_strong"), linewidth=0.8)
    gains.set_ylabel("gain, %")
    beside = f"beside {cycles:,} market {'cycle' if cycles == 1 else 'cycles'}"
    if not pairs:
        gains.set_title(
            f"no {SCRUM_FOLD} or {FOLD_SCRUM} pair, {beside}",
            loc="left",
            fontsize=size("cap"),
            color=ink("ink_mute"),
        )
        return
    places = np.asarray([bar_time(pair.closer.when) for pair in pairs])
    shares = [sale_share_pct(pair, gain_usd(pair)) for pair in pairs]
    captured = [sale_share_pct(pair, captured_usd(pair)) for pair in pairs]
    gains.vlines(
        places,
        0.0,
        captured,
        colors=ink("accent"),
        linewidth=DATA_LINE_PT,
        zorder=1.5,
        label="captured, held as the Fold's extra units",
    )
    gains.vlines(
        places,
        captured,
        shares,
        colors=series()[PRESERVED_PEN],
        linewidth=DATA_LINE_PT,
        zorder=1.5,
        label="preserved, kept as dollars",
    )
    for won, pen, name in ((True, "win", "gained"), (False, "loss", "lost")):
        held = [at for at, share in enumerate(shares) if (share > 0.0) == won]
        if not held:
            continue
        gains.scatter(
            places[held],
            [shares[at] for at in held],
            color=ink(pen),
            s=DOT_PT**2,
            linewidths=0.0,
            zorder=2,
            label=f"a pair that {name} after fees",
        )
    counts = Counter(pair.direction for pair in pairs)
    gained = sum(1 for share in shares if share > 0.0)
    gains.set_title(
        f"{counts[SCRUM_FOLD]} {SCRUM_FOLD} and {counts[FOLD_SCRUM]} {FOLD_SCRUM}"
        f" pairs, {beside}\n{gained} gained after fees; median gain"
        f" {median(shares):+.2f}% of the sale,\neach split into captured and preserved",
        loc="left",
        fontsize=size("cap"),
        color=ink("ink_strong"),
    )


def _draw_uncovered(axis: Axes, spans: Sequence[tuple[int, int]]) -> None:
    """Hatch each of ``spans`` on axis and name its dates with ``uncovered_text``
    from its outer edge."""
    left, right = axis.get_xlim()
    for first, last in spans:
        opening = float(date2num(utc_ms(first)))
        closing = float(date2num(utc_ms(last + BAND_BAR_MS)))
        axis.axvspan(
            opening,
            closing,
            facecolor=ink("bg_subtle"),
            edgecolor=ink("rule"),
            hatch="///",
            linewidth=0.0,
            zorder=0,
        )
        leftward = opening + closing < left + right
        axis.text(
            opening if leftward else closing,
            0.02,
            uncovered_text([(first, last)]),
            transform=axis.get_xaxis_transform(),
            ha="left" if leftward else "right",
            va="bottom",
            fontsize=size("cap"),
            color=ink("ink_mute"),
        )


def sale_ratio_text(ratio: float | None) -> str:
    """Return ``ratio`` to three places, or "not read" where it is None."""
    return "not read" if ratio is None else f"{ratio:.3f}"


def price_label(value: float, _position: float | None = None) -> str:
    """Return ``value`` as a decimal of ``PRICE_LABEL_DIGITS`` significant digits."""
    return np.format_float_positional(
        value,
        precision=PRICE_LABEL_DIGITS,
        unique=False,
        fractional=False,
        trim="-",
    )


def _label_plain_axis(axis: Any) -> None:
    """Label ``axis`` in plain decimals: ``PRICE_LOG_SUBS`` per decade when logarithmic,
    no offset or multiplier when linear."""
    if axis.get_scale() == "log":
        axis.get_major_locator().set_params(subs=PRICE_LOG_SUBS)
        axis.set_major_formatter(price_label)
        axis.set_tick_params(which="minor", label1On=False)
        return
    axis.axes.ticklabel_format(axis=axis.axis_name, style="plain", useOffset=False)


def _label_price_axis(axis: Axes, prices: Sequence[float]) -> None:
    """Scale ``axis`` to ``prices``, logarithmic past ``LOG_AXIS_SPAN``, and label it
    with ``_label_plain_axis``."""
    lowest = min(prices, default=0.0)
    if lowest > 0 and max(prices) / lowest > LOG_AXIS_SPAN:
        axis.set_yscale("log")
    _label_plain_axis(axis.yaxis)


def _place_legend(
    figure: Figure, handles: Sequence[Any], names: Sequence[str], spot: LegendSpot
) -> None:
    """Add ``figure``'s legend of ``handles`` and ``names``, its ``spot.loc`` corner at
    ``spot``."""
    figure.legend(
        handles,
        names,
        loc=spot.loc,
        bbox_to_anchor=(spot.x, spot.y),
        ncols=spot.columns,
    )


def _draw_vwap(
    layout: BaseLayout,
    label: str,
    fills: Sequence[Fill],
    rows: Sequence[Sequence[float]],
    fill_total: int,
    pairs: Sequence[CyclePair] = (),
    ratio: float | None = None,
    cycles: int = 0,
) -> Figure:
    """Return ``label``'s chart on ``layout``: its whole window, its pairs beside its
    ``cycles`` and its net units."""
    times, buy_v, sell_v, held = trajectory(fills)
    stamps = np.asarray([bar_time(when) for when in times])
    candles = window_candles(rows, fills)
    start_ms, _ = chart_window(fills)
    drawn = [candle for candle in candles if candle.timestamp >= start_ms]
    figure = _chart_figure(layout.frame)
    price = figure.add_axes(layout.price)
    changes = figure.add_axes(layout.pairs, sharex=price)
    units = figure.add_axes(layout.units, sharex=price)
    note = _draw_band(price, candle_band(candles))
    _draw_candles(price, drawn)
    pens = _draw_orders(price, venue_orders(fills))
    marker = "o" if fill_total <= STEP_DOT_MAX_FILLS else "None"
    for side, line in (("buy", buy_v), ("sell", sell_v)):
        price.plot(
            stamps,
            line,
            color=pens[side],
            lw=DATA_LINE_PT,
            marker=marker,
            markersize=DOT_PT,
            markeredgewidth=0.0,
            zorder=3,
            label=f"running {side} VWAP",
        )
    _draw_pairs(changes, pairs, cycles)
    _draw_uncovered(price, uncovered_spans(rows, fills))
    _label_price_axis(price, [fill.price for fill in fills])
    price.set_ylabel(f"{label} price, USD")
    price.set_title(f"{label} — {fill_total} fills, {note}")
    _place_legend(figure, *price.get_legend_handles_labels(), layout.legend)
    pair_handles, pair_names = changes.get_legend_handles_labels()
    if pair_handles:
        _place_legend(figure, pair_handles, pair_names, layout.pairs_legend)
    price.tick_params(labelbottom=False)
    changes.tick_params(labelbottom=False)
    units.fill_between(
        stamps,
        held,
        0.0,
        color=ink("accent"),
        alpha=0.35,
        linewidth=0.0,
    )
    units.plot(stamps, held, color=ink("accent"), lw=1.0)
    units.set_ylabel("net units")
    units.set_title(
        f"net units, buys less sells; sell VWAP over buy VWAP {sale_ratio_text(ratio)}",
        loc="left",
        fontsize=size("cap"),
        color=ink("ink_strong"),
    )
    _label_plain_axis(changes.yaxis)
    _label_plain_axis(units.yaxis)
    units.xaxis.set_major_formatter(DateFormatter("%d %b"))
    return figure


def label_groups(
    labels: Mapping[str, str], fills: Sequence[Fill]
) -> dict[str, list[Fill]]:
    """Return ``fills`` grouped by each base's label in ``labels``, in export order."""
    groups: dict[str, list[Fill]] = {}
    for fill in fills:
        groups.setdefault(labels[fill.asset], []).append(fill)
    return groups


def busiest(groups: Mapping[str, Sequence[Fill]]) -> list[str]:
    """Return the labels of ``groups``, most fills first."""
    return sorted(groups, key=lambda label: len(groups[label]), reverse=True)


def _draw_combined(
    groups: Mapping[str, Sequence[Fill]], layout: CombinedLayout
) -> Figure:
    """Return a chart on ``layout`` of the ``COMBINED_BASES`` busiest labels' indexed
    buy VWAPs."""
    ranked = busiest(groups)
    pens = accessible_series()
    figure = _chart_figure(layout.frame)
    axis = figure.add_axes(layout.panel)
    for place, label in enumerate(ranked[:COMBINED_BASES]):
        times, buy_v, _, _ = trajectory(groups[label])
        first = next((value for value in buy_v if not math.isnan(value)), 0.0)
        if first <= 0.0:
            continue
        axis.plot(
            np.asarray(times),
            [value / first for value in buy_v],
            color=pens[place % len(pens)],
            lw=1.5,
            ls="-" if place < len(pens) else (0, (5, 2)),
            label=f"{label} ({len(groups[label])})",
        )
    axis.axhline(1.0, color=ink("rule"), lw=0.8)
    _label_plain_axis(axis.yaxis)
    axis.set_ylabel("running buy VWAP / first buy VWAP")
    axis.set_title("Running buy VWAP, each asset indexed\nto its own first buy VWAP")
    _place_legend(figure, *axis.get_legend_handles_labels(), layout.legend)
    axis.xaxis.set_major_formatter(DateFormatter("%d %b"))
    quotes = " and ".join(sorted(QUOTE_ASSETS))
    figure.text(
        *layout.note,
        f"{len(groups)} charted bases. {quotes} are excluded as quote currencies.",
        fontsize=size("cap"),
        color=ink("ink_mute"),
    )
    return figure


RETIRED_FIGURES = ("cycle", "trace")


def chart_pictures(
    evidence: Evidence, base: BaseLayout, combined: CombinedLayout
) -> list[tuple[str, bytes, str]]:
    """Return ``vwap_combined.png`` and each label's chart as PNG bytes on ``base`` or
    ``combined``, each with its note."""
    groups = label_groups(evidence.labels, evidence.fills)
    rows = label_candles(evidence.labels, evidence.filled_candles)
    counted = {
        row.label: row
        for row in base_rows(evidence.fills, evidence.labels, dict(evidence.base_fills))
    }
    pairs = {label: one.pairs for label, one in evidence.pairs}
    cycles = dict(evidence.market_cycles)
    combined_png = chart_png(_draw_combined(groups, combined), combined.frame)
    out = [("vwap_combined.png", combined_png, "")]
    for label in sorted(evidence.labels.values()):
        name = asset_figure_name("vwap", label)
        held = groups.get(label)
        if not held:
            out.append((name, b"", f"absent - no fill for {label} in the record"))
            continue
        chart = _draw_vwap(
            base,
            label,
            held,
            rows[label],
            fill_total=counted[label].fills,
            pairs=pairs.get(label, ()),
            ratio=sell_over_buy(counted[label]),
            cycles=cycles.get(label, 0),
        )
        gaps = uncovered_text(uncovered_spans(rows[label], held))
        out.append((name, chart_png(chart, base.frame), gaps))
    return out


def slide_pictures(evidence: Evidence | None) -> dict[str, bytes]:
    """Return each ``chart_pictures`` PNG drawn on ``SLIDE_BASE`` and
    ``SLIDE_COMBINED_LAYOUT``, by file name."""
    if evidence is None:
        return {}
    drawn = chart_pictures(evidence, SLIDE_BASE, SLIDE_COMBINED_LAYOUT)
    return {name: png for name, png, _ in drawn if png}


def hex_ink(channels: Sequence[float] | np.ndarray) -> str:
    """Return 0-to-1 ``channels`` as a ``#rrggbb`` string."""
    return "#" + "".join(f"{round(255 * float(value)):02x}" for value in channels)


def portfolio_pens(chart: PortfolioChart) -> list[str]:
    """Return the ``series`` entries clearing the large-text floor on ``chart``'s corner
    pixel, highest contrast first."""
    corner = hex_ink(chart.pixels[0, 0])
    readings = {
        colour: validate_contrast(colour, corner, large_text=True)
        for colour in series()
    }
    clearing = [colour for colour, (clears, _) in readings.items() if clears]
    return sorted(clearing, key=lambda colour: readings[colour][1], reverse=True)


def _draw_portfolio(
    chart: PortfolioChart, lines: Sequence[tuple[str, Sequence[tuple[datetime, float]]]]
) -> Figure:
    """Return ``chart``'s picture on ``SLIDE_CHART`` with each named line of daily
    closes spread over its line's height."""
    figure, axis = _portfolio_axis(chart)
    pens = portfolio_pens(chart) or series()
    for place, (name, closes) in enumerate(lines):
        if not closes:
            continue
        axis.plot(
            *trace_path(chart, closes),
            color=pens[place % len(pens)],
            lw=PORTFOLIO_LINE_PT,
            label=name,
        )
    if axis.get_legend_handles_labels()[0]:
        axis.legend(loc="upper left", labelcolor="linecolor", frameon=False)
    return figure


def trace_path(
    chart: PortfolioChart, closes: Sequence[tuple[datetime, float]]
) -> tuple[list[float], list[float]]:
    """Return the ``trace_points`` columns and rows, with a NaN break where a day with
    no close lies between two closes."""
    columns: list[float] = []
    rows: list[float] = []
    for at, (column, row) in enumerate(trace_points(chart, closes)):
        if at and (closes[at][0].date() - closes[at - 1][0].date()).days > 1:
            columns.append(math.nan)
            rows.append(math.nan)
        columns.append(column)
        rows.append(row)
    return columns, rows


def _portfolio_axis(chart: PortfolioChart) -> tuple[Figure, Axes]:
    """Return a ``SLIDE_CHART`` figure and its one axis drawing ``chart``'s picture in
    pixel units."""
    figure = _chart_figure(SLIDE_CHART)
    axis = figure.add_axes((0.0, 0.0, 1.0, 1.0))
    height, width = chart.pixels.shape[:2]
    axis.imshow(chart.pixels, extent=(0.0, float(width), float(height), 0.0))
    axis.set_xlim(0.0, float(width))
    axis.set_ylim(float(height), 0.0)
    axis.set_axis_off()
    return figure, axis


def trace_points(
    chart: PortfolioChart, closes: Sequence[tuple[datetime, float]]
) -> list[tuple[float, float]]:
    """Return each close as a pixel point: its ``portfolio_column``, and its price
    spread over ``chart.bottom`` to ``chart.top``."""
    prices = [price for _, price in closes]
    low, high = min(prices), max(prices)
    spread = high - low
    reach = chart.bottom - chart.top
    return [
        (
            portfolio_column(chart, when) + 0.5,
            chart.bottom
            + 0.5
            - ((price - low) / spread if spread > 0 else 0.5) * reach,
        )
        for when, price in closes
    ]


def oklab(channels: np.ndarray) -> np.ndarray:
    """Return the OKLab coordinates of each row of 0-to-1 sRGB ``channels``."""
    linear = np.where(
        channels <= SRGB_KNEE,
        channels / SRGB_SLOPE,
        ((channels + SRGB_OFFSET) / (1.0 + SRGB_OFFSET)) ** SRGB_GAMMA,
    )
    lab: np.ndarray = np.cbrt(linear @ OKLAB_LMS.T) @ OKLAB_LAB.T
    return lab


def trace_pens(ground: Sequence[float], count: int) -> list[tuple[float, float, float]]:
    """Return ``count`` grid colours clearing the large-text floor on ``ground``, each
    farthest in ``oklab`` from those before."""
    levels = np.linspace(0.0, 1.0, PERSPECTIVE_PEN_LEVELS)
    grid = np.stack(np.meshgrid(levels, levels, levels, indexing="ij"), axis=-1)
    grid = grid.reshape(-1, 3)
    corner = hex_ink(ground)
    keep = [validate_contrast(hex_ink(one), corner, large_text=True)[0] for one in grid]
    grid = grid[np.array(keep, dtype=bool)]
    if len(grid) < count:
        message = f"{count} lines need {count} colours and {len(grid)} clear {corner}"
        raise ValueError(message)
    lab = oklab(grid)
    seeds = oklab(np.array((tuple(ground), PORTFOLIO_LINE_RGB), dtype=float))
    nearest = np.linalg.norm(lab[:, None, :] - seeds[None, :, :], axis=2).min(axis=1)
    pens: list[tuple[float, float, float]] = []
    for _ in range(count):
        at = int(np.argmax(nearest))
        red, green, blue = (float(value) for value in grid[at])
        pens.append((red, green, blue))
        nearest = np.minimum(nearest, np.linalg.norm(lab - lab[at], axis=1))
    return pens


def pen_gap(pens: Sequence[Sequence[float]]) -> float:
    """Return the smallest ``oklab`` distance between two of ``pens``, or infinity for
    fewer than two."""
    if len(pens) < 2:
        return math.inf
    lab = oklab(np.array(pens, dtype=float))
    gaps = np.linalg.norm(lab[:, None, :] - lab[None, :, :], axis=2)
    np.fill_diagonal(gaps, math.inf)
    return float(gaps.min())


def staggered(length: int, rank: int, count: int) -> list[int]:
    """Return each index below ``length``, from ``rank``'s share of ``count`` along,
    then outward on both sides."""
    start = min(length - 1, (2 * rank + 1) * length // (2 * count))
    order = [start]
    for step in range(1, length):
        order.extend(at for at in (start + step, start - step) if 0 <= at < length)
    return order


def boxes_meet(one: Sequence[float], other: Sequence[float]) -> bool:
    """Return True when boxes ``one`` and ``other``, as left, bottom, right and top,
    share a point."""
    return (
        one[0] <= other[2]
        and other[0] <= one[2]
        and one[1] <= other[3]
        and other[1] <= one[3]
    )


class LabelRoom:
    """The pixel ``edge`` every label box stays inside, and each placed label's
    ``taken`` box."""

    def __init__(self, edge: tuple[float, float, float, float]) -> None:
        """Hold ``edge`` as left, bottom, right and top, with no box taken."""
        self.edge = edge
        self.taken: list[tuple[float, float, float, float]] = []

    def free(self, box: tuple[float, float, float, float]) -> bool:
        """Return True when ``box`` sits inside ``edge`` and meets no ``taken`` box."""
        left, bottom, right, top = self.edge
        inside = (
            left <= box[0] and box[2] <= right and bottom <= box[1] and box[3] <= top
        )
        return inside and not any(boxes_meet(box, other) for other in self.taken)


def place_label(
    axis: Axes,
    name: str,
    style: Mapping[str, Any],
    points: Sequence[tuple[float, float]],
    spot: tuple[int, int],
    room: LabelRoom,
) -> float:
    """Draw ``name`` at the first ``staggered`` point whose padded box ``room`` holds
    free, returning its size or 0.0."""
    renderer = cast("FigureCanvasAgg", axis.figure.canvas).get_renderer()
    for size_pt in PERSPECTIVE_LABEL_SIZES:
        label = axis.text(*points[0], name, fontsize=size_pt, **style)
        measured = label.get_window_extent(renderer).padded(PERSPECTIVE_LABEL_PAD_PX)
        anchor = axis.transData.transform(points[0])
        for at in staggered(len(points), *spot):
            step_x, step_y = axis.transData.transform(points[at]) - anchor
            box = (
                float(measured.x0 + step_x),
                float(measured.y0 + step_y),
                float(measured.x1 + step_x),
                float(measured.y1 + step_y),
            )
            if room.free(box):
                label.set_position(points[at])
                room.taken.append(box)
                return size_pt
        label.remove()
    return 0.0


@dataclass(frozen=True)
class PerspectiveDrawing:
    """The ``_draw_perspective`` figure, its pens, each label's size, and its meeting
    and stray label counts."""

    figure: Figure
    pens: list[tuple[float, float, float]]
    sizes: list[float]
    meetings: int
    strays: int


def label_faults(axis: Axes) -> tuple[int, int]:
    """Return the pairs of ``axis`` texts whose drawn boxes meet, and the texts whose
    box misses their anchor."""
    renderer = cast("FigureCanvasAgg", axis.figure.canvas).get_renderer()
    boxes = [text.get_window_extent(renderer) for text in axis.texts]
    anchors = [axis.transData.transform(text.get_position()) for text in axis.texts]
    meetings = sum(
        boxes[one].overlaps(boxes[other])
        for one in range(len(boxes))
        for other in range(one + 1, len(boxes))
    )
    strays = sum(
        not box.contains(float(x), float(y))
        for box, (x, y) in zip(boxes, anchors, strict=True)
    )
    return meetings, strays


def _draw_perspective(
    chart: PortfolioChart, perspective: Perspective
) -> PerspectiveDrawing:
    """Return ``chart``'s picture with each drawn asset's thin ``trace_pens`` line and
    its ``place_label`` name."""
    from matplotlib.patheffects import withStroke

    figure, axis = _portfolio_axis(chart)
    axis.apply_aspect()
    drawn = perspective.drawn()
    ground = tuple(float(value) for value in chart.pixels[0, 0])
    pens = trace_pens(ground, len(drawn))
    corners = axis.transData.transform(
        ((chart.left, chart.top), (chart.right + 1.0, chart.bottom + 1.0))
    )
    left, right = sorted(float(x) for x in corners[:, 0])
    low, high = sorted(float(y) for y in corners[:, 1])
    room = LabelRoom((left, low, right, high))
    outline = withStroke(linewidth=PERSPECTIVE_OUTLINE_PT, foreground=hex_ink(ground))
    sizes: list[float] = []
    for rank, ((asset, closes), pen) in enumerate(zip(drawn, pens, strict=True)):
        points = trace_points(chart, closes)
        axis.plot(*trace_path(chart, closes), color=pen, lw=PERSPECTIVE_LINE_PT)
        style = {
            "color": pen,
            "fontweight": "bold",
            "ha": "center",
            "va": "center",
            "zorder": 3,
            "path_effects": [outline],
        }
        sizes.append(place_label(axis, asset, style, points, (rank, len(drawn)), room))
    figure.canvas.draw()
    meetings, strays = label_faults(axis)
    return PerspectiveDrawing(figure, pens, sizes, meetings, strays)


def portfolio_pictures(evidence: Evidence, chart: PortfolioChart) -> dict[str, bytes]:
    """Return each charted base's ``_draw_portfolio`` picture and the
    ``PORTFOLIO_NAMED`` bases' picture, by file name."""
    assets = {label: asset for asset, label in evidence.labels.items()}
    labels = sorted(label_groups(evidence.labels, evidence.fills))
    closes = {
        label: portfolio_closes(chart, evidence.filled_candles.get(assets[label], []))
        for label in labels
    }
    out = {
        asset_figure_name("portfolio", label): chart_png(
            _draw_portfolio(chart, [(assets[label], closes[label])]), SLIDE_CHART
        )
        for label in labels
        if closes[label]
    }
    named = [
        (assets[label], closes[label]) for label in PORTFOLIO_NAMED if closes.get(label)
    ]
    if named:
        out[PORTFOLIO_NAMED_FIGURE] = chart_png(
            _draw_portfolio(chart, named), SLIDE_CHART
        )
    return out


def perspective_picture(
    chart: PortfolioChart, perspective: Perspective
) -> tuple[bytes, str]:
    """Return the ``_draw_perspective`` PNG and its reading, raising ``DeckFrameError``
    on any label unplaced, meeting another or off its point."""
    drawing = _draw_perspective(chart, perspective)
    names = [asset for asset, _ in perspective.drawn()]
    unplaced = [
        name for name, size_pt in zip(names, drawing.sizes, strict=True) if not size_pt
    ]
    if unplaced or drawing.meetings or drawing.strays:
        drawing.figure.clear()
        fault = (
            f"{PERSPECTIVE_FIGURE}: {len(unplaced)} labels with no free place on their"
            f" own line ({', '.join(unplaced) or 'none'}), {drawing.meetings} label"
            f" pairs meeting, {drawing.strays} labels off their point"
        )
        raise DeckFrameError([fault])
    png = chart_png(drawing.figure, SLIDE_CHART)
    corner = hex_ink(chart.pixels[0, 0])
    lowest = min(
        validate_contrast(hex_ink(pen), corner, large_text=True)[1]
        for pen in drawing.pens
    )
    counted = Counter(drawing.sizes)
    sizes = ", ".join(
        f"{count} at {size_pt:g} points"
        for size_pt, count in sorted(counted.items(), reverse=True)
    )
    gap = pen_gap(drawing.pens)
    reading = (
        f"{len(names)} of {len(perspective.closes)} active target assets drawn, loaded"
        f" after the launch at {perspective.launch:%Y-%m-%d %H:%M} UTC; no close for"
        f" {', '.join(perspective.missing()) or 'none'}; the nearest two colours"
        f" {gap:.3f} apart in OKLab, the lowest contrast {lowest:g} to 1 on {corner};"
        f" labels {sizes}, 0 label pairs meeting, 0 labels off their point"
    )
    return png, reading


def operator_pictures(
    args: argparse.Namespace,
    evidence: Evidence | None,
    chart: PortfolioChart | None,
    pictures: Mapping[str, bytes],
) -> tuple[dict[str, bytes], Perspective | None]:
    """Return ``pictures`` with the ``portfolio_pictures`` and ``perspective_picture``
    of the operator deck, and its ``Perspective``, printing the reading."""
    drawn = dict(pictures)
    if chart is None or evidence is None:
        return drawn, None
    drawn.update(portfolio_pictures(evidence, chart))
    if args.history_dir is None:
        print("portfolio perspective: absent - no --history-dir, so no variables log")
        return drawn, None
    trade_dir = args.history_dir.parent
    cache_dir = args.evidence_dir / CANDLE_CACHE_FOLDER
    perspective = read_perspective(chart, evidence, trade_dir, cache_dir)
    if perspective is None or not perspective.drawn():
        print(
            console_safe(
                f"portfolio perspective: absent - no launch line with a loaded target"
                f" asset holding a close in the trading variables log under {trade_dir}"
            )
        )
        return drawn, perspective
    png, reading = perspective_picture(chart, perspective)
    drawn[PERSPECTIVE_FIGURE] = png
    print(console_safe(f"portfolio perspective: {reading}"))
    return drawn, perspective


def _write_asset_vwap(figures_dir: Path, evidence: Evidence) -> list[tuple[str, str]]:
    """Write each ``chart_pictures`` PNG drawn on ``PAGE_BASE`` into ``figures_dir``,
    and drop ``RETIRED_FIGURES``."""
    for label in sorted(evidence.labels.values()):
        for kind in RETIRED_FIGURES:
            (figures_dir / asset_figure_name(kind, label)).unlink(missing_ok=True)
    out: list[tuple[str, str]] = []
    for name, png, note in chart_pictures(evidence, PAGE_BASE, PAGE_COMBINED_LAYOUT):
        if not png:
            out.append((name, note))
            continue
        figures_dir.mkdir(parents=True, exist_ok=True)
        (figures_dir / name).write_bytes(png)
        out.append((name, f"wrote - {note}" if note else "wrote"))
    return out


def _write_market(
    figures_dir: Path,
    labels: Mapping[str, str],
    candles: Mapping[str, list[list[float]]],
) -> tuple[str, str]:
    """Write the per-base change and the equal-weight index across the common window."""
    name = "evidence_market.png"
    start, end, changes = market_window(candles)
    if not changes:
        return (name, "absent - no tablet covers the common window")
    assets = [asset for asset, _ in changes]
    turn = regime_turn(candles, assets, start, end)
    early = leg_ratios(candles, assets, start, turn)
    late = leg_ratios(candles, assets, turn, end)
    order = sorted(range(len(assets)), key=lambda i: early[i])
    apply_rcparams()
    figure = Figure(figsize=FIGURE_SIZE, dpi=FIGURE_DPI, facecolor=ink("bg"))
    axes = figure.subplots(1, 2)
    places = list(range(len(order)))
    turn_day = datetime.fromtimestamp(turn / 1000.0, tz=timezone.utc)
    end_day = datetime.fromtimestamp(end / 1000.0, tz=timezone.utc)
    start_day = datetime.fromtimestamp(start / 1000.0, tz=timezone.utc)
    stretch_pens = accessible_series()
    axes[0].barh(
        [p + 0.2 for p in places],
        [(early[i] - 1.0) * 100 for i in order],
        height=0.4,
        color=stretch_pens[3],
        label=f"{start_day:%d %b} to {turn_day:%d %b}",
    )
    axes[0].barh(
        [p - 0.2 for p in places],
        [(late[i] - 1.0) * 100 for i in order],
        height=0.4,
        color=stretch_pens[0],
        label=f"{turn_day:%d %b} to {end_day:%d %b}",
    )
    axes[0].set_yticks(places)
    axes[0].set_yticklabels([labels[assets[i]] for i in order])
    axes[0].axvline(0.0, color=ink("ink_strong"), linewidth=1.0)
    axes[0].set_xlabel("change across each stretch, percent")
    _label_plain_axis(axes[0].xaxis)
    axes[0].legend(
        fontsize=size("cap"),
        frameon=False,
        loc="upper center",
        bbox_to_anchor=AXIS_LEGEND_AT,
        ncols=2,
    )
    axes[0].tick_params(labelsize=size("cap") * 0.8, colors=ink("ink_mute"))
    days = list(range(start, end + 1, DAY_MS))
    mean_line: list[float] = []
    median_line: list[float] = []
    for day in days:
        held = sorted(
            close_at(candles[a], day) / close_at(candles[a], start)
            for a, _ in changes
            if close_at(candles[a], start) > 0
        )
        mean_line.append(sum(held) / len(held) if held else float("nan"))
        median_line.append(median(held) if held else float("nan"))
    stamps = [datetime.fromtimestamp(d / 1000.0, tz=timezone.utc) for d in days]
    pens = accessible_series()
    axes[1].plot(stamps, mean_line, color=pens[0], linewidth=1.2, label="equal weight")
    axes[1].plot(
        stamps,
        median_line,
        color=pens[1],
        linewidth=1.2,
        linestyle="--",
        label="median",
    )
    axes[1].axhline(1.0, color=ink("ink_strong"), linewidth=1.0)
    _label_plain_axis(axes[1].yaxis)
    axes[1].axvline(
        turn_day,
        color=ink("ink_strong"),
        linewidth=1.0,
        linestyle=":",
        label=f"{turn_day:%d %b}",
    )
    axes[1].legend(
        fontsize=size("cap"),
        frameon=False,
        loc="upper center",
        bbox_to_anchor=AXIS_LEGEND_AT,
        ncols=3,
    )
    axes[1].set_xlabel("the charted bases indexed to the window start")
    axes[1].tick_params(labelsize=size("cap") * 0.8, colors=ink("ink_mute"))
    figure.autofmt_xdate()
    figure.suptitle(
        "What the market did across the recorded window",
        fontsize=size("h3"),
        color=ink("ink_strong"),
    )
    return (name, _save(figure, figures_dir / name))


def labelled_exports(
    evidence_dir: Path,
) -> tuple[dict[Path, list[Fill]], dict[str, str]]:
    """Return each ``export_files`` export with its ``load_fills`` fills, and the
    ``labels_across`` them; both are empty where ``evidence_dir`` holds no export."""
    indexed = {path: load_fills(path)[0] for path in export_files(evidence_dir)}
    return indexed, labels_across(indexed) if indexed else {}


def store_market_name(raw: bytes) -> tuple[str, str]:
    """Return the exchange and symbol the first readable line of a market file names,
    else two empty strings."""
    for line in raw.split(b"\n"):
        try:
            held = json.loads(line)
        except ValueError:
            continue
        if isinstance(held, dict) and held.get("exchange") and held.get("symbol"):
            return str(held["exchange"]), str(held["symbol"])
    return "", ""


def store_fill(row: Mapping[str, Any], base: str) -> Fill:
    """Return a ``market_rows`` row as a ``Fill`` of ``base``, its stamp cut to the
    whole second."""
    dollars = str(row["fee_currency"]).upper() in QUOTE_ASSETS
    return Fill(
        asset=base,
        when=datetime.fromtimestamp(math.floor(row["timestamp"]), tz=timezone.utc),
        side=str(row["side"]).lower(),
        price=float(row["price"]),
        qty=float(row["amount"]),
        fee=float(row["fee"]) if dollars else 0.0,
    )


def read_store(history_dir: Path) -> StoreReading:
    """Return every market file's ``market_rows`` under ``history_dir``, the dollar
    markets apart, and write nothing there."""
    from src.exchange.history_store import market_rows

    paths = sorted(history_dir.glob(STORE_MARKETS))
    markets: list[StoreMarket] = []
    every: list[dict[str, Any]] = []
    unread = 0
    for path in paths:
        raw = path.read_bytes()
        exchange, symbol = store_market_name(raw)
        record, _, damaged = read_lines(raw, exchange, symbol)
        unread += len(damaged)
        rows = tuple(market_rows(record, 0.0))
        every.extend(rows)
        base, _, quote = symbol.upper().partition("/")
        if not base or quote not in QUOTE_ASSETS or base in QUOTE_ASSETS:
            continue
        markets.append(
            StoreMarket(f"{base}-{quote}", base, exchange=exchange, rows=rows)
        )
    return StoreReading(len(paths), tuple(markets), unread, tuple(every))


def record_window(now: datetime) -> RecordWindow:
    """Return the ``RecordWindow`` from ``BASELINE_DAY`` to where the UTC day of ``now``
    starts."""
    day = now.astimezone(timezone.utc)
    ends = datetime(day.year, day.month, day.day, tzinfo=timezone.utc)
    return RecordWindow(BASELINE_DAY, ends)


def record_fills(store: StoreReading, window: RecordWindow) -> list[RecordEntry]:
    """Return each dollar market row of ``store`` inside ``window`` as a ``RecordEntry``,
    oldest first."""
    opens, ends = window.opens.timestamp(), window.ends.timestamp()
    entries = [
        RecordEntry(store_fill(row, market.base), market.market, str(row["order_id"]))
        for market in store.markets
        for row in market.rows
        if opens <= row["timestamp"] < ends
    ]
    entries.sort(
        key=lambda one: (
            one.fill.when,
            one.fill.asset,
            one.fill.side,
            one.fill.price,
            one.fill.qty,
        )
    )
    return entries


def record_reading(
    store: StoreReading,
    fills: Sequence[Fill],
    window: RecordWindow,
    now: datetime,
) -> RecordReading:
    """Return the ``RecordReading`` of ``store`` and the record ``fills``, each count of
    fills from ``fill_count``."""
    from src.exchange.history_store import fill_count

    opens, ends = window.opens.timestamp(), window.ends.timestamp()
    read_at = now.astimezone(timezone.utc).replace(second=0, microsecond=0)
    charted = [row for market in store.markets for row in market.rows]
    return RecordReading(
        store_files=store.files,
        unread_lines=store.unread,
        earlier_fills=fill_count(store.rows, 0.0, opens),
        fills=fill_count(charted, opens, ends),
        bases=len({fill.asset for fill in fills}),
        opened=min(fill.when for fill in fills),
        closed=max(fill.when for fill in fills),
        window=window,
        store_fills=fill_count(store.rows, opens, read_at.timestamp()),
        read_at=read_at,
    )


def base_fill_counts(
    store: StoreReading, window: RecordWindow
) -> tuple[tuple[str, int], ...]:
    """Return each charted base with the ``fill_count`` of its rows inside ``window``."""
    from src.exchange.history_store import fill_count

    by_base: dict[str, list[dict[str, Any]]] = {}
    for market in store.markets:
        by_base.setdefault(market.base, []).extend(market.rows)
    opens, ends = window.opens.timestamp(), window.ends.timestamp()
    return tuple(
        sorted((base, fill_count(rows, opens, ends)) for base, rows in by_base.items())
    )


def read_evidence(
    evidence_dir: Path,
    motd_pct: float = DEFAULT_MOTD_PCT,
    history_dir: Path | None = None,
    now: datetime | None = None,
) -> Evidence | None:
    """Return the record's ``Evidence`` from ``history_dir``, its labels from the
    exports, its pairs at ``motd_pct``, or None."""
    indexed, labels = labelled_exports(evidence_dir)
    moment = now or datetime.now(timezone.utc)
    store = (
        read_store(history_dir) if history_dir is not None else StoreReading(0, (), 0)
    )
    window = record_window(moment)
    entries = record_fills(store, window)
    fills = [entry.fill for entry in entries]
    if not fills:
        return None
    readings = (
        gate_readings(history_dir.parent, store.markets, window.ends)
        if history_dir is not None
        else {}
    )
    returns = (
        extractor_returns(history_dir.parent, window.ends)
        if history_dir is not None
        else {}
    )
    labels = extend_labels(labels, fills)
    dated = {
        path: export_fills
        for path, export_fills in indexed.items()
        if export_fills
        and max(fill.when for fill in export_fills).date() <= LIVE_EVIDENCE_EXPORT_DAY
    }
    candles = {asset: tablet_candles(asset) for asset in labels}
    cache_dir = evidence_dir / CANDLE_CACHE_FOLDER
    filled = {
        asset: fill_slots(rows, cache_candles(asset, cache_dir))
        for asset, rows in candles.items()
    }
    by_asset: dict[str, list[Fill]] = {}
    for fill in fills:
        by_asset.setdefault(fill.asset, []).append(fill)
    ranked = sorted(by_asset.items(), key=lambda one: labels[one[0]])
    orders = record_orders(entries)
    hodl = hodl_comparison(orders, readings, labels, filled, window.ends, returns)
    return Evidence(
        exports=len(indexed),
        labels=labels,
        fills=fills,
        reading=record_reading(store, fills, window, moment),
        candles=candles,
        filled_candles=filled,
        pairs=tuple(
            (labels[asset], base_pairs(venue_orders(held), motd_pct))
            for asset, held in ranked
        ),
        market_cycles=tuple(
            (labels[asset], market_cycle_count(filled[asset], held))
            for asset, held in ranked
        ),
        live_evidence_fills=tuple(indexed[newest_export(dated)]) if dated else (),
        hodl=hodl,
        falls=held_falls(orders, hodl, filled, window.ends),
        causes=fewer_causes(hodl, orders),
        base_fills=base_fill_counts(store, window),
    )


HODL_LANES = ("fewer", "across", "the same", "more")
HODL_LANE_NAMES = (
    "HODL holds fewer",
    "HODL's range spans the bot",
    "the same",
    "HODL holds more",
)


def _write_hodl_units(figures_dir: Path, hodl: HodlComparison) -> tuple[str, str]:
    """Write one dot per base in the ``HODL_LANES`` lane its HODL units take against its
    bot's on the last day."""
    name = "evidence_hodl_units.png"
    if not hodl.rows:
        return (name, "absent - no base has a first buy in the record")
    rows = list(reversed(hodl.rows))
    lanes = [
        HODL_LANES.index(hodl_side(row.hodl_low, row.hodl_high, row.bot_units))
        for row in rows
    ]
    tones = (ink("win"), ink("ink_mute"), ink("ink_mute"), ink("loss"))
    apply_rcparams()
    figure = Figure(figsize=FIGURE_SIZE, dpi=FIGURE_DPI, facecolor=ink("bg"))
    axis = figure.subplots()
    axis.scatter(lanes, range(len(rows)), color=[tones[lane] for lane in lanes], s=36)
    axis.set_yticks(range(len(rows)))
    axis.set_yticklabels([row.label for row in rows])
    axis.set_xticks(range(len(HODL_LANES)))
    axis.set_xticklabels(HODL_LANE_NAMES)
    axis.set_xlim(-0.5, len(HODL_LANES) - 0.5)
    axis.tick_params(labelsize=size("cap") * 0.8, colors=ink("ink_mute"))
    figure.suptitle(
        f"HODL against each bot, in units held on {long_day(hodl.last_day)}",
        fontsize=size("h3"),
        color=ink("ink_strong"),
    )
    return (name, _save(figure, figures_dir / name))


def _write_hodl_shares(figures_dir: Path, hodl: HodlComparison) -> tuple[str, str]:
    """Write each base's bot value and HODL's two ends at its last close, as shares of the
    bots' whole value."""
    name = "evidence_hodl_shares.png"
    if hodl.bots_usd <= 0.0:
        return (name, "absent - the bots hold no value at the last closes")
    rows = sorted(hodl.priced, key=lambda row: row.bot_units * row.last_price)
    places = list(range(len(rows)))
    lows = [row.hodl_low * row.last_price / hodl.bots_usd for row in rows]
    highs = [row.hodl_high * row.last_price / hodl.bots_usd for row in rows]
    apply_rcparams()
    figure = Figure(figsize=FIGURE_SIZE, dpi=FIGURE_DPI, facecolor=ink("bg"))
    axis = figure.subplots()
    axis.barh(
        [place + 0.2 for place in places],
        [row.bot_units * row.last_price / hodl.bots_usd for row in rows],
        height=0.4,
        color=ink("win"),
        label="the bot holds",
    )
    axis.barh(
        [place - 0.2 for place in places],
        lows,
        height=0.4,
        color=ink("ink_mute"),
        label="HODL at its low end",
    )
    axis.barh(
        [place - 0.2 for place in places],
        [high - low for low, high in zip(lows, highs, strict=True)],
        left=lows,
        height=0.4,
        color=ink("ink_mute"),
        alpha=0.45,
        label="HODL's range",
    )
    axis.set_yticks(places)
    axis.set_yticklabels([row.label for row in rows])
    axis.set_xlabel(
        "share of the bots' whole value, at each base's last recorded candle close up"
        f" to {long_day(hodl.last_day)}"
    )
    _label_plain_axis(axis.xaxis)
    axis.tick_params(labelsize=size("cap") * 0.8, colors=ink("ink_mute"))
    axis.legend(
        fontsize=size("cap"),
        frameon=False,
        loc="upper center",
        bbox_to_anchor=AXIS_LEGEND_AT,
        ncols=3,
    )
    figure.suptitle(
        "Each bot and HODL, as shares of the bots' whole value",
        fontsize=size("h3"),
        color=ink("ink_strong"),
    )
    return (name, _save(figure, figures_dir / name))


def write_evidence_figures(
    figures_dir: Path,
    evidence_dir: Path,
    evidence: Evidence | None,
) -> list[tuple[str, str]]:
    """Write every evidence figure into figures_dir and return each name and outcome."""
    names = [
        "vwap_combined.png",
        asset_figure_name("vwap", "a<NN>"),
        "evidence_hodl_units.png",
        "evidence_hodl_shares.png",
        "evidence_market.png",
    ]
    if evidence is None:
        missing = evidence_dir / TRANSACTIONS_FOLDER
        return [
            (name, f"absent - no History store fill in the record; {missing} adds none")
            for name in names
        ]
    out = _write_asset_vwap(figures_dir, evidence)
    out.append(_write_hodl_units(figures_dir, evidence.hodl))
    out.append(_write_hodl_shares(figures_dir, evidence.hodl))
    out.append(
        _write_live_evidence(
            figures_dir, evidence.labels, evidence.candles, evidence.live_evidence_fills
        )
    )
    return out


def _write_live_evidence(
    figures_dir: Path,
    labels: Mapping[str, str],
    candles: Mapping[str, list[list[float]]],
    fills: Sequence[Fill],
) -> tuple[str, str]:
    """Write the market figure from ``fills``, limited to the bases it holds."""
    if not fills:
        return (
            "evidence_market.png",
            f"absent - no export ends on or before {LIVE_EVIDENCE_EXPORT_DAY}",
        )
    page_assets = {fill.asset for fill in fills}
    page_labels = {
        asset: label for asset, label in labels.items() if asset in page_assets
    }
    page_candles = {asset: candles.get(asset) or [] for asset in page_labels}
    return _write_market(figures_dir, page_labels, page_candles)


def day_label(when: datetime) -> str:
    """Return ``when`` as the manual writes a window bound, with its year and no
    leading zero."""
    return f"{when:%d %b %Y}".lstrip("0")


def base_rows(
    fills: Sequence[Fill],
    labels: Mapping[str, str],
    totals: Mapping[str, int],
) -> list[BaseRow]:
    """Return one ``BaseRow`` per labelled base, most fills first.

    ``trajectory`` supplies both running averages, so a row and a chart line read the
    same two pairs of sums."""
    grouped: dict[str, list[Fill]] = {}
    for fill in fills:
        if fill.asset in labels:
            grouped.setdefault(fill.asset, []).append(fill)
    out: list[BaseRow] = []
    for asset, held in grouped.items():
        times, buy_v, sell_v, _ = trajectory(held)
        drawn_buys = [v for v in buy_v if not math.isnan(v)]
        drawn_sells = [v for v in sell_v if not math.isnan(v)]
        out.append(
            BaseRow(
                label=labels[asset],
                fills=totals[asset],
                buys=sum(1 for f in held if f.side == "buy"),
                sells=sum(1 for f in held if f.side == "sell"),
                first_buy_vwap=drawn_buys[0] if drawn_buys else 0.0,
                final_buy_vwap=drawn_buys[-1] if drawn_buys else 0.0,
                sell_vwap=drawn_sells[-1] if drawn_sells else 0.0,
                opened=min(times),
                closed=max(times),
            )
        )
    out.sort(key=lambda row: (-row.fills, row.label))
    return out


def _reading_lines(reading: RecordReading) -> list[str]:
    """Return the ``RecordReading`` rows as the measurement table and the record slide
    write them."""
    start = long_day(reading.window.opens)
    return [
        f"History store market files | {reading.store_files}",
        f"History store read at | {moment_words(reading.read_at)}",
        f"History store fills since {start} | {reading.store_fills:,}",
        f"Fills in the record | {reading.fills:,}",
        f"Charted bases | {reading.bases}",
        f"First fill | {day_label(reading.opened)}",
        f"Last fill | {day_label(reading.closed)}",
        f"The record ends before | {day_label(reading.window.ends)}",
        f"Store fills before {start} | {reading.earlier_fills:,}",
        f"Store lines no reading reads | {reading.unread_lines}",
    ]


def moment_words(when: datetime) -> str:
    """Return ``when`` as its UTC hour and minute on its ``long_day``."""
    return f"{when:%H:%M} UTC on {long_day(when)}"


def store_line(evidence: Evidence | None, history_dir: Path | None) -> str:
    """Return the line stating the History store's fill counts ``read_evidence`` read
    through ``fill_count``."""
    if history_dir is None:
        return "history store: no folder named, so the record holds no fill"
    if evidence is None:
        return "history store: no fill in the record's window"
    reading = evidence.reading
    start = long_day(reading.window.opens)
    return (
        f"history store: read at {moment_words(reading.read_at)},"
        f" {reading.store_files} market files, {reading.store_fills:,} fills since"
        f" {start}, {reading.earlier_fills:,} before {start},"
        f" {reading.unread_lines} lines unread; the record holds {reading.fills:,}"
        f" fills from {start} and ends before {long_day(reading.window.ends)}"
    )


def record_lines(evidence: Evidence | None, history_dir: Path | None) -> list[str]:
    """Return ``store_line`` and the HODL, fall and cause tallies of ``evidence``."""
    head = store_line(evidence, history_dir)
    if evidence is None:
        return [head]
    hodl = evidence.hodl
    changes = [one for row in hodl.rows for one in row.money_in[1:]]
    side = VALUE_SIDES[hodl_side(hodl.hodl_low_usd, hodl.hodl_high_usd, hodl.bots_usd)]
    tally = (
        f"HODL: {len(hodl.rows)} first buys and {len(changes)} Target Balance changes,"
        f" {sum(1 for one in changes if not one.dated)} without a date,"
        f" {sum(len(untied_changes(row)) for row in hodl.rows)} not in whole cents"
        " and tied to no Extractor Tranche return,"
        f" {sum(len(row.returns) for row in hodl.rows)} Extractor Tranche returns"
        f" left out, {sum(1 for row in hodl.rows if not row.settled)} bases whose"
        f" first buy is above the first reading; HODL holds {side}"
    )
    return [
        head,
        tally,
        fall_tally(evidence.falls),
        cause_tally(evidence.causes),
    ]


HODL_TABLE_SIDES = {
    "fewer": "fewer",
    "more": "more",
    "the same": "the same",
    "across": "fewer to more",
}


def hodl_lines(hodl: HodlComparison) -> list[str]:
    """Return one table row per ``hodl.rows`` entry, by label, as the TA report's HODL
    section prints it."""
    out = [
        "",
        "| Asset | Target Balance changes | Without a date | Not in whole cents, kept"
        " | Extractor returns left out | Money in settled | HODL's units against the"
        " bot's | Bot's buys less sales against HODL's money in |",
        "| --- | ---: | ---: | ---: | ---: | --- | --- | --- |",
    ]
    for row in hodl.rows:
        changes = row.money_in[1:]
        side = HODL_TABLE_SIDES[hodl_side(row.hodl_low, row.hodl_high, row.bot_units)]
        spent = spent_side(
            row.bot_net_usd, math.fsum(one.dollars for one in row.money_in)
        )
        out.append(
            f"| {row.label} | {len(changes)}"
            f" | {sum(1 for one in changes if not one.dated)}"
            f" | {len(untied_changes(row))} | {len(row.returns)}"
            f" | {'yes' if row.settled else 'no'} | {side} | {spent} |"
        )
    return out


VALUE_WORDS = ("higher", "lower")
UNIT_WORDS = ("more", "fewer")


def move_words(before: float, after: float, words: tuple[str, str]) -> str:
    """Return ``after`` against ``before`` as a percentage beside one of ``words``, or
    the same."""
    if before <= 0.0:
        return "not read"
    change = after / before - 1.0
    text = f"{abs(change):.1%}"
    if text == "0.0%":
        return "the same"
    return f"{text} {words[0] if change > 0.0 else words[1]}"


def money_days(row: HodlRow) -> str:
    """Return the day of ``row``'s first buy to the last day its ``money_in``
    reaches."""
    last = max(one.end for one in row.money_in)
    return range_text(when_day(row.money_in[0].end), when_day(last))


def fall_lines(falls: Sequence[HeldFall]) -> list[str]:
    """Return one table row per ``falls`` entry, as the TA report's deepest-fall section
    prints it."""
    out = [
        "",
        (
            "| Asset | Closes read | From | To | Peak | Low"
            " | Held value, low against peak | Close, low against peak"
            " | Units held, low against peak |"
        ),
        "| --- | ---: | --- | --- | --- | --- | ---: | ---: | ---: |",
    ]
    for fall in falls:
        read = f"| {fall.label} | {fall.closes:,}"
        if fall.closes:
            read += f" | {day_label(fall.first_at)} | {day_label(fall.last_at)}"
        else:
            read += " | none | none"
        if fall.peak is None or fall.low is None:
            out.append(f"{read} | none | none | no fall | no fall | no fall |")
            continue
        peak, low = fall.peak, fall.low
        out.append(
            f"{read} | {day_label(peak.at)} | {day_label(low.at)}"
            f" | {move_words(peak.usd, low.usd, VALUE_WORDS)}"
            f" | {move_words(peak.close, low.close, VALUE_WORDS)}"
            f" | {move_words(peak.units, low.units, UNIT_WORDS)} |"
        )
    return out


def fall_detail_lines(falls: Sequence[HeldFall]) -> list[str]:
    """Return each ``falls`` entry's peak and low units, closes and held values, by
    label."""
    out: list[str] = []
    for fall in falls:
        if fall.peak is None or fall.low is None:
            continue
        ends = [
            f"{name} {one.at:%d %b %H:%M} UTC, {one.units:.6g} units at"
            f" {price_label(one.close)} = {amount_text(one.usd)}"
            for name, one in (("peak", fall.peak), ("low", fall.low))
        ]
        moved = move_words(fall.peak.usd, fall.low.usd, VALUE_WORDS)
        out.append(f"held fall {fall.label}: {'; '.join(ends)}; held value {moved}")
    return out


def fall_tally(falls: Sequence[HeldFall]) -> str:
    """Return one line counting ``falls`` by how ``move_words`` reads units held from
    peak to low."""
    moves: Counter[str] = Counter()
    emptied = 0
    steepest = ("", 1.0, 1.0)
    for fall in falls:
        peak, low = fall.peak, fall.low
        if peak is None or low is None:
            continue
        moves[move_words(peak.units, low.units, UNIT_WORDS).rsplit(" ", 1)[-1]] += 1
        emptied += low.usd <= 0.0
        if low.close * steepest[2] < steepest[1] * peak.close:
            steepest = (fall.label, low.close, peak.close)
    falling = sum(moves.values())
    single = sum(1 for fall in falls if fall.closes == 1)
    close_fall = move_words(steepest[2], steepest[1], VALUE_WORDS)
    return (
        f"held falls: {len(falls)} bases, {falling} falling below a running peak and"
        f" {len(falls) - falling} not, {single} of them with one close; at the low the"
        f" units held read fewer on {moves['fewer']}, more on {moves['more']} and the"
        f" same on {moves['same']}; the held value falls to nothing on {emptied}; the"
        f" close falls most on {steepest[0] or 'none'}, {close_fall}"
    )


def cause_tally(causes: Sequence[FewerCause]) -> str:
    """Return one line counting ``causes`` by ``side`` and by each of their
    ``reasons``."""
    sides = Counter(cause.side for cause in causes)
    reasons = Counter(reason for cause in causes for reason in cause.reasons)
    named = "; ".join(
        f"{reason} on {count}" for reason, count in sorted(reasons.items())
    )
    return (
        f"fewer units than HODL: {len(causes)} bases, {sides['more']} at both ends of"
        f" HODL's range and {sides['across']} across it; {named or 'no cause'}"
    )


def cause_lines(causes: Sequence[FewerCause]) -> list[str]:
    """Return one table row per ``causes`` entry, as the TA report's fewer-units section
    prints it."""
    out = [
        "",
        (
            "| Asset | HODL's units against the bot's | HODL's money in"
            " | Last close against HODL's mean buy price"
            " | Bot's held value against HODL's money in | Bot's last buy"
            " | Sales after it | Cause |"
        ),
        "| --- | --- | --- | ---: | ---: | --- | ---: | --- |",
    ]
    for cause in causes:
        row = cause.row
        price = range_text(
            move_words(1.0, cause.price_part(row.hodl_low), VALUE_WORDS),
            move_words(1.0, cause.price_part(row.hodl_high), VALUE_WORDS),
        )
        held = move_words(cause.money_usd, cause.held_usd, VALUE_WORDS)
        bought = "none" if cause.last_buy is None else when_day(cause.last_buy)
        sold = str(cause.sales_after)
        if cause.last_sale is not None:
            sold += f", to {when_day(cause.last_sale)}"
        out.append(
            f"| {row.label} | {HODL_TABLE_SIDES[cause.side]} | {money_days(row)}"
            f" | {price} | {held} | {bought} | {sold} | {'; '.join(cause.reasons)} |"
        )
    return out


def cause_text(unpaired: Sequence[tuple[str, int]]) -> str:
    """Return each ``unpaired`` cause with a count above 0 and its count, or none."""
    return "; ".join(f"{cause} {count}" for cause, count in unpaired if count) or "none"


def bound_lines(evidence: Evidence) -> list[str]:
    """Return one row per label of its two ``bound_reading`` results, and a total."""
    directions = (SCRUM_FOLD, FOLD_SCRUM)
    cycles = dict(evidence.market_cycles)
    out = [
        "",
        f"| Asset | Buys | Sells | Lower | {SCRUM_FOLD} | Short | {FOLD_SCRUM}"
        f" | Short | Market cycles | Unpaired, {SCRUM_FOLD} | Unpaired, {FOLD_SCRUM} |",
        "| --- | ---: | ---: | --- | ---: | ---: | ---: | ---: | ---: | --- | --- |",
    ]
    total: Counter[str] = Counter()
    unpaired: dict[str, Counter[str]] = {one: Counter() for one in directions}
    for label, base in evidence.pairs:
        readings = [bound_reading(base, direction) for direction in directions]
        sells = sum(1 for order in base.orders if order.side == "sell")
        buys = len(base.orders) - sells
        lower = readings[0].lower
        counts = " | ".join(f"{one.pairs} | {lower - one.pairs}" for one in readings)
        causes = " | ".join(cause_text(one.unpaired) for one in readings)
        out.append(
            f"| {label} | {buys} | {sells} | {lower} {readings[0].lower_side}"
            f" | {counts} | {cycles.get(label, 0)} | {causes} |"
        )
        total.update(buys=buys, sells=sells, lower=lower, cycles=cycles.get(label, 0))
        for direction, one in zip(directions, readings, strict=True):
            total[direction] += one.pairs
            unpaired[direction].update(dict(one.unpaired))
    counts = " | ".join(
        f"{total[one]} | {total['lower'] - total[one]}" for one in directions
    )
    causes = " | ".join(cause_text(tuple(unpaired[one].items())) for one in directions)
    out.append(
        f"| All | {total['buys']} | {total['sells']} | {total['lower']}"
        f" | {counts} | {total['cycles']} | {causes} |"
    )
    return out


def measurement_lines(evidence: Evidence | None, evidence_dir: Path) -> list[str]:
    """Return the record's reading and the tables the manual's VWAP part publishes, each
    base named by its label."""
    if evidence is None:
        missing = evidence_dir / TRANSACTIONS_FOLDER
        return [f"absent - no History store fill in the record; {missing} adds none"]
    rows = base_rows(evidence.fills, evidence.labels, dict(evidence.base_fills))
    out = [f"exports read: {evidence.exports}", ""]
    out += _reading_lines(evidence.reading)
    out += [
        "",
        "| Asset | Fills | Buy | Sell | First buy VWAP | Final buy VWAP "
        "| Index | Window |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |",
    ]
    for row in rows:
        index = row.final_buy_vwap / row.first_buy_vwap if row.first_buy_vwap else 0.0
        out.append(
            f"| {row.label} | {row.fills} | {row.buys} | {row.sells} "
            f"| {row.first_buy_vwap:g} | {row.final_buy_vwap:g} | {index:.3f} "
            f"| {day_label(row.opened)} to {day_label(row.closed)} |"
        )
    out += [
        "",
        "| Asset | Buys | Sells | Buy VWAP | Sell VWAP | Ratio |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for row in rows:
        ratio = row.sell_vwap / row.final_buy_vwap if row.final_buy_vwap else 0.0
        out.append(
            f"| {row.label} | {row.buys} | {row.sells} | {row.final_buy_vwap:g} "
            f"| {row.sell_vwap:g} | {ratio:.3f} |"
        )
    return [
        *out,
        *bound_lines(evidence),
        *hodl_lines(evidence.hodl),
        *fall_lines(evidence.falls),
        *cause_lines(evidence.causes),
        "",
        fall_tally(evidence.falls),
        cause_tally(evidence.causes),
        *fall_detail_lines(evidence.falls),
    ]


def portfolio_lines(
    chart: PortfolioChart | None, evidence: Evidence | None, evidence_dir: Path
) -> list[str]:
    """Return ``chart``'s line box and days, the days its month names and first rise
    fall on, and the bases' first buys."""
    if chart is None:
        folder = evidence_dir / PORTFOLIO_FOLDER
        absent = (
            f"portfolio picture: absent - no picture under {folder} carries a day"
            " in its name and a line across half its width"
        )
        return [absent]
    pace = (chart.right - chart.left) / (portfolio_span(chart) / timedelta(days=1))
    months = ", ".join(
        f"x {column} on {long_day(portfolio_day(chart, column))}"
        for column in chart.month_names
    )
    rise = "nowhere"
    if chart.first_rise is not None:
        rise_day = long_day(portfolio_day(chart, chart.first_rise))
        rise = f"at x {chart.first_rise} on {rise_day}"
    opened: dict[str, datetime] = {}
    for fill in evidence.fills if evidence else []:
        if fill.side == "buy":
            opened[fill.asset] = min(fill.when, opened.get(fill.asset, fill.when))
    days = list(dict.fromkeys(long_day(when) for when in sorted(opened.values())))
    first_buys = ", ".join(days[:PORTFOLIO_OPENING_DAYS])
    height, width = chart.pixels.shape[:2]
    box_line = (
        f"portfolio picture: {chart.name}, its line from x {chart.left} to"
        f" {chart.right} and y {chart.top} to {chart.bottom} of {width} by {height}"
        f" pixels, {portfolio_days(chart)}, {pace:.2f} pixels a day"
    )
    month_line = f"portfolio picture: month names centred at {months or 'no column'}"
    rise_line = (
        f"portfolio picture: the line first rises {rise}; the record's bases make"
        f" their first buys on {first_buys or 'no day'}"
    )
    return [box_line, month_line, rise_line]


def band_tally(fills: Sequence[Fill], rows: Sequence[Sequence[float]]) -> BandTally:
    """Return ``fills`` counted against the ``candle_band`` their chart draws on
    ``rows``."""
    if not fills:
        return EMPTY_TALLY
    band = candle_band(window_candles(rows, fills))
    at_open = {bar.start_ms: bar for bar in band}
    counts: Counter[str] = Counter()
    for fill in fills:
        bar = at_open.get(bar_start_ms(fill.when))
        if bar is None:
            continue
        counts["banded"] += 1
        if fill.price >= bar.upper:
            counts["upper"] += 1
            counts["upper_sells"] += int(fill.side == "sell")
        if fill.price <= bar.lower:
            counts["lower"] += 1
            counts["lower_buys"] += int(fill.side == "buy")
    return BandTally(
        bands=len(band),
        flat=sum(1 for bar in band if bar.flat),
        banded=counts["banded"],
        upper=counts["upper"],
        lower=counts["lower"],
        upper_sells=counts["upper_sells"],
        lower_buys=counts["lower_buys"],
    )


def sell_over_buy(row: BaseRow) -> float | None:
    """Return ``row``'s sell VWAP over its buy VWAP, or None when a side holds fewer
    than ``RATIO_MIN_SIDE_FILLS`` fills."""
    if min(row.buys, row.sells) < RATIO_MIN_SIDE_FILLS or row.final_buy_vwap <= 0.0:
        return None
    return row.sell_vwap / row.final_buy_vwap


def buy_index(row: BaseRow) -> float:
    """Return ``row``'s final buy VWAP over its first buy VWAP."""
    return row.final_buy_vwap / row.first_buy_vwap if row.first_buy_vwap else 0.0


def _deck_window(reading: RecordReading) -> str:
    """Return the fill count, base count and window of ``reading`` as one line."""
    return (
        f"{reading.fills:,} fills on {reading.bases} bases,"
        f" {day_label(reading.opened)} to {day_label(reading.closed)}"
    )


def _deck_picture(slide: Slide, source: DeckSource, name: str, ledger: Ledger) -> None:
    """Place ``source.pictures[name]`` exactly over ``DECK_FRAME``, or record ``name``
    absent in ``ledger``."""
    png = source.pictures.get(name)
    if png:
        framed_picture(slide, png, DECK_FRAME, name, ledger)
        return
    ledger.stated_absent.append(name)
    text_box(slide, DECK_FRAME, f"{name} is absent.", size=12, color=MUTE)


def _deck_title(prs: Presentation, source: DeckSource) -> str:
    """Add the slide carrying ``DECK_TITLE`` and the window, and return the title."""
    reading = source.evidence.reading
    title = f"{DECK_TITLE}: {BASELINE_DAY:%m/%d/%Y}~{reading.closed:%m/%d/%Y}"
    labels = sorted(source.evidence.labels.values())
    slide = blank(prs)
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(2.3), BODY_W, Inches(1.7)),
        title,
        size=36,
        bold=True,
        color=ACCENT,
        align=PP_ALIGN.CENTER,
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(4.05), BODY_W, Inches(2.0)),
        "The record's live fills, the average price drawn from them, and the market"
        f" they ran in.\nEvery asset is labelled {labels[0]} to {labels[-1]} and"
        f" named nowhere.\n\n{_deck_window(reading)}",
        size=14,
        color=MUTE,
        align=PP_ALIGN.CENTER,
    )
    source_note(slide, "tools/build_product_manual.py, in write_evidence_deck")
    return title


def _deck_record(prs: Presentation, source: DeckSource) -> None:
    """Add the slide carrying the ``RecordReading`` rows of the record."""
    slide = blank(prs)
    heading(
        slide,
        "What the record holds",
        "The fill record is the History tab's stored trade record, with the"
        " operator's venue export as its backup. No row of either is reproduced"
        " here. Every figure is an aggregate over that record.",
    )
    table(
        slide,
        ["Reading", "The record"],
        [line.split(" | ", 1) for line in _reading_lines(source.evidence.reading)],
        Box(SLIDE_MARGIN, Inches(2.0), BODY_W, Inches(4.2)),
    )
    source_note(slide, "tools/build_product_manual.py, in record_reading")


def _deck_method(prs: Presentation) -> None:
    """Add the slide stating how ``trajectory`` weights ``WORKED_BUYS``."""
    worked = trajectory(
        [Fill("worked", BASELINE_DAY, "buy", price, qty) for price, qty in WORKED_BUYS]
    )[1][-1]
    plain_mean = sum(price for price, _ in WORKED_BUYS) / len(WORKED_BUYS)
    (low, low_qty), (high, high_qty) = WORKED_BUYS
    slide = blank(prs)
    heading(
        slide,
        "How the average is drawn",
        "A running sum of price times quantity over a running sum of quantity."
        " The price is the export's Price at Transaction column.",
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(2.0), BODY_W, Inches(3.6)),
        "A fee is a transaction cost and not a price, so the fee column stays out."
        f"\n\n{low_qty:g} unit at ${low:g} and {high_qty:g} at ${high:g} average"
        f" {worked:.2f}, weighted by quantity. The unweighted mean of the two prices"
        f" is {plain_mean:.2f}, so a lost weighting would show as a gap of"
        f" {worked - plain_mean:.2f}.",
        size=15,
    )
    source_note(slide, "tools/build_product_manual.py, in trajectory")


def _deck_combined(prs: Presentation, source: DeckSource, ledger: Ledger) -> None:
    """Add the slide carrying ``vwap_combined.png`` as ``SLIDE_COMBINED_LAYOUT`` draws
    it."""
    slide = blank(prs)
    heading(
        slide,
        f"The {count_word(COMBINED_BASES)} most-traded bases on one scale",
        "Each line is that base's running buy average divided by its own first"
        " value, so a base priced in cents and one priced in thousands share one"
        " axis.",
    )
    _deck_picture(slide, source, "vwap_combined.png", ledger)
    source_note(slide, "tools/build_product_manual.py, in _draw_combined")


def _deck_line_ends(prs: Presentation, source: DeckSource) -> None:
    """Add the table of where the ``busiest`` labels' combined-chart lines end."""
    rows = [
        [
            label,
            str(source.rows[label].fills),
            f"{source.rows[label].first_buy_vwap:g}",
            f"{source.rows[label].final_buy_vwap:g}",
            f"{buy_index(source.rows[label]):.3f}",
        ]
        for label in busiest(source.groups)[:COMBINED_BASES]
    ]
    slide = blank(prs)
    heading(
        slide,
        f"Where the {count_word(COMBINED_BASES)} lines end",
        "A falling line says the average cost of the units now held fell. It is"
        " not profit, and the index carries no sale in it at all.",
    )
    table(
        slide,
        ["Asset", "Fills", "First buy VWAP", "Final buy VWAP", "Final index"],
        rows,
        Box(SLIDE_MARGIN, Inches(1.86), BODY_W, Inches(4.9)),
    )
    source_note(slide, "tools/build_product_manual.py, in base_rows")


def _deck_two_readings(prs: Presentation) -> None:
    """Add the slide setting the trajectory beside ``sell_over_buy``."""
    slide = blank(prs)
    heading(slide, "Two readings, and neither stands in for the other")
    column = Inches(6.0)
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(1.5), column, Inches(4.8)),
        "The trajectory"
        "\n\nWhat the units now held cost on average. It keeps moving while the"
        " position is open, counts every buy, and carries no sale at all."
        "\n\nIt says nothing about whether a sale ever cleared its cost.",
        size=15,
    )
    text_box(
        slide,
        Box(emu(SLIDE_MARGIN + Inches(6.6)), Inches(1.5), column, Inches(4.8)),
        "The sell-over-buy ratio"
        "\n\nWhether the trades already closed sold above what they cost. One"
        " settled figure per base across the whole record."
        "\n\nIt counts only what completed on both sides, so it says nothing"
        " about the units still held.",
        size=15,
    )
    source_note(slide, "tools/build_product_manual.py, in trajectory and sell_over_buy")


def _deck_ratio(prs: Presentation, source: DeckSource) -> None:
    """Add the slide counting ``sell_over_buy`` across the labelled bases."""
    ratios = {label: sell_over_buy(row) for label, row in sorted(source.rows.items())}
    read = {label: value for label, value in ratios.items() if value is not None}
    shown = {label: f"{value:.3f}" for label, value in read.items()}
    level = sum(1 for text in shown.values() if text == "1.000")
    above = sum(1 for label, value in read.items() if value > 1.0) - level
    unread = [label for label, value in ratios.items() if value is None]
    best = max(read, key=read.__getitem__, default="")
    worst = min(read, key=read.__getitem__, default="")
    slide = blank(prs)
    heading(
        slide,
        "The average sale against the average cost",
        "Above 1.000 the average sale price beat the average buy price. The"
        " figure reads how the closed trades performed, and nothing else.",
    )
    table(
        slide,
        ["Reading", "Value"],
        [
            [
                f"Bases with {count_word(RATIO_MIN_SIDE_FILLS)} fills a side or more",
                str(len(read)),
            ],
            ["Finishing above 1.000", str(above)],
            ["Finishing below 1.000", str(len(read) - above - level)],
            ["Landing exactly on 1.000", str(level)],
            ["Highest", f"{best} at {shown.get(best, 'none')}"],
            ["Lowest", f"{worst} at {shown.get(worst, 'none')}"],
            ["Carrying no ratio", ", ".join(unread) or "none"],
        ],
        Box(SLIDE_MARGIN, Inches(1.9), BODY_W, Inches(3.4)),
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(5.55), BODY_W, Inches(1.2)),
        f"A base with {count_word(RATIO_MIN_SIDE_FILLS - 1)} fills or fewer on a side"
        " carries no ratio, because a mean over so few fills moves with any one of"
        " them.",
        size=13,
        color=MUTE,
    )
    source_note(slide, "tools/build_product_manual.py, in sell_over_buy")


def _deck_base(
    prs: Presentation,
    source: DeckSource,
    label: str,
    ledger: Ledger,
    dollars: bool = False,
) -> None:
    """Add one slide carrying ``label``'s chart as ``SLIDE_BASE`` draws it, its two
    lines' ends, and its HODL statement."""
    row = source.rows[label]
    ratio_text = sale_ratio_text(sell_over_buy(row))
    slide = blank(prs)
    heading(
        slide,
        f"{label} — {row.fills} fills, {row.buys} buys, {row.sells} sells",
        f"Buy VWAP from {row.first_buy_vwap:g} to {row.final_buy_vwap:g}, index"
        f" {buy_index(row):.3f}; sell over buy {ratio_text};"
        f" {day_label(row.opened)} to {day_label(row.closed)}.",
    )
    _deck_picture(slide, source, asset_figure_name("vwap", label), ledger)
    hodl = source.evidence.hodl
    for hodl_row in hodl.rows:
        if hodl_row.label != label:
            continue
        statement = hodl_statement(hodl_row, hodl.last_day, dollars)
        size_pt = fitted_text_size(
            statement,
            DECK_STATEMENT,
            f"{label}'s HODL statement",
            DECK_STATEMENT_SIZES,
        )
        text_box(slide, DECK_STATEMENT, statement, size=size_pt)
    source_note(
        slide, "tools/build_product_manual.py, in _draw_vwap and hodl_statement"
    )


def _deck_capture(
    prs: Presentation, label: str, capture: PrecisionCapture, ledger: Ledger
) -> None:
    """Add one slide carrying ``capture`` over its ``capture_frame``, headed by
    ``label`` and its example."""
    slide = blank(prs)
    heading(slide, f"{label} — Acervator Precision Example {capture.example}")
    framed_picture(
        slide,
        capture.png,
        capture_frame(capture.size_px),
        f"precision_{capture.example}.png",
        ledger,
    )
    source_note(slide, "tools/build_product_manual.py, in read_precision")


def _deck_hodl(prs: Presentation, source: DeckSource, dollars: bool = False) -> None:
    """Add the slide carrying ``hodl_portfolio_statement`` and how HODL counts the money
    in."""
    statement = hodl_portfolio_statement(source.evidence.hodl, dollars)
    body = (
        f"{statement}\n\nHODL starts from each asset's first buy in the trade record, fee"
        " included. It puts in the same money on the same dates as the bot's Target"
        " Balance readings in the gate log, and each later buy pays the bot's own buy"
        " fee rate. A return from an Extractor Tranche is accumulation, not money in."
        " Where the log holds no Target Balance reading, from a first buy to its first"
        " reading or across days the log is missing, HODL buys at the highest and at"
        " the lowest recorded price in that span. Each asset's own slide states the"
        " same reading for it."
    )
    slide = blank(prs)
    heading(slide, "HODL against the bots, across the portfolio")
    text_box(
        slide,
        TA_PROSE,
        body,
        size=fitted_text_size(body, TA_PROSE, "the portfolio slide"),
    )
    source_note(slide, "tools/build_product_manual.py, in hodl_comparison")


def _deck_portfolio(
    prs: Presentation, source: DeckSource, label: str, ledger: Ledger
) -> None:
    """Add the slide laying ``label``'s daily closes over the ``PortfolioChart``, or
    none without one."""
    chart = source.portfolio
    if chart is None:
        return
    asset = next(asset for asset, one in source.evidence.labels.items() if one == label)
    closes = portfolio_closes(chart, source.evidence.filled_candles.get(asset, []))
    days = portfolio_days(chart)
    reading = f"{days}. The record holds no candle of {asset} on these days."
    if closes:
        reading = (
            f"{days}. The coloured line is {asset}'s daily close, spread over the"
            " height of the portfolio's line, so it shows direction, not dollars."
        )
        first, last = closes[0][0], closes[-1][0]
        if first.date() > chart.first_day.date() or last.date() < chart.last_day.date():
            reading += (
                f" The record holds its candles from {long_day(first)} to"
                f" {long_day(last)}."
            )
    slide = blank(prs)
    heading(slide, f"{asset} against the portfolio", reading)
    _deck_picture(slide, source, asset_figure_name("portfolio", label), ledger)
    source_note(slide, "tools/build_product_manual.py, in portfolio_pictures")


def _deck_portfolio_named(
    prs: Presentation, source: DeckSource, ledger: Ledger
) -> None:
    """Add the slide laying the ``PORTFOLIO_NAMED`` bases over the ``PortfolioChart``
    together, or none without one."""
    chart = source.portfolio
    if chart is None:
        return
    slide = blank(prs)
    heading(
        slide,
        "The four you named against the portfolio",
        f"{portfolio_days(chart)}. Each coloured line is one asset's daily close,"
        " spread over the height of the portfolio's line, so the lines show"
        " direction, not dollars.",
    )
    _deck_picture(slide, source, PORTFOLIO_NAMED_FIGURE, ledger)
    source_note(slide, "tools/build_product_manual.py, in portfolio_pictures")


def _deck_perspective(prs: Presentation, source: DeckSource, ledger: Ledger) -> None:
    """Add the ``PERSPECTIVE_TITLE`` slide laying each active target asset over the
    ``PortfolioChart``, or none without both."""
    chart, perspective = source.portfolio, source.perspective
    if chart is None or perspective is None:
        return
    reading = (
        f"{portfolio_days(chart)}. Each thin line is one active target asset's daily"
        " close, spread over the height of the portfolio's line, so the lines show"
        " direction, not dollars."
    )
    missing = perspective.missing()
    if missing:
        reading += f" The record holds no close of {', '.join(missing)} on these days."
    slide = blank(prs)
    heading(slide, PERSPECTIVE_TITLE, reading)
    _deck_picture(slide, source, PERSPECTIVE_FIGURE, ledger)
    source_note(slide, "tools/build_product_manual.py, in perspective_picture")


def _share(tally: BandTally) -> str:
    """Return the share of ``tally``'s bands with no width, as a percentage."""
    return f"{tally.flat / tally.bands:.1%}" if tally.bands else "none"


def _deck_band_bars(prs: Presentation, source: DeckSource) -> None:
    """Add the slide measuring the ``candle_band`` every chart draws."""
    rows = label_candles(source.evidence.labels, source.evidence.filled_candles)
    total = sum(
        (band_tally(held, rows[label]) for label, held in source.groups.items()),
        EMPTY_TALLY,
    )
    fills = source.evidence.reading.fills
    slide = blank(prs)
    heading(
        slide,
        f"The band is drawn on {BAND_BAR_NAME} candles",
        "The grey channel behind the fills is a Bollinger band at period"
        f" {CHART_BAND.period} and width {CHART_BAND.std_dev:g}, on the same"
        f" {BAND_BAR_NAME} candles the bots trade on.",
    )
    table(
        slide,
        ["Reading", "Value"],
        [
            ["Bands drawn", f"{total.bands:,}"],
            ["Bands with no width", f"{total.flat:,}"],
            ["Share with no width", _share(total)],
            ["Fills on a candle carrying a band", f"{total.banded:,} of {fills:,}"],
        ],
        Box(SLIDE_MARGIN, Inches(1.9), BODY_W, Inches(3.2)),
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(5.4), BODY_W, Inches(1.3)),
        f"A band needs {CHART_BAND.period} closed candles before it appears. Where"
        " neither the tablet store nor the candle cache holds a candle, the chart"
        " hatches those dates and draws no band there.",
        size=13,
        color=MUTE,
    )
    source_note(slide, "tools/build_product_manual.py, in band_tally")


def _deck_band_edges(prs: Presentation, source: DeckSource) -> None:
    """Add the slide counting fills at the ``CHART_BAND`` edges of the charts."""
    rows = label_candles(source.evidence.labels, source.evidence.filled_candles)
    tallies = {
        label: band_tally(held, rows[label])
        for label, held in sorted(source.groups.items())
    }
    total = sum(tallies.values(), EMPTY_TALLY)
    sellers = sorted(tallies, key=lambda label: -tallies[label].upper_sells)[:2]
    buyers = sorted(tallies, key=lambda label: -tallies[label].lower_buys)[:2]
    slide = blank(prs)
    heading(
        slide,
        "Where the fills landed against the band",
        f"The upper line is {CHART_BAND.std_dev:g} standard deviations above the"
        " recent average price, so a sell on it is a sale made at the top of that"
        " base's range.",
    )
    table(
        slide,
        ["Reading", "Value"],
        [
            [
                f"Fills at or above the upper band, {len(tallies)} bases",
                f"{total.upper:,}",
            ],
            [
                f"Fills at or below the lower band, {len(tallies)} bases",
                f"{total.lower:,}",
            ],
            [
                "Sells at or above the upper band, most often",
                ", ".join(f"{lab} at {tallies[lab].upper_sells}" for lab in sellers),
            ],
            [
                "Buys at or below the lower band, most often",
                ", ".join(f"{lab} at {tallies[lab].lower_buys}" for lab in buyers),
            ],
        ],
        Box(SLIDE_MARGIN, Inches(1.95), BODY_W, Inches(2.6)),
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(4.9), BODY_W, Inches(1.6)),
        "Nothing about a fill at a band edge says it was profitable. It says"
        " where in the recent price distribution the trade landed. A dot inside"
        " the channel is an ordinary trade.",
        size=13,
        color=MUTE,
    )
    source_note(slide, "tools/build_product_manual.py, in band_tally")


DOLLAR_SLIDE_PAIRS = 3


def latest_pairs(pairs: Sequence[CyclePair]) -> list[CyclePair]:
    """Return the ``DOLLAR_SLIDE_PAIRS`` pairs with the latest closing orders, oldest first."""
    return sorted(pairs, key=lambda pair: pair.closer.when)[-DOLLAR_SLIDE_PAIRS:]


def _deck_pair_dollars(prs: Presentation, source: DeckSource, label: str) -> None:
    """Add the slide giving ``label``'s ``latest_pairs`` and all its pairs in account dollars."""
    base = dict(source.evidence.pairs).get(label)
    if base is None:
        return
    lines = [
        [
            pair.direction,
            f"{pair.scrum.when:%d %b %H:%M}",
            f"{pair.fold.when:%d %b %H:%M}",
            f"{pair.units:.6g}",
            f"${sale_usd(pair):,.2f}",
            *split_dollars([pair]),
        ]
        for pair in latest_pairs(base.pairs)
    ]
    lines.append(
        [
            f"all {len(base.pairs)} pairs",
            "",
            "",
            f"{math.fsum(pair.units for pair in base.pairs):.6g}",
            f"${math.fsum(sale_usd(pair) for pair in base.pairs):,.2f}",
            *split_dollars(base.pairs),
        ]
    )
    slide = blank(prs)
    heading(
        slide,
        f"{label} — each pair's gain in dollars",
        "Captured is the part of a pair's gain held as the Fold's extra units."
        " Preserved is the part kept as dollars. The two sum to the gain.",
    )
    table(
        slide,
        ["Pair", "Scrum", "Fold", "Units", "Sale", "Gain", "Captured", "Preserved"],
        lines,
        Box(SLIDE_MARGIN, Inches(2.0), BODY_W, Inches(2.6)),
    )
    source_note(slide, "tools/build_product_manual.py, in gain_usd")


def inside_repository(path: Path) -> bool:
    """True where ``path`` resolves under ``REPO_ROOT``, which holds no account dollar figure."""
    return path.resolve().is_relative_to(REPO_ROOT.resolve())


def _deck_grader(prs: Presentation) -> None:
    """Add the slide naming ``TradeGrade``'s score axes and the letter floors."""
    axes = [
        field.name.removesuffix("_score")
        for field in fields(trade_grader.TradeGrade)
        if field.name.endswith("_score")
    ]
    floors: dict[str, int] = {}
    for hundredths in range(101):
        letter = trade_grader._letter_from_numeric(hundredths / 100)
        floors.setdefault(letter, hundredths)
    letters = sorted(floors, key=floors.__getitem__, reverse=True)
    lowest = min(value for value in floors.values() if value > 0)
    slide = blank(prs)
    heading(
        slide,
        "What the platform's own grader scores",
        f"{count_word(len(axes)).capitalize()} axes and no more. The overall figure is"
        " the unweighted mean of the axes that scored, and 0.5 when none of them"
        " could.",
    )
    table(
        slide,
        axes,
        [["scored" for _ in axes]],
        Box(SLIDE_MARGIN, Inches(2.1), BODY_W, Inches(0.9)),
    )
    table(
        slide,
        letters,
        [
            [
                (
                    f"{floors[letter] / 100:.2f}"
                    if floors[letter]
                    else f"under {lowest / 100:.2f}"
                )
                for letter in letters
            ]
        ],
        Box(SLIDE_MARGIN, Inches(3.6), BODY_W, Inches(0.9)),
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(5.1), BODY_W, Inches(1.4)),
        "An axis whose price inputs are absent is left out. The market regime rides"
        " beside the grade rather than inside it, and carries no score of its own.",
        size=13,
        color=MUTE,
    )
    source_note(slide, "src/trading/trade_grader.py, in grade_trade")


def _deck_limits(prs: Presentation, source: DeckSource) -> None:
    """Add the slide stating what the deck does not claim, from ``sell_over_buy``."""
    unread = [
        label
        for label, row in sorted(source.rows.items())
        if sell_over_buy(row) is None
    ]
    least = count_word(RATIO_MIN_SIDE_FILLS)
    gaps = (
        f"{', '.join(unread)} carry no ratio, because a mean over"
        f" {count_word(RATIO_MIN_SIDE_FILLS - 1)} fills or fewer says more about which"
        " trade landed last than about the base."
        if unread
        else f"Every base carries a ratio, because every base has {least} fills or"
        " more on each side."
    )
    slide = blank(prs)
    heading(slide, "What this deck does not claim")
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(1.4), BODY_W, Inches(5.2)),
        "A falling average cost is not profit. It does not become profit until"
        " units are sold, and no sale enters that line."
        "\n\nA ratio above 1.000 reads the trades already closed. It says nothing"
        f" about the units still held.\n\n{gaps}",
        size=15,
    )
    source_note(slide, "tools/build_product_manual.py, in sell_over_buy")


def _deck_provenance(
    prs: Presentation, source: DeckSource, ledger: Ledger, captures: int = 0
) -> None:
    """Add the slide naming where every figure and ``captures`` came from, and the
    rebuilding command."""
    folder = PRECISION_EXAMPLES_DIR.relative_to(REPO_ROOT).as_posix()
    examples = (
        f"{captures} Coinbase captures, tickers hidden, from {folder}, each after its"
        " base's chart slide"
        if captures
        else "none paired in the evidence folder"
    )
    slide = blank(prs)
    heading(slide, "Where every figure came from")
    table(
        slide,
        ["Reading", "Value"],
        [
            ["The builder", "tools/build_product_manual.py"],
            ["The slide pictures", "drawn by this run at the slide frame's size"],
            ["The Acervator Precision Examples", examples],
            ["Pictures on these slides", str(ledger.embedded())],
            ["Absences stated rather than drawn", ledger.absences()],
            ["The record these slides read", _deck_window(source.evidence.reading)],
            ["Exports in the input folder", str(source.evidence.exports)],
            [
                "The TA report slides",
                f"drawn by this run from docs/manual/{TA_REPORT_FILE}",
            ],
            [
                "The one command",
                "python -m tools.build_product_manual --evidence-dir <folder>"
                " --history-dir <folder>",
            ],
        ],
        Box(SLIDE_MARGIN, Inches(1.6), BODY_W, Inches(3.7)),
    )
    text_box(
        slide,
        Box(SLIDE_MARGIN, Inches(5.7), BODY_W, Inches(1.3)),
        "The deck is a build output. The command above draws the figures, these"
        " slides and the manual from one record, so nobody edits a slide by hand.",
        size=13,
        color=MUTE,
    )
    source_note(slide, "tools/build_product_manual.py, in write_evidence_deck")


TA_REPORT_FILE = "20-ta-report.md"
TA_LEADS_HEADER = (
    "Lead",
    "Verdict, in its simulated voice",
    "Where it still pushes back",
)
TA_THEMES_HEADER = ("Theme", "Across the ten")
TA_PUSHES_BACK = "Pushes back."
TA_READING = Box(SLIDE_MARGIN, Inches(1.06), BODY_W, Inches(0.62))
TA_PROSE = Box(SLIDE_MARGIN, Inches(1.3), BODY_W, Inches(5.5))
TA_TABLE = Box(SLIDE_MARGIN, Inches(1.8), BODY_W, Inches(5.0))
TA_READING_SIZE = 13
TA_TEXT_SIZES = (15, 14, 13, 12, 11, 10)
TA_TABLE_SIZES = (11, 10, 9)
TA_COLUMN_FLOOR = 0.12
GLYPH_EM = 0.55
LINE_EM = 1.25
EMU_PER_POINT = 12700
TEXT_INSET_PT = 7.2
SENTENCE_BREAK = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
LEAD_LABEL = re.compile(r"^\*\*(?P<label>[^*]+)\*\*\s*(?P<text>.*)$", re.S)


@dataclass(frozen=True)
class TaSection:
    """One ``##`` section of the TA report page: its ``heading`` and ``blocks``."""

    heading: str
    blocks: tuple[Block, ...]


def ta_sections(text: str) -> tuple[str, tuple[str, ...], tuple[TaSection, ...]]:
    """Return the TA report page's title, opening paragraphs and ``TaSection`` list,
    in page order."""
    title = ""
    opening: list[str] = []
    sections: list[TaSection] = []
    for block in parse_markdown(text):
        if block.kind == "heading" and block.level == 1:
            title = plain(block.text)
        elif block.kind == "heading" and block.level == 2:
            sections.append(TaSection(plain(block.text), ()))
        elif sections:
            sections[-1] = TaSection(
                sections[-1].heading, (*sections[-1].blocks, block)
            )
        elif block.kind == "para":
            opening.append(plain(block.text))
    return title, tuple(opening), tuple(sections)


def prose_lines(blocks: Sequence[Block]) -> list[str]:
    """Return each paragraph and bullet of ``blocks`` as plain text, without code
    citations."""
    return [
        plain(block.text)
        for block in blocks
        if block.kind in ("para", "bullet")
        and not block.text.startswith(("Code:", "`"))
    ]


def text_lines(text: str, size_pt: float, width: int) -> int:
    """Return the lines ``text`` takes at ``size_pt`` in a box ``width`` EMU wide,
    wrapped at words."""
    room_pt = width / EMU_PER_POINT - 2 * TEXT_INSET_PT
    per_line = max(1, int(room_pt / (size_pt * GLYPH_EM)))
    return sum(max(1, len(textwrap.wrap(line, per_line))) for line in text.split("\n"))


def text_fits(text: str, size_pt: float, box: Box) -> bool:
    """True where ``text`` at ``size_pt`` takes no more than ``box``'s height."""
    needed_pt = text_lines(text, size_pt, box.width) * size_pt * LINE_EM
    share = (needed_pt + TEXT_INSET_PT) * EMU_PER_POINT / box.height
    return share <= 1.0


def slide_column_widths(rows: Sequence[Sequence[str]], width: int) -> list[int]:
    """Return each column's EMU width across ``width``, by the root of its characters,
    floored at ``TA_COLUMN_FLOOR``."""
    weights = [
        math.sqrt(1 + sum(len(row[column]) for row in rows))
        for column in range(len(rows[0]))
    ]
    shares = [max(TA_COLUMN_FLOOR, weight / sum(weights)) for weight in weights]
    widths = [int(width * share / sum(shares)) for share in shares[:-1]]
    return [*widths, width - sum(widths)]


def table_heights(
    rows: Sequence[Sequence[str]], size_pt: float, widths: Sequence[int]
) -> list[int]:
    """Return each row's EMU height at ``size_pt`` in columns ``widths``, the header one
    size larger."""
    heights: list[int] = []
    for at, row in enumerate(rows):
        row_pt = size_pt + (at == 0)
        lines = max(
            text_lines(cell, row_pt, width)
            for cell, width in zip(row, widths, strict=True)
        )
        row_emu = (lines * row_pt * LINE_EM + TEXT_INSET_PT) * EMU_PER_POINT
        heights.append(math.ceil(row_emu))
    return heights


def table_fits(
    rows: Sequence[Sequence[str]], size_pt: float, widths: Sequence[int], box: Box
) -> bool:
    """True where ``rows`` at ``size_pt`` in columns ``widths`` take no more than
    ``box``'s height."""
    share = sum(table_heights(rows, size_pt, widths)) / box.height
    return share <= 1.0


def fitted_text_size(
    text: str, box: Box, what: str, sizes: Sequence[int] = TA_TEXT_SIZES
) -> int:
    """Return the largest of ``sizes`` at which ``text`` fits ``box``, refusing ``what``
    where none does."""
    for size_pt in sizes:
        if text_fits(text, size_pt, box):
            return size_pt
    message = f"{what} fits its slide at none of the sizes {list(sizes)}"
    raise ValueError(message)


def fitted_table_size(
    rows: Sequence[Sequence[str]], widths: Sequence[int], box: Box, what: str
) -> int:
    """Return the largest of ``TA_TABLE_SIZES`` at which ``rows`` in ``widths`` fit
    ``box``, refusing ``what`` where none does."""
    for size_pt in TA_TABLE_SIZES:
        if table_fits(rows, size_pt, widths, box):
            return size_pt
    message = f"{what} fits its slide at none of the sizes {list(TA_TABLE_SIZES)}"
    raise ValueError(message)


def lead_sentences(text: str) -> str:
    """Return the opening sentences of ``text`` that fit ``TA_READING`` at
    ``TA_READING_SIZE``."""
    kept = ""
    for sentence in SENTENCE_BREAK.split(text):
        trial = f"{kept} {sentence}".strip()
        if not text_fits(trial, TA_READING_SIZE, TA_READING):
            break
        kept = trial
    return kept


def _ta_note(slide: Slide) -> None:
    """Place the source note naming ``TA_REPORT_FILE`` on ``slide``."""
    source_note(slide, f"docs/manual/{TA_REPORT_FILE}")


def _ta_text_slide(prs: Presentation, title: str, paragraphs: Sequence[str]) -> None:
    """Add one slide with ``title`` and ``paragraphs`` at the largest size that fits
    ``TA_PROSE``."""
    body = "\n\n".join(paragraphs)
    size_pt = fitted_text_size(body, TA_PROSE, f"'{title}'")
    slide = blank(prs)
    heading(slide, title)
    text_box(slide, TA_PROSE, body, size=size_pt)
    _ta_note(slide)


def _table_slide(
    prs: Presentation,
    title: str,
    reading: str,
    rows: Sequence[Sequence[str]],
    widths: Sequence[int],
) -> Slide:
    """Add and return one slide holding ``title``, the ``reading`` line and the table
    ``rows`` in ``widths``."""
    size_pt = fitted_table_size(rows, widths, TA_TABLE, f"'{title}'")
    heights = table_heights(rows, size_pt, widths)
    box = Box(TA_TABLE.left, TA_TABLE.top, TA_TABLE.width, emu(sum(heights)))
    slide = blank(prs)
    heading(slide, title, reading)
    table(
        slide,
        list(rows[0]),
        [list(row) for row in rows[1:]],
        box,
        size=size_pt,
        widths=list(widths),
        heights=heights,
    )
    return slide


def _ta_table_slide(
    prs: Presentation,
    title: str,
    reading: str,
    rows: Sequence[Sequence[str]],
    widths: Sequence[int],
) -> None:
    """Add one slide with ``title``, the ``reading`` line and the table ``rows`` in
    ``widths``, at the largest size that fits."""
    _ta_note(_table_slide(prs, title, reading, rows, widths))


def lead_parts(blocks: Sequence[Block]) -> tuple[list[list[str]], list[list[str]]]:
    """Return a row per Lead subsection of ``blocks`` and a row per bullet of the
    subsection holding no verdict."""
    leads: list[list[str]] = []
    themes: list[list[str]] = []
    name = ""
    verdict = ""
    for block in blocks:
        text = block.text.strip()
        if block.kind == "heading":
            name, verdict = plain(text), ""
        elif block.kind == "para" and text.startswith('*"'):
            verdict = plain(text)
            leads.append([name, verdict, ""])
        elif block.kind == "bullet" and (found := LEAD_LABEL.match(text)):
            label, body = found.group("label"), plain(found.group("text"))
            if not verdict:
                themes.append([label.rstrip("."), body])
            elif label == TA_PUSHES_BACK and leads:
                leads[-1][2] = f"{leads[-1][2]}\n{body}".strip()
    return leads, themes


def lead_groups(
    leads: Sequence[list[str]], widths: Sequence[int]
) -> list[list[list[str]]]:
    """Return ``leads`` in groups, each holding as many Leads as fit ``TA_TABLE`` at the
    largest table size."""
    return row_groups(list(TA_LEADS_HEADER), leads, widths)


def row_groups(
    header: list[str], rows: Sequence[list[str]], widths: Sequence[int]
) -> list[list[list[str]]]:
    """Return ``rows`` in groups, each holding as many rows under ``header`` as fit
    ``TA_TABLE`` at the largest table size."""
    groups: list[list[list[str]]] = []
    for row in rows:
        trial = [*groups[-1], row] if groups else []
        if trial and table_fits([header, *trial], TA_TABLE_SIZES[0], widths, TA_TABLE):
            groups[-1] = trial
        else:
            groups.append([row])
    return groups


def _ta_leads_slides(prs: Presentation, section: TaSection) -> None:
    """Add the Department Leads' readings of ``section`` as table slides, as many Leads
    to a slide as fit."""
    leads, themes = lead_parts(section.blocks)
    paragraphs = prose_lines(
        tuple(block for block in section.blocks if block.kind == "para")[:1]
    )
    reading = lead_sentences(paragraphs[0]) if paragraphs else ""
    header = list(TA_LEADS_HEADER)
    widths = slide_column_widths([header, *leads], TA_TABLE.width)
    for group in lead_groups(leads, widths):
        first, last = group[0][0].split(",")[0], group[-1][0].split(",")[0]
        span = first if first == last else f"{first} to {last}"
        title = f"{section.heading}, {span}"
        _ta_table_slide(prs, title, reading, [header, *group], widths)
    if themes:
        rows = [list(TA_THEMES_HEADER), *themes]
        title = f"{section.heading}, {TA_THEMES_HEADER[1]}"
        _ta_table_slide(prs, title, "", rows, slide_column_widths(rows, TA_TABLE.width))


def _deck_ta_report(prs: Presentation, page: Path) -> None:
    """Add the TA report from ``page``: its opening, then one slide per ``TaSection``,
    the Leads as tables."""
    title, opening, sections = ta_sections(page.read_text(encoding="utf-8"))
    _ta_text_slide(prs, title, opening)
    for section in sections:
        if any(block.kind == "heading" for block in section.blocks):
            _ta_leads_slides(prs, section)
            continue
        paragraphs = prose_lines(section.blocks)
        tables = [block.rows for block in section.blocks if block.kind == "table"]
        if not tables:
            _ta_text_slide(prs, section.heading, paragraphs)
            continue
        reading = lead_sentences(paragraphs[0]) if paragraphs else ""
        rows = [[plain(cell) for cell in row] for row in tables[0]]
        widths = slide_column_widths(rows, TA_TABLE.width)
        groups = [rows[1:]]
        if not any(
            table_fits(rows, size_pt, widths, TA_TABLE) for size_pt in TA_TABLE_SIZES
        ):
            groups = row_groups(rows[0], rows[1:], widths)
        for group in groups:
            title = section.heading
            if len(groups) > 1:
                title = f"{title}, {group[0][0]} to {group[-1][0]}"
            _ta_table_slide(prs, title, reading, [rows[0], *group], widths)


def _note_table_slides(
    prs: Presentation, title: str, reading: str, rows: Sequence[list[str]], note: str
) -> None:
    """Add ``rows`` under ``title`` as ``row_groups`` table slides, each carrying the
    source ``note``."""
    widths = slide_column_widths(rows, TA_TABLE.width)
    groups = row_groups(rows[0], rows[1:], widths)
    for group in groups:
        named = title
        if len(groups) > 1:
            named = f"{title}, {group[0][0]} to {group[-1][0]}"
        source_note(_table_slide(prs, named, reading, [rows[0], *group], widths), note)


def _deck_fall_dollars(prs: Presentation, source: DeckSource) -> None:
    """Add each ``HeldFall`` by asset name, with the units, close and held value at its
    peak and low."""
    rows = [
        [
            "Asset",
            "Peak, UTC",
            "Peak units",
            "Peak close",
            "Peak held value",
            "Low, UTC",
            "Low units",
            "Low close",
            "Low held value",
            "Held value, low against peak",
        ]
    ]
    for fall in source.evidence.falls:
        if fall.peak is None or fall.low is None:
            continue
        cells = [fall.asset]
        for one in (fall.peak, fall.low):
            cells += [
                f"{one.at:%d %b %H:%M}",
                units_text(one.units),
                price_label(one.close),
                amount_text(one.usd),
            ]
        cells.append(move_words(fall.peak.usd, fall.low.usd, VALUE_WORDS))
        rows.append(cells)
    if not rows[1:]:
        return
    last_day = long_day(source.evidence.hodl.last_day)
    _note_table_slides(
        prs,
        "The deepest fall of held value, in your dollars",
        f"Units held times each recorded five-minute candle close, from your trade"
        f" record of {long_day(BASELINE_DAY)} to {last_day}.",
        rows,
        "tools/build_product_manual.py, in deepest_fall",
    )


def _deck_cause_dollars(prs: Presentation, source: DeckSource) -> None:
    """Add each ``FewerCause`` by asset name, with both sides' units, HODL's money in
    and prices, and held value."""
    rows = [
        [
            "Asset",
            "HODL's units",
            "Bot's units",
            "HODL's money in",
            "HODL's mean buy price",
            "Last close",
            "Bot's held value",
            "Cause",
        ]
    ]
    for cause in source.evidence.causes:
        row = cause.row
        rows.append(
            [
                row.asset,
                range_text(units_text(row.hodl_low), units_text(row.hodl_high)),
                units_text(row.bot_units),
                amount_text(cause.money_usd),
                range_text(
                    price_label(cause.mean_price(row.hodl_high)),
                    price_label(cause.mean_price(row.hodl_low)),
                ),
                price_label(row.last_price),
                amount_text(cause.held_usd),
                "; ".join(cause.reasons),
            ]
        )
    if not rows[1:]:
        return
    last_day = long_day(source.evidence.hodl.last_day)
    _note_table_slides(
        prs,
        "Where the bot holds fewer units than HODL, in your dollars",
        "HODL's money in follows your first buy and the gate log's Target Balance"
        " readings. The last close is each asset's last recorded close up to"
        f" {last_day}.",
        rows,
        "tools/build_product_manual.py, in fewer_causes",
    )


class DeckFrameError(RuntimeError):
    """A deck ``deck_frame_faults`` refuses, with ``faults`` naming each slide and
    picture size."""

    def __init__(self, faults: Sequence[str]) -> None:
        """Hold ``faults`` and name the first one in the message."""
        super().__init__(faults[0])
        self.faults = tuple(faults)


def frame_pixels(frame: Box) -> tuple[int, int]:
    """Return ``frame``'s width and height in pixels at ``FIGURE_DPI``."""
    return (
        round(frame.width * FIGURE_DPI / EMU_PER_INCH),
        round(frame.height * FIGURE_DPI / EMU_PER_INCH),
    )


def capture_frame(size_px: tuple[int, int]) -> Box:
    """Return the largest box centred in ``CAPTURE_AREA`` that keeps the proportions of
    ``size_px``."""
    width_px, height_px = size_px
    scale = min(CAPTURE_AREA.width / width_px, CAPTURE_AREA.height / height_px)
    width = round(width_px * scale)
    height = round(height_px * scale)
    return Box(
        emu(CAPTURE_AREA.left + (CAPTURE_AREA.width - width) // 2),
        emu(CAPTURE_AREA.top + (CAPTURE_AREA.height - height) // 2),
        emu(width),
        emu(height),
    )


def deck_frame_faults(
    prs: Presentation,
    frame: Box = DECK_FRAME,
    captures: Mapping[int, tuple[int, int]] | None = None,
) -> list[str]:
    """Return one line per picture of ``prs`` whose pixels, crop or box differ from
    ``frame``, or ``capture_frame`` on ``captures`` slides."""
    from pptx.shapes.picture import Picture

    want = frame_pixels(frame)
    sizes = captures or {}
    faults: list[str] = []
    for number, slide in enumerate(prs.slides, 1):
        capture_px = sizes.get(number)
        size_px = want if capture_px is None else capture_px
        box = frame if capture_px is None else capture_frame(capture_px)
        for shape in slide.shapes:
            if not isinstance(shape, Picture):
                continue
            width_px, height_px = shape.image.size
            placed = Box(shape.left, shape.top, shape.width, shape.height)
            crop = (
                shape.crop_left,
                shape.crop_right,
                shape.crop_top,
                shape.crop_bottom,
            )
            if (width_px, height_px) == size_px and placed == box and not any(crop):
                continue
            faults.append(
                f"slide {number}: a picture of {width_px} by {height_px} pixels in a"
                f" frame of {shape.width / EMU_PER_INCH:.3f} by"
                f" {shape.height / EMU_PER_INCH:.3f} inches, cropped {any(crop)},"
                f" against {size_px[0]} by {size_px[1]} pixels in"
                f" {box.width / EMU_PER_INCH:.3f} by {box.height / EMU_PER_INCH:.3f}"
                " inches"
            )
    return faults


def capture_slides(
    captures: Sequence[PrecisionCapture],
    labels: Mapping[str, str],
    charted: Mapping[str, Sequence[Fill]],
) -> tuple[dict[str, list[PrecisionCapture]], list[PrecisionCapture]]:
    """Return the ``captures`` whose ticker's label in ``labels`` is ``charted``, by
    label in example order, and the rest."""
    placed: dict[str, list[PrecisionCapture]] = {}
    unplaced: list[PrecisionCapture] = []
    for capture in sorted(captures, key=lambda one: (one.number, one.letter)):
        label = labels.get(capture.ticker)
        if label is not None and label in charted:
            placed.setdefault(label, []).append(capture)
        else:
            unplaced.append(capture)
    return placed, unplaced


def write_evidence_deck(
    deck: Path,
    pictures: Mapping[str, bytes],
    evidence: Evidence | None,
    *,
    account_dollars: bool = False,
    ta_page: Path | None = None,
    portfolio: PortfolioChart | None = None,
    captures: Sequence[PrecisionCapture] = (),
    perspective: Perspective | None = None,
) -> str:
    """Write the evidence slides, ``captures`` and the TA report from ``ta_page`` to
    ``deck`` once ``deck_frame_faults`` reads none."""
    if evidence is None:
        return "absent - no History store fill in the record"
    if account_dollars and inside_repository(deck):
        return f"refused - {deck} is inside the repository, so it takes no dollars"
    groups = label_groups(evidence.labels, evidence.fills)
    rows = {
        row.label: row
        for row in base_rows(evidence.fills, evidence.labels, dict(evidence.base_fills))
    }
    chart = portfolio if account_dollars else None
    held = perspective if account_dollars else None
    source = DeckSource(evidence, dict(pictures), groups, rows, chart, held)
    placed, unplaced = capture_slides(captures, evidence.labels, groups)
    prs = pptx.Presentation()
    prs.slide_width = SLIDE_W
    prs.slide_height = SLIDE_H
    ledger = Ledger()
    title = _deck_title(prs, source)
    _deck_record(prs, source)
    _deck_method(prs)
    _deck_combined(prs, source, ledger)
    _deck_line_ends(prs, source)
    _deck_two_readings(prs)
    _deck_ratio(prs, source)
    capture_sizes: dict[int, tuple[int, int]] = {}
    for label in sorted(groups):
        _deck_base(prs, source, label, ledger, account_dollars)
        for capture in placed.get(label, ()):
            _deck_capture(prs, label, capture, ledger)
            capture_sizes[len(prs.slides)] = capture.size_px
        if account_dollars:
            _deck_pair_dollars(prs, source, label)
            _deck_portfolio(prs, source, label, ledger)
    _deck_hodl(prs, source, account_dollars)
    _deck_portfolio_named(prs, source, ledger)
    _deck_perspective(prs, source, ledger)
    if account_dollars:
        _deck_fall_dollars(prs, source)
        _deck_cause_dollars(prs, source)
    _deck_band_bars(prs, source)
    _deck_band_edges(prs, source)
    _deck_grader(prs)
    _deck_limits(prs, source)
    _deck_provenance(prs, source, ledger, len(capture_sizes))
    if ta_page is not None:
        _deck_ta_report(prs, ta_page)
    prs.core_properties.title = title
    written = BytesIO()
    prs.save(written)
    faults = deck_frame_faults(
        pptx.Presentation(BytesIO(written.getvalue())), captures=capture_sizes
    )
    if faults:
        raise DeckFrameError(faults)
    deck.parent.mkdir(parents=True, exist_ok=True)
    deck.write_bytes(written.getvalue())
    absent = ledger.absences()
    unshown = ", ".join(capture.example for capture in unplaced) or "none"
    return (
        f"{len(prs.slides)} slides, {ledger.embedded()} figures,"
        f" {len(capture_sizes)} of {len(captures)} captures placed, captures with no"
        f" chart slide {unshown}, absent {absent}"
    )


def build(
    docs_dir: Path,
    figures_dir: Path,
    output: Path,
    statements: Sequence[tuple[str, str]] = (),
) -> BuildResult:
    """Render the manual under ``docs_dir``, with each figure's ``statements``, to
    ``output`` and measure the written PDF."""
    manual = load_manual(docs_dir, figures_dir, statements)
    doc = paginate(manual, output)
    entries = doc.landed
    part_list = (docs_dir / PART_LIST_FILE).read_text(encoding="utf-8")
    checks = (
        ("part numbers", *verify_part_numbers(manual.parts)),
        ("count word", *verify_count_word(part_list, len(manual.parts))),
        (
            "sections present",
            *verify_sections_present(output, (manual.cover, *manual.rows)),
        ),
        ("contents pages", *verify_toc_pages(output, entries)),
        ("contents map", *verify_contents_map(entries)),
        ("no raw markup", *verify_no_raw_markup(output)),
        (CHART_CHECK, *verify_charts_fit(doc.drawn)),
    )
    return BuildResult(output=output, entries=tuple(entries), checks=checks)


def console_safe(text: str) -> str:
    """Return ``text`` with any character the stdout encoding cannot carry replaced."""
    encoding = sys.stdout.encoding or "ascii"
    return text.encode(encoding, "replace").decode(encoding, "replace")


def check_line(name: str, ok: bool, detail: str) -> str:
    """Return the printed line for check ``name``: its name, ``ok`` or ``FAILED``, and ``detail``."""
    return f"{name}: {'ok' if ok else 'FAILED'} - {detail}"


VENUE_QUOTE = "USD"
VENUE_AGENT = "five-minute-candle-cache"
REQUEST_SLOTS = RA_CHUNK_DAYS - 2
FETCH_LEAD_MS = REQUEST_SLOTS * BAND_BAR_MS


@dataclass(frozen=True)
class CacheFill:
    """One base's asset, label and the ``fetch_spans`` its cache file is asked for."""

    asset: str
    label: str
    spans: tuple[tuple[int, int], ...]


def fetch_spans(
    rows: Sequence[Sequence[float]],
    fills: Sequence[Fill],
) -> list[tuple[int, int]]:
    """Return the ``lacking_spans`` of the ``chart_window`` opened ``FETCH_LEAD_MS``
    early, so the venue supplies the band's warm-up candles."""
    start_ms, end_ms = chart_window(fills)
    return lacking_spans(rows, start_ms - FETCH_LEAD_MS, end_ms)


def request_windows(first_ms: int, last_ms: int) -> list[tuple[int, int]]:
    """Return each request's first and last opening: ``REQUEST_SLOTS`` slots of
    ``first_ms`` to ``last_ms`` and one slot more on each side."""
    step_ms = REQUEST_SLOTS * BAND_BAR_MS
    windows: list[tuple[int, int]] = []
    for opening_ms in range(first_ms, last_ms + 1, step_ms):
        closing_ms = min(opening_ms + step_ms - BAND_BAR_MS, last_ms)
        windows.append((opening_ms - BAND_BAR_MS, closing_ms + BAND_BAR_MS))
    return windows


def venue_rows(payload: object) -> list[list[float]]:
    """Return the venue's ``[time, low, high, open, close, volume]`` rows as tablet
    rows: TypeError for an answer that is not a list, ValueError for a row off the
    ``BAND_BAR_MS`` grid or whose high and low do not hold its open and close."""
    if not isinstance(payload, list):
        message = f"the venue answered {payload!r}"
        raise TypeError(message)
    out: list[list[float]] = []
    for cells in payload:
        stamp_s, low, high, opening, closing, volume = (float(cell) for cell in cells)
        stamp_ms = round(stamp_s * 1000)
        if (
            stamp_ms % BAND_BAR_MS
            or not all(math.isfinite(value) for value in (low, high, volume))
            or not low <= min(opening, closing) <= max(opening, closing) <= high
            or volume < 0.0
        ):
            message = f"venue row {cells!r} is not a {BAND_BAR_NAME} candle"
            raise ValueError(message)
        out.append([stamp_ms, opening, high, low, closing, volume])
    return out


def venue_candles(product: str, window: tuple[int, int]) -> list[list[float]]:
    """Return ``product``'s ``venue_rows`` from ``window``'s first to last opening."""
    opening_ms, closing_ms = window
    query = urllib.parse.urlencode(
        {
            "granularity": BAND_BAR_MS // 1000,
            "start": utc_ms(opening_ms).isoformat(),
            "end": utc_ms(closing_ms).isoformat(),
        },
    )
    request = SafeRequest(f"{CoinbasePublicCandles.BASE_URL}/{product}/candles?{query}")
    request.add_header("User-Agent", VENUE_AGENT)
    with safe_urlopen(request) as response:
        return venue_rows(json.loads(response.read().decode("utf-8")))


class VenueRequests:
    """One fetch's venue requests, each sent ``RaCoinbaseAdapter.chunk_sleep_s`` or
    more after the one before."""

    def __init__(self) -> None:
        """Start with no request sent and no refusal heard."""
        self.count = 0
        self.last_s = -math.inf
        self.closest_s = math.inf
        self.refusals: list[str] = []

    def _send(self, product: str, window: tuple[int, int]) -> list[list[float]]:
        """Wait out ``RaCoinbaseAdapter.chunk_sleep_s`` after ``last_s``, then send."""
        due_s = self.last_s + RaCoinbaseAdapter.chunk_sleep_s
        time.sleep(max(0.0, due_s - time.monotonic()))
        sent_s = time.monotonic()
        self.closest_s = min(self.closest_s, sent_s - self.last_s)
        self.last_s = sent_s
        self.count += 1
        return venue_candles(product, window)

    def _refused(
        self,
        error: BaseException,
        attempt: int,
        retry: bool,
        wait_s: float,
    ) -> None:
        """Record one refused request, its attempt and the wait before the next."""
        self.refusals.append(
            f"attempt {attempt + 1}: {error}; asks again {retry}, after {wait_s:g} s",
        )

    def ask(self, product: str, window: tuple[int, int]) -> list[list[float]]:
        """Return ``venue_candles``, asking again after a 429 or a server error."""
        return retry_sync(
            lambda: self._send(product, window),
            attempts=RaCoinbaseAdapter.retry_max,
            delay_for=exponential_delay(RaCoinbaseAdapter.retry_base_s),
            is_retryable=is_transient_http,
            on_failure=self._refused,
        )


def cached_spans(asset: str, cache_dir: Path) -> tuple[tuple[int, int], ...]:
    """Return the spans one base's cache file was asked for, or none."""
    path = candle_file(cache_dir, asset)
    if not path.is_file():
        return ()
    body = json.loads(path.read_text(encoding="utf-8"))
    return tuple((int(first), int(last)) for first, last in body.get("spans", []))


def cache_plan(evidence: Evidence, closed_ms: int) -> list[CacheFill]:
    """Return a ``CacheFill`` for each charted base whose ``fetch_spans`` hold a slot
    up to ``closed_ms``."""
    groups = label_groups(evidence.labels, evidence.fills)
    plan: list[CacheFill] = []
    for asset, label in sorted(evidence.labels.items(), key=lambda pair: pair[1]):
        held = groups.get(label)
        if not held:
            continue
        spans = tuple(
            (first_ms, min(last_ms, closed_ms))
            for first_ms, last_ms in fetch_spans(evidence.candles[asset], held)
            if first_ms <= closed_ms
        )
        if spans:
            plan.append(CacheFill(asset, label, spans))
    return plan


def write_cache_file(
    venue: VenueRequests,
    fill: CacheFill,
    tablet: Sequence[Sequence[float]],
    cache_dir: Path,
) -> str:
    """Write ``fill``'s venue candles in slots ``tablet`` lacks, and return its line."""
    product = f"{fill.asset.upper()}-{VENUE_QUOTE}"
    windows = [
        window for first, last in fill.spans for window in request_windows(first, last)
    ]
    try:
        answers = [venue.ask(product, window) for window in windows]
    except HTTPError as error:
        if error.code != HTTPStatus.NOT_FOUND:
            raise
        return f"{fill.label}: the venue lists no {VENUE_QUOTE} product, no file"
    tablet_ms = {int(row[0]) for row in tablet}
    kept: dict[int, list[float]] = {}
    for answer in answers:
        for row in answer:
            stamp_ms = int(row[0])
            asked = any(
                first_ms <= stamp_ms <= last_ms for first_ms, last_ms in fill.spans
            )
            if asked and stamp_ms not in tablet_ms:
                kept.setdefault(stamp_ms, row)
    candles = [kept[stamp_ms] for stamp_ms in sorted(kept)]
    atomic_write_json(
        candle_file(cache_dir, fill.asset),
        {
            "asset": fill.asset,
            "product": product,
            "source": f"{CoinbasePublicCandles.BASE_URL}/{product}/candles",
            "fetched_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "spans": [list(span) for span in fill.spans],
            "requests": len(windows),
            "candles": candles,
        },
        indent=None,
        separators=(",", ":"),
    )
    slots = sum((last - first) // BAND_BAR_MS + 1 for first, last in fill.spans)
    return (
        f"{fill.label}: {len(candles)} candles in {slots} slots,"
        f" {len(windows)} requests"
    )


def catch_up_charted(evidence_dir: Path, history_dir: Path | None = None) -> int:
    """Run ``run_catch_up`` over the ``TABLETS_DIR`` tablets of the bases
    ``read_evidence`` labels, and return its exit code."""
    from src.trading.stone_tablets.catch_up import run_catch_up

    evidence = read_evidence(evidence_dir, history_dir=history_dir)
    labels = evidence.labels if evidence is not None else {}
    return run_catch_up(TABLETS_DIR, frozenset(labels))


def fill_candle_cache(
    evidence_dir: Path, history_dir: Path | None = None
) -> Iterator[str]:
    """Write each ``cache_plan`` base's file under ``CANDLE_CACHE_FOLDER``, yielding
    the request count before the first request and one line per base."""
    evidence = read_evidence(evidence_dir, history_dir=history_dir)
    if evidence is None:
        missing = evidence_dir / TRANSACTIONS_FOLDER
        yield f"absent - no History store fill in the record; {missing} adds none"
        return
    cache_dir = evidence_dir / CANDLE_CACHE_FOLDER
    closed_ms = bar_start_ms(datetime.now(timezone.utc)) - BAND_BAR_MS
    plan = [
        fill
        for fill in cache_plan(evidence, closed_ms)
        if cached_spans(fill.asset, cache_dir) != fill.spans
    ]
    total = sum(len(request_windows(*span)) for fill in plan for span in fill.spans)
    yield (
        f"requests: {total} for {len(plan)} bases, at most one each"
        f" {RaCoinbaseAdapter.chunk_sleep_s:g} s"
    )
    venue = VenueRequests()
    for fill in plan:
        yield write_cache_file(venue, fill, evidence.candles[fill.asset], cache_dir)
    yield (
        f"sent {venue.count} requests, the closest two {venue.closest_s:.2f} s apart,"
        f" {len(venue.refusals)} refused"
    )
    yield from venue.refusals


def page_statements(evidence: Evidence | None) -> list[tuple[str, str]]:
    """Return each base page figure's file name with its ``hodl_statement`` in public
    words."""
    if evidence is None:
        return []
    hodl = evidence.hodl
    return [
        (asset_figure_name("vwap", row.label), hodl_statement(row, hodl.last_day))
        for row in hodl.rows
    ]


def write_evidence(args: argparse.Namespace) -> list[tuple[str, str]] | None:
    """Write and print each figure and deck from one ``read_evidence`` pass, returning
    ``page_statements``, or None on a refusal."""
    evidence = read_evidence(args.evidence_dir, args.motd, args.history_dir)
    for line in record_lines(evidence, args.history_dir):
        print(console_safe(line))
    for figure, outcome in write_evidence_figures(
        args.figures_dir, args.evidence_dir, evidence
    ):
        print(console_safe(f"figure {figure}: {outcome}"))
    pictures = slide_pictures(evidence)
    captures = read_precision(args.evidence_dir)
    print(console_safe(f"precision captures: {len(captures)} read"))
    chart = read_portfolio(args.evidence_dir)
    for line in portfolio_lines(chart, evidence, args.evidence_dir):
        print(console_safe(line))
    decks = [(args.deck, False, pictures)]
    perspective = None
    if args.operator_deck is not None:
        try:
            drawn, perspective = operator_pictures(args, evidence, chart, pictures)
        except DeckFrameError as refusal:
            for fault in refusal.faults:
                print(
                    console_safe(f"deck {args.operator_deck.name}: refused - {fault}")
                )
            return None
        decks.append((args.operator_deck, True, drawn))
    ta_page = args.docs_dir / TA_REPORT_FILE
    for deck, dollars, held in decks:
        try:
            outcome = write_evidence_deck(
                deck,
                held,
                evidence,
                account_dollars=dollars,
                ta_page=ta_page,
                portfolio=chart,
                captures=captures,
                perspective=perspective,
            )
        except DeckFrameError as refusal:
            for fault in refusal.faults:
                print(console_safe(f"deck {deck.name}: refused - {fault}"))
            return None
        print(console_safe(f"deck {deck.name}: {outcome}"))
    return page_statements(evidence)


def page_main(args: argparse.Namespace) -> int:
    """Render ``args.page`` alone, print its page count and any chart check, and return the exit code."""
    pages, drawn = write_page_pdf(
        args.page, args.figures_dir, args.page_output, args.page_title
    )
    print(console_safe(f"page pdf: {args.page_output}, {pages} pages"))
    if not drawn:
        return 0
    fits, detail = verify_charts_fit(drawn)
    print(console_safe(check_line(CHART_CHECK, fits, detail)))
    return 0 if fits else 1


def main(argv: list[str] | None = None) -> int:
    """Run ``fill_candle_cache``, build the manual, print its contents and every check, and return the exit code."""
    parser = argparse.ArgumentParser(description="Render docs/manual to a PDF.")
    parser.add_argument("--docs-dir", type=Path, default=DEFAULT_DOCS_DIR)
    parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
    parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
    parser.add_argument("--evidence-dir", type=Path, default=EVIDENCE_DIR)
    parser.add_argument(
        "--history-dir",
        type=Path,
        default=None,
        help="read the History store's market files in this folder, writing nothing",
    )
    parser.add_argument("--deck", type=Path, default=DEFAULT_DECK)
    parser.add_argument(
        "--motd",
        type=motd_percent,
        default=DEFAULT_MOTD_PCT,
        help="the MOTD in percent that every base's pairs clear",
    )
    parser.add_argument(
        "--operator-deck",
        type=Path,
        default=None,
        help="also write the deck with account dollars here, outside the repository",
    )
    parser.add_argument(
        "--measure",
        action="store_true",
        help="print the record's reading and tables, and build no PDF",
    )
    parser.add_argument(
        "--fetch-candles",
        action="store_true",
        help=(
            "bring the tracked Stone Tablet of each charted base to the newest closed "
            "candle, then fill the five-minute candle cache from the venue, and build "
            "no PDF"
        ),
    )
    parser.add_argument(
        "--page",
        type=Path,
        default=None,
        help="render this one markdown page to --page-output, and build nothing else",
    )
    parser.add_argument("--page-output", type=Path, default=None)
    parser.add_argument("--page-title", default="Acervator")
    args = parser.parse_args(argv)

    if args.page is not None:
        if args.page_output is None:
            parser.error("--page needs --page-output")
        return page_main(args)

    if args.measure:
        evidence = read_evidence(args.evidence_dir, args.motd, args.history_dir)
        print(console_safe(store_line(evidence, args.history_dir)))
        for line in measurement_lines(evidence, args.evidence_dir):
            print(console_safe(line))
        chart = read_portfolio(args.evidence_dir)
        for line in portfolio_lines(chart, evidence, args.evidence_dir):
            print(console_safe(line))
        return 0

    if args.fetch_candles:
        if catch_up_charted(args.evidence_dir, args.history_dir):
            return 1
        for line in fill_candle_cache(args.evidence_dir, args.history_dir):
            print(console_safe(line), flush=True)
        return 0

    for line in fill_candle_cache(args.evidence_dir, args.history_dir):
        print(console_safe(line), flush=True)
    statements = write_evidence(args)
    if statements is None:
        return 1
    result = build(args.docs_dir, args.figures_dir, args.output, statements)
    for entry in result.entries:
        print(console_safe(f"{'    ' * entry.level}{entry.label}  {entry.page}"))
    print(f"pdf: {result.output}")
    for name, ok, detail in result.checks:
        print(console_safe(check_line(name, ok, detail)))
    return 0 if result.passed else 1


if __name__ == "__main__":
    sys.exit(main())
