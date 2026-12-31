"""Write the Simulator's copy of Live's bots, variants and chart painter under ``CLONE_ROOT``; ``--check`` exits 1 while stale."""

from __future__ import annotations

import argparse
import ast
import re
import sys
from dataclasses import dataclass
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_ROOT = REPO_ROOT / "src"
CLONE_ROOT = SRC_ROOT / "simulator" / "clone"
CLONE_PACKAGE = "src.simulator.clone"
BUBBLE_MODULE = CLONE_PACKAGE + ".bubble"
BUBBLE_FILE = CLONE_ROOT / "bubble.py"
OWN_FILES = frozenset({BUBBLE_FILE, CLONE_ROOT / "venue.py"})
ROOT_PACKAGE = "src"
ENTRY_MODULES = [
    "src.trading.scrumming_bot",
    "src.trading.extractor_bot",
    "src.trading.bot_variants",
    "src.gui.native_chart",
]
VERSION_MODULE = "src._version"

CLOCK_STAND_INS = {
    "time": "clock_time",
    "uuid": "run_ids",
    "datetime.datetime": "ClockDatetime",
}
CLOCK_MODULE_ROOTS = ("time", "datetime", "uuid")
BASE_CLOCK_READERS = frozenset({"now", "today", "utcnow"})
FORMATTER_CHAIN = "logging.Formatter"
FORMATTER_STAND_IN = "RunClockFormatter"
RUN_STAMP_STAND_IN = "run_stamped"
RUN_SEEN_STAND_IN = "run_seen"

NO_VENUE = "the Simulator reaches no venue"
NO_VENUE_CALL = "the copy reaches no venue, so it records no venue call"
NO_MESSAGE = "no message leaves the Simulator"
NO_CREDENTIALS = "the Simulator never reads the credentials"
NO_SOUND = "no sound plays in the Simulator"
NO_BROWSER = "nothing opens a browser from the Simulator"


def _refused(reason: str, *qualnames: str) -> dict[str, str]:
    """Map each of ``qualnames`` to ``reason``."""
    return {qualname: reason for qualname in qualnames}


REFUSALS: dict[str, dict[str, str]] = {
    "src.core.encryption": _refused(
        NO_CREDENTIALS,
        "derive_key",
        "decrypt",
        "_fallback_decrypt",
        "open_under_key",
        "open_master_key",
        "open_payload",
        "read_master_key",
        "KeyringManager.__init__",
        "KeyringManager.has_secure_backend",
        "KeyringManager._require_backend_or_allowed",
        "KeyringManager.store",
        "KeyringManager.retrieve",
        "KeyringManager.delete",
        "FileVault.load",
    ),
    "src.core.sms_engine": _refused(
        NO_MESSAGE, "SMSEngine._send_twilio", "SMSEngine._send_email_gateway"
    ),
    "src.core.notifications": _refused(
        NO_MESSAGE,
        "NotificationManager._send_telegram",
        "NotificationManager._send_sms",
        "NotificationManager._send_sound",
        "NotificationManager._deliver_queued",
    ),
    "src.core.sound_engine": _refused(
        NO_SOUND, "SoundEngine._ensure_sounds", "SoundEngine.play"
    ),
    "src.core.safe_url": _refused(NO_VENUE, "safe_urlopen", "_build_restricted_opener"),
    "src.exchange.ccxt_connector": _refused(NO_VENUE, "CCXTConnector.sync_connect"),
    "src.exchange.data_pool": _refused(
        NO_VENUE,
        "MarketDataPool.get_or_fetch_ticker",
        "MarketDataPool.get_or_fetch_ohlcv",
        "MarketDataPool.get_ohlcv_since",
        "MarketDataPool.get_or_fetch_balance",
        "MarketDataPool.refresh_all_tickers",
    ),
    "src.exchange.market_pairs_scout": _refused(
        NO_VENUE, "MarketPairsScout.refresh_from_connectors"
    ),
    "src.exchange.api_logger": _refused(
        NO_VENUE_CALL, "log_api_call", "record_venue_call"
    ),
    "src.exchange.api_load_monitor": _refused(NO_VENUE, "APILoadMonitor.sample"),
    "src.trading.stone_tablets.fetcher": _refused(
        NO_VENUE,
        "PublicCandles.__init__",
        "PublicCandles.page_rows",
        "PublicCandles.pace_s",
        "PublicCandles.candle_read",
        "PublicCandles.get_ohlcv",
        "ExchangeAdapter.fetch_chunk",
        "CandleAdapter.fetch_chunk",
        "RecordAdapter.fetch_chunk",
        "adapter_builder",
        "discover_all_exchange_markets",
    ),
    "src.trading.ata_spm_push": _refused(NO_BROWSER, "open_path"),
    "src.trading.live_monitor": _refused(NO_MESSAGE, "LiveMonitor._call"),
}

#: Each function, the call it writes a line with, and that call's argument ``RUN_STAMP_STAND_IN`` wraps.
RUN_WRITERS: dict[str, tuple[tuple[str, str, int], ...]] = {
    "src.core.logging_engine": (("LogEntry.to_json", "json.dumps", 0),),
    "src.core.signal_contract": (("Signal.to_json", "json.dumps", 0),),
    "src.exchange.history_store": (
        ("stored_line", "json.dumps", 0),
        ("HistoryStore._write_spans", "atomic_write_json", 1),
    ),
}
#: Each function and the call it reads a line back with, which ``RUN_SEEN_STAND_IN`` wraps.
RUN_READERS: dict[str, tuple[tuple[str, str], ...]] = {
    "src.exchange.history_store": (
        ("read_lines", "json.loads"),
        ("HistoryStore._read_spans", "json.loads"),
    ),
}

GUARDED_ROOTS = (
    "aiohttp",
    "ccxt",
    "http.client",
    "http.server",
    "httpx",
    "keyring",
    "requests",
    "smtplib",
    "socket",
    "ssl",
    "urllib.request",
    "webbrowser",
    "websocket",
    "websockets",
    "winsound",
)
ALLOWED_CHAINS = ("ccxt.base.errors", "urllib.request.Request")
BLACK_LINE_LENGTH = 88
FROM_SRC = re.compile(rb"from\s+(src(?:\.\w+)*)\s+import\b")
DefNode = ast.FunctionDef | ast.AsyncFunctionDef
ImportNode = ast.Import | ast.ImportFrom


class CloneError(Exception):
    """A Live file the command cannot copy as ``REFUSALS`` and its rules state."""


@dataclass(frozen=True)
class Edit:
    """Replace bytes ``start`` to ``end`` of a normalised source with ``text``."""

    start: int
    end: int
    text: bytes


@dataclass(frozen=True)
class Source:
    """One file's bytes with ``\\n`` line ends, its ``tree`` and each line's ``starts`` offset."""

    data: bytes
    tree: ast.Module
    starts: tuple[int, ...]

    @classmethod
    def parse(cls, data: bytes, label: str) -> Source:
        """Parse ``data``, naming ``label`` when it does not parse."""
        try:
            tree = ast.parse(data)
        except SyntaxError as exc:
            raise CloneError(f"{label}: the copy does not parse: {exc}") from exc
        starts = [0, 0]
        pos = data.find(b"\n")
        while pos != -1:
            starts.append(pos + 1)
            pos = data.find(b"\n", pos + 1)
        starts.append(len(data))
        return cls(data, tree, tuple(starts))

    def at(self, lineno: int, col: int) -> int:
        """The byte offset of ``col`` on line ``lineno``."""
        return self.starts[lineno] + col

    def span(self, node: ast.expr | ast.stmt | ast.alias) -> tuple[int, int]:
        """The byte span ``node`` covers."""
        end_lineno = node.end_lineno or node.lineno
        return self.at(node.lineno, node.col_offset), self.at(
            end_lineno, node.end_col_offset or 0
        )

    def line_end(self, lineno: int) -> int:
        """The offset just past line ``lineno``'s line end."""
        return self.starts[min(lineno + 1, len(self.starts) - 1)]


def module_file(name: str) -> Path | None:
    """Live's file for module ``name``, or None when ``name`` is no module."""
    parts = name.split(".")[1:]
    if parts and SRC_ROOT.joinpath(*parts).with_suffix(".py").is_file():
        return SRC_ROOT.joinpath(*parts).with_suffix(".py")
    package = SRC_ROOT.joinpath(*parts, "__init__.py")
    return package if package.is_file() else None


def read_live(path: Path) -> tuple[bytes, bool]:
    """``path``'s bytes with ``\\n`` line ends, and whether it ends lines with ``\\r\\n``."""
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raise CloneError(f"{path}: a byte order mark the command does not copy")
    crlf = raw.count(b"\r\n")
    if (crlf and crlf != raw.count(b"\n")) or b"\r" in raw.replace(b"\r\n", b""):
        raise CloneError(f"{path}: mixed line endings")
    return raw.replace(b"\r\n", b"\n"), bool(crlf)


def chain_of(node: ast.expr) -> str:
    """The dotted name ``node`` spells, or '' when it is not a plain name chain."""
    parts: list[str] = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return ""
    return ".".join([node.id, *reversed(parts)])


def definitions(tree: ast.Module) -> tuple[dict[str, DefNode], dict[str, int]]:
    """Each function's qualified name mapped to its node, and how often each name occurs."""
    found: dict[str, DefNode] = {}
    counts: dict[str, int] = {}

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.ClassDef):
                visit(child, f"{prefix}{child.name}.")
            elif isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef)):
                qualname = prefix + child.name
                found[qualname] = child
                counts[qualname] = counts.get(qualname, 0) + 1
                visit(child, f"{qualname}.")
            else:
                visit(child, prefix)

    visit(tree, "")
    return found, counts


def import_edits(source: Source, depth: int) -> list[Edit]:
    """Turn each ``from src...`` import into the relative import naming the same copied module."""
    edits: list[Edit] = []
    for node in ast.walk(source.tree):
        if isinstance(node, ast.Import) and any(
            a.name == "src" or a.name.startswith("src.") for a in node.names
        ):
            raise CloneError(f"line {node.lineno}: an `import src` form")
        if not isinstance(node, ast.ImportFrom) or node.level or not node.module:
            continue
        if node.module != "src" and not node.module.startswith("src."):
            continue
        if node.module.startswith("src.simulator"):
            raise CloneError(f"line {node.lineno}: Live imports {node.module}")
        match = FROM_SRC.match(source.data, source.at(node.lineno, node.col_offset))
        if match is None:
            raise CloneError(f"line {node.lineno}: an import the command cannot read")
        dots = b"." * (depth + 1)
        rest = node.module[len("src.") :].encode() if "." in node.module else b""
        edits.append(Edit(match.start(1), match.end(1), dots + rest))
    return edits


def home_text(node: ast.Call, name: str) -> str:
    """What replaces ``node`` when it names the home folder or project root, else ''."""
    called = chain_of(node.func)
    if called == "Path.home" and not node.args:
        return "simulator_home()"
    if called == "project_root" and not node.args and name != VERSION_MODULE:
        return "simulator_home()"
    if called != "os.path.expanduser":
        return ""
    arg = node.args[0] if len(node.args) == 1 else None
    value = arg.value if isinstance(arg, ast.Constant) else None
    if not isinstance(value, str) or not (value == "~" or value.startswith("~/")):
        raise CloneError(
            f"line {node.lineno}: an expanduser form the command cannot copy"
        )
    rest = value[2:]
    if '"' in rest or "\\" in rest:
        raise CloneError(f"line {node.lineno}: a home path holding a quote")
    return f'str(simulator_home() / "{rest}")' if rest else "str(simulator_home())"


def home_edits(source: Source, name: str) -> list[Edit]:
    """Point each home folder and project root call at ``simulator_home()``."""
    edits: list[Edit] = []
    for node in ast.walk(source.tree):
        text = home_text(node, name) if isinstance(node, ast.Call) else ""
        if text:
            start, end = source.span(node)
            edits.append(Edit(start, end, text.encode()))
    return edits


def statement_of(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> ast.stmt:
    """The innermost statement ``parents`` names as holding ``node``."""
    current = parents.get(node)
    while current is not None:
        if isinstance(current, ast.stmt):
            return current
        current = parents.get(current)
    raise CloneError("a call no statement holds")


def one_call(function: DefNode, chain: str, label: str) -> ast.Call:
    """The one call in ``function`` whose callee spells ``chain``; ``CloneError`` for none or several."""
    calls = [
        node
        for node in ast.walk(function)
        if isinstance(node, ast.Call) and chain_of(node.func) == chain
    ]
    if len(calls) != 1:
        raise CloneError(f"{label} holds {len(calls)} {chain} calls, not one")
    return calls[0]


def wrapped_edit(source: Source, node: ast.expr, stand_in: str, label: str) -> Edit:
    """Wrap ``node``, on one line, in a call of ``stand_in``; ``CloneError`` past ``BLACK_LINE_LENGTH``."""
    if node.lineno != node.end_lineno:
        raise CloneError(f"{label}: the expression to wrap spans lines")
    start, end = source.span(node)
    line = source.data[source.starts[node.lineno] : source.line_end(node.lineno)]
    text = stand_in.encode() + b"(" + source.data[start:end] + b")"
    if len(line.rstrip(b"\n")) + len(text) - (end - start) > BLACK_LINE_LENGTH:
        raise CloneError(f"{label}: a wrapped line longer than black lays out")
    return Edit(start, end, text)


def rebound_edit(
    source: Source, function: DefNode, call: ast.Call, name: str, label: str
) -> Edit:
    """Insert ``name = RUN_STAMP_STAND_IN(name)`` on its own line before the statement of ``function`` holding ``call``."""
    parents = {c: p for p in ast.walk(function) for c in ast.iter_child_nodes(p)}
    statement = statement_of(call, parents)
    at = source.starts[statement.lineno]
    if source.data[at : source.at(statement.lineno, statement.col_offset)].strip():
        raise CloneError(f"{label}: the statement to stamp shares its line")
    text = f"{' ' * statement.col_offset}{name} = {RUN_STAMP_STAND_IN}({name})"
    if len(text) > BLACK_LINE_LENGTH:
        raise CloneError(f"{label}: a rebinding line longer than black lays out")
    return Edit(at, at, f"{text}\n".encode())


def stamp_edits(source: Source, name: str) -> list[Edit]:
    """The ``RUN_WRITERS`` and ``RUN_READERS`` edits of module ``name``: each writer's argument stamped, each reader's call seen."""
    found, counts = definitions(source.tree)
    edits: list[Edit] = []
    for qualname, chain, index in RUN_WRITERS.get(name, ()):
        if counts.get(qualname) != 1:
            raise CloneError(f"{name}: {qualname} is not defined once in Live's file")
        label = f"{name}: {qualname}"
        call = one_call(found[qualname], chain, label)
        if len(call.args) <= index:
            raise CloneError(f"{label}: its {chain} call takes no argument {index}")
        arg = call.args[index]
        if isinstance(arg, ast.Name):
            edits.append(rebound_edit(source, found[qualname], call, arg.id, label))
        else:
            edits.append(wrapped_edit(source, arg, RUN_STAMP_STAND_IN, label))
    for qualname, chain in RUN_READERS.get(name, ()):
        if counts.get(qualname) != 1:
            raise CloneError(f"{name}: {qualname} is not defined once in Live's file")
        label = f"{name}: {qualname}"
        call = one_call(found[qualname], chain, label)
        edits.append(wrapped_edit(source, call, RUN_SEEN_STAND_IN, label))
    return edits


def refusal_text(node: DefNode, reason: str, indent: int) -> bytes:
    """The ``raise SimulatorRefusal`` statement for ``node``, passing its arguments, as black lays it out."""
    args = node.args
    names = [a.arg for a in [*args.posonlyargs, *args.args]]
    static = any(chain_of(d) == "staticmethod" for d in node.decorator_list)
    if names and names[0] in ("self", "cls") and not static:
        names = names[1:]
    names += [f"*{args.vararg.arg}"] if args.vararg else []
    names += [a.arg for a in args.kwonlyargs]
    names += [f"**{args.kwarg.arg}"] if args.kwarg else []
    items = [f'"{reason}"', *names]
    pad = " " * indent
    one = f"{pad}raise SimulatorRefusal({', '.join(items)})"
    if len(one) <= BLACK_LINE_LENGTH:
        return f"{one}\n".encode()
    middle = f"{pad}    {', '.join(items)}"
    if len(middle) <= BLACK_LINE_LENGTH:
        return f"{pad}raise SimulatorRefusal(\n{middle}\n{pad})\n".encode()
    lines = "".join(f"{pad}    {item},\n" for item in items)
    return f"{pad}raise SimulatorRefusal(\n{lines}{pad})\n".encode()


def refusal_edits(source: Source, name: str) -> list[Edit]:
    """Replace each refused function's body, after its docstring, with a ``SimulatorRefusal``."""
    found, counts = definitions(source.tree)
    edits: list[Edit] = []
    for qualname, reason in sorted(REFUSALS.get(name, {}).items()):
        if counts.get(qualname) != 1:
            raise CloneError(f"{name}: {qualname} is not defined once in Live's file")
        node = found[qualname]
        first = node.body[0]
        if first.lineno == node.lineno:
            raise CloneError(f"{name}: {qualname} is a one-line function")
        has_doc = isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant)
        has_doc = has_doc and isinstance(getattr(first, "value").value, str)
        if has_doc and len(node.body) == 1:
            at = source.line_end(first.end_lineno or first.lineno)
            edits.append(Edit(at, at, refusal_text(node, reason, first.col_offset)))
            continue
        kept = node.body[1] if has_doc else first
        last = node.body[-1]
        end = source.line_end(last.end_lineno or last.lineno)
        text = refusal_text(node, reason, kept.col_offset)
        edits.append(Edit(source.starts[kept.lineno], end, text))
    return edits


def class_members(node: ast.ClassDef) -> set[str]:
    """The names ``node``'s body defines, and each stdlib ``datetime`` base's names but ``BASE_CLOCK_READERS``."""
    import datetime as stdlib_datetime

    names: set[str] = set()
    for item in node.body:
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef)):
            names.add(item.name)
        elif isinstance(item, ast.Assign):
            names.update(t.id for t in item.targets if isinstance(t, ast.Name))
    for base in node.bases:
        held = getattr(stdlib_datetime, chain_of(base), None)
        if isinstance(held, type):
            names.update(set(dir(held)) - BASE_CLOCK_READERS)
            names.add("__call__")
    return names


def stand_in_members() -> dict[str, frozenset[str]]:
    """Each stand-in ``BUBBLE_FILE`` binds, a class or an instance, mapped to the member names it answers."""
    tree = ast.parse(BUBBLE_FILE.read_bytes())
    classes = {n.name: n for n in tree.body if isinstance(n, ast.ClassDef)}
    members = {
        name: frozenset(class_members(node))
        for name, node in classes.items()
        if node.bases and "__call__" in class_members(node)
    }
    for node in tree.body:
        if not isinstance(node, ast.Assign) or not isinstance(node.value, ast.Call):
            continue
        held = classes.get(chain_of(node.value.func))
        if held is None:
            continue
        for target in node.targets:
            if isinstance(target, ast.Name):
                members[target.id] = frozenset(class_members(held))
    return members


def clock_import(stand_in: str, bound: str) -> str:
    """The import that binds ``bound`` to ``stand_in`` from ``BUBBLE_MODULE``."""
    return f"from {BUBBLE_MODULE} import {stand_in} as {bound}"


def clock_import_edits(source: Source, name: str) -> list[Edit]:
    """Rebind each ``CLOCK_STAND_INS`` import of the copy of ``name`` to its stand-in."""
    edits: list[Edit] = []
    for node in ast.walk(source.tree):
        if isinstance(node, ast.Import):
            hits = [a for a in node.names if a.name.split(".")[0] in CLOCK_MODULE_ROOTS]
            if not hits:
                continue
            if any(a.name not in CLOCK_STAND_INS for a in hits):
                raise CloneError(f"{name} line {node.lineno}: a clock import form")
            lines = [
                clock_import(CLOCK_STAND_INS[a.name], a.asname or a.name) for a in hits
            ]
            pad = " " * node.col_offset
            if len(hits) == len(node.names):
                start, end = source.span(node)
                edits.append(Edit(start, end, f"\n{pad}".join(lines).encode()))
            else:
                edits += [alias_edit(source, alias) for alias in hits]
                at = source.line_end(node.end_lineno or node.lineno)
                text = "".join(f"{pad}{line}\n" for line in lines)
                edits.append(Edit(at, at, text.encode()))
        elif isinstance(node, ast.ImportFrom) and not node.level:
            if node.module not in CLOCK_MODULE_ROOTS:
                continue
            if node.module != "datetime":
                raise CloneError(f"{name} line {node.lineno}: a clock import form")
            hits = [a for a in node.names if f"datetime.{a.name}" in CLOCK_STAND_INS]
            lines = [
                clock_import(CLOCK_STAND_INS[f"datetime.{a.name}"], a.asname or a.name)
                for a in hits
            ]
            pad = " " * node.col_offset
            if hits and len(hits) == len(node.names):
                start, end = source.span(node)
                edits.append(Edit(start, end, f"\n{pad}".join(lines).encode()))
            elif hits:
                edits += [alias_edit(source, alias) for alias in hits]
                at = source.line_end(node.end_lineno or node.lineno)
                text = "".join(f"{pad}{line}\n" for line in lines)
                edits.append(Edit(at, at, text.encode()))
    return edits


def formatter_edits(source: Source) -> list[Edit]:
    """Point each ``FORMATTER_CHAIN`` the stdlib ``logging`` names at ``FORMATTER_STAND_IN``."""
    logging_names = {
        bound_name(node, alias)
        for node in ast.walk(source.tree)
        if isinstance(node, ast.Import)
        for alias in node.names
        if alias.name == "logging"
    }
    edits: list[Edit] = []
    for node in ast.walk(source.tree):
        if not isinstance(node, ast.Attribute) or node.attr != "Formatter":
            continue
        if isinstance(node.value, ast.Name) and node.value.id in logging_names:
            start, end = source.span(node)
            edits.append(Edit(start, end, FORMATTER_STAND_IN.encode()))
    return edits


SCOPES = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda, ast.ClassDef)


def scope_of(node: ast.AST, parents: dict[ast.AST, ast.AST]) -> ast.AST | None:
    """The innermost function, lambda or class holding ``node``, None at module level."""
    current = parents.get(node)
    while current is not None and not isinstance(current, SCOPES):
        current = parents.get(current)
    return current


def own_nodes(scope: ast.AST) -> list[ast.AST]:
    """Every node inside ``scope`` that no nested function, lambda or class holds."""
    found: list[ast.AST] = []
    pending = list(ast.iter_child_nodes(scope))
    while pending:
        node = pending.pop()
        found.append(node)
        if not isinstance(node, SCOPES):
            pending.extend(ast.iter_child_nodes(node))
    return found


def binds(scope: ast.AST, name: str) -> bool:
    """True where ``scope`` itself assigns, imports or takes ``name`` as an argument."""
    args = getattr(scope, "args", None)
    if args is not None:
        every = [*args.posonlyargs, *args.args, *args.kwonlyargs]
        every += [a for a in (args.vararg, args.kwarg) if a is not None]
        if any(a.arg == name for a in every):
            return True
    for node in own_nodes(scope):
        if isinstance(node, ast.Name) and node.id == name:
            if isinstance(node.ctx, ast.Store):
                return True
        if isinstance(node, (ast.Import, ast.ImportFrom)):
            if any(bound_name(node, a) == name for a in node.names):
                return True
    return False


def clock_findings(tree: ast.Module, members: dict[str, frozenset[str]]) -> list[str]:
    """Each use of a name bound to a ``BUBBLE_FILE`` stand-in that the stand-in does not answer."""
    typed = annotation_nodes(tree)
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    findings: list[str] = []
    for node in ast.walk(tree):
        if not isinstance(node, ast.ImportFrom) or node.module != BUBBLE_MODULE:
            continue
        for alias in node.names:
            held = alias.asname or alias.name
            if alias.name not in members:
                continue
            home = scope_of(node, parents)
            for one in ast.walk(tree if home is None else home):
                if not isinstance(one, ast.Name) or one.id != held:
                    continue
                if id(one) in typed:
                    continue
                outer = scope_of(one, parents)
                in_class = isinstance(outer, ast.ClassDef)
                while outer is not home and outer is not None:
                    if (in_class or not isinstance(outer, ast.ClassDef)) and binds(
                        outer, held
                    ):
                        break
                    in_class = False
                    outer = scope_of(outer, parents)
                if outer is not home:
                    continue
                parent = parents.get(one)
                if (
                    isinstance(parent, ast.Attribute)
                    and parent.attr in members[alias.name]
                ):
                    continue
                if isinstance(parent, ast.Call) and parent.func is one:
                    if "__call__" in members[alias.name]:
                        continue
                findings.append(f"line {one.lineno}: {held} as {alias.name} reads")
    return findings


def date_clock_findings(tree: ast.Module) -> list[str]:
    """Each ``BASE_CLOCK_READERS`` read of the stdlib ``date`` class, which no stand-in answers."""
    names = {
        alias.asname or alias.name
        for node in ast.walk(tree)
        if isinstance(node, ast.ImportFrom) and node.module == "datetime"
        for alias in node.names
        if not node.level and alias.name == "date"
    }
    return [
        f"line {node.lineno}: {node.value.id}.{node.attr} reads the wall clock"
        for node in ast.walk(tree)
        if isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id in names
        and node.attr in BASE_CLOCK_READERS
    ]


def apply_edits(data: bytes, edits: list[Edit]) -> bytes:
    """``data`` with ``edits`` applied; an edit inside a larger one is dropped."""
    kept: list[Edit] = []
    for edit in sorted(edits, key=lambda e: (e.start, -e.end)):
        if kept and edit.start < kept[-1].end:
            if edit.end <= kept[-1].end:
                continue
            raise CloneError("two edits overlap")
        kept.append(edit)
    out = bytearray(data)
    for edit in reversed(kept):
        out[edit.start : edit.end] = edit.text
    return bytes(out)


def referenced(tree: ast.Module) -> set[str]:
    """Every name ``tree`` reads or writes, and each entry of its ``__all__``."""
    names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
    for node in tree.body:
        targets = getattr(node, "targets", [])
        if any(isinstance(t, ast.Name) and t.id == "__all__" for t in targets):
            names.update(
                elt.value
                for elt in getattr(getattr(node, "value", None), "elts", [])
                if isinstance(elt, ast.Constant) and isinstance(elt.value, str)
            )
    return names


def bound_name(node: ImportNode, alias: ast.alias) -> str:
    """The name ``alias`` binds in its module."""
    if isinstance(node, ast.Import) and alias.asname is None:
        return alias.name.split(".")[0]
    return alias.asname or alias.name


def module_imports(tree: ast.Module) -> list[tuple[list[ast.stmt], ImportNode]]:
    """Each module-level import with the block that holds it, one ``if`` or ``try`` deep."""
    blocks: list[list[ast.stmt]] = [tree.body]
    for node in tree.body:
        if isinstance(node, ast.If):
            blocks += [node.body, node.orelse]
        elif isinstance(node, ast.Try):
            blocks += [node.body, node.orelse, node.finalbody]
            blocks += [handler.body for handler in node.handlers]
    return [
        (block, n)
        for block in blocks
        for n in block
        if isinstance(n, (ast.Import, ast.ImportFrom))
    ]


def alias_edit(source: Source, alias: ast.alias) -> Edit:
    """Remove one name from a ``from ... import`` that keeps others."""
    start, end = source.span(alias)
    line_start = source.starts[alias.lineno]
    line_end = source.line_end(alias.lineno)
    data = source.data
    if not data[line_start:start].strip() and data[end:line_end].strip() == b",":
        return Edit(line_start, line_end, b"")
    following = re.match(rb"[ \t]*,[ \t]*", data[end:line_end])
    if following:
        return Edit(start, end + following.end(), b"")
    leading = re.search(rb",[ \t]*$", data[line_start:start])
    if leading is None:
        raise CloneError(f"line {alias.lineno}: a name the command cannot drop")
    return Edit(line_start + leading.start(), end, b"")


def orphan_edits(live: ast.Module, source: Source) -> list[Edit]:
    """Drop each imported name Live reads that the copy no longer reads."""
    orphans = referenced(live) - referenced(source.tree)
    edits: list[Edit] = []
    emptied: dict[int, int] = {}
    for block, node in module_imports(source.tree):
        drop = [a for a in node.names if bound_name(node, a) in orphans]
        if not drop:
            continue
        if len(drop) < len(node.names):
            edits += [alias_edit(source, alias) for alias in drop]
            continue
        emptied[id(block)] = emptied.get(id(block), 0) + 1
        if emptied[id(block)] == len(block):
            raise CloneError(
                f"line {node.lineno}: dropping an import empties its block"
            )
        end = source.line_end(node.end_lineno or node.lineno)
        edits.append(Edit(source.starts[node.lineno], end, b""))
    return edits


def bubble_edit(source: Source, names: list[str]) -> Edit:
    """Insert the import of ``names`` from ``BUBBLE_MODULE`` after the leading imports."""
    defs = [
        min([n.lineno, *[d.lineno for d in n.decorator_list]])
        for n in source.tree.body
        if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef))
    ]
    first_def = min(defs, default=len(source.starts))
    leading = [
        n
        for n in source.tree.body
        if isinstance(n, (ast.Import, ast.ImportFrom)) and n.lineno < first_def
    ]
    if not leading:
        raise CloneError("no import to place the bubble import after")
    last = max(leading, key=lambda n: n.end_lineno or n.lineno)
    at = source.line_end(last.end_lineno or last.lineno)
    return Edit(at, at, f"from {BUBBLE_MODULE} import {', '.join(names)}\n".encode())


def import_targets(node: ast.AST, copy_package: str, label: str) -> list[str]:
    """The dotted names one import statement in a copied file can bind."""
    if isinstance(node, ast.Import):
        return [alias.name for alias in node.names]
    if not isinstance(node, ast.ImportFrom):
        return []
    base = node.module or ""
    if node.level:
        parts = copy_package.split(".")
        parts = parts[: len(parts) - (node.level - 1)]
        if len(parts) < len(CLONE_PACKAGE.split(".")):
            raise CloneError(
                f"{label} line {node.lineno}: a relative import leaves the copy"
            )
        base = ".".join(parts) + (f".{node.module}" if node.module else "")
    return [base, *[f"{base}.{alias.name}" for alias in node.names]]


def copied_imports(tree: ast.Module, copy_package: str, label: str) -> set[str]:
    """The Live modules, and their packages, that the copy of one module imports."""
    targets: set[str] = set()
    for node in ast.walk(tree):
        for target in import_targets(node, copy_package, label):
            if target == BUBBLE_MODULE or not target.startswith("src"):
                continue
            if target != CLONE_PACKAGE and not target.startswith(CLONE_PACKAGE + "."):
                raise CloneError(f"{label}: imports {target}, outside the copy")
            parts = ["src", *target.split(".")[3:]]
            for size in range(1, len(parts) + 1):
                if module_file(".".join(parts[:size])) is not None:
                    targets.add(".".join(parts[:size]))
    return targets


def annotation_nodes(tree: ast.Module) -> set[int]:
    """The ``id`` of every node inside a type annotation of ``tree``."""
    roots: list[ast.expr | None] = []
    for node in ast.walk(tree):
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            args = node.args
            every = [
                *args.posonlyargs,
                *args.args,
                *args.kwonlyargs,
                args.vararg,
                args.kwarg,
            ]
            roots += [a.annotation for a in every if a is not None] + [node.returns]
        elif isinstance(node, ast.AnnAssign):
            roots.append(node.annotation)
    return {id(n) for root in roots if root is not None for n in ast.walk(root)}


def guard_findings(tree: ast.Module, name: str) -> list[str]:
    """Each place the copy of ``name`` still names an outward library or the real home folder."""
    typed = annotation_nodes(tree)
    bound: dict[str, str] = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            for alias in node.names:
                full = alias.name if alias.asname else alias.name.split(".")[0]
                bound[bound_name(node, alias)] = full
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            for alias in node.names:
                bound[alias.asname or alias.name] = f"{node.module}.{alias.name}"
    parents = {c: p for p in ast.walk(tree) for c in ast.iter_child_nodes(p)}
    findings: list[str] = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Call) and home_text(node, name):
            findings.append(f"{name} line {node.lineno}: {chain_of(node.func)}")
        if not isinstance(node, ast.Name) or node.id not in bound or id(node) in typed:
            continue
        chain, current = bound[node.id], parents.get(node)
        while isinstance(current, ast.Attribute):
            chain += "." + current.attr
            current = parents.get(current)
        guarded = any(chain == r or chain.startswith(r + ".") for r in GUARDED_ROOTS)
        allowed = any(chain == a or chain.startswith(a + ".") for a in ALLOWED_CHAINS)
        if guarded and not allowed:
            findings.append(f"{name} line {node.lineno}: {chain}")
    return findings


@dataclass(frozen=True)
class Copied:
    """One copied module: its ``path`` in the copy, its ``data``, its ``imports`` and if it is ``modified``."""

    path: Path
    data: bytes
    imports: set[str]
    modified: bool


def generate(name: str, members: dict[str, frozenset[str]]) -> Copied:
    """The copy of Live module ``name``, as ``REFUSALS``, ``RUN_STAMPED``, the clock ``members`` and the home and import rules write it."""
    live_path = module_file(name)
    if live_path is None:
        raise CloneError(f"{name}: no Live file")
    data, crlf = read_live(live_path)
    label = live_path.relative_to(REPO_ROOT).as_posix()
    live = Source.parse(data, label)
    package = name if live_path.name == "__init__.py" else name.rsplit(".", 1)[0]
    refusals = refusal_edits(live, name)
    homes = home_edits(live, name)
    stamps = stamp_edits(live, name)
    clocks = clock_import_edits(live, name)
    formatters = formatter_edits(live)
    edits = import_edits(live, package.count(".")) + homes + refusals + stamps
    first = Source.parse(apply_edits(data, edits + clocks + formatters), label)
    final = Source.parse(apply_edits(first.data, orphan_edits(live.tree, first)), label)
    names = (
        (["SimulatorRefusal"] if refusals else [])
        + (["simulator_home"] if homes else [])
        + ([FORMATTER_STAND_IN] if formatters else [])
        + ([RUN_STAMP_STAND_IN] if name in RUN_WRITERS else [])
        + ([RUN_SEEN_STAND_IN] if name in RUN_READERS else [])
    )
    if names:
        final = Source.parse(
            apply_edits(final.data, [bubble_edit(final, names)]), label
        )
    findings = guard_findings(final.tree, name)
    findings += [f"{name} {one}" for one in clock_findings(final.tree, members)]
    findings += [f"{name} {one}" for one in date_clock_findings(final.tree)]
    if findings:
        raise CloneError("the copy still reaches outside:\n  " + "\n  ".join(findings))
    imports = copied_imports(final.tree, CLONE_PACKAGE + package[len("src") :], label)
    out = final.data.replace(b"\n", b"\r\n") if crlf else final.data
    return Copied(
        CLONE_ROOT / live_path.relative_to(SRC_ROOT),
        out,
        imports,
        bool(names or clocks),
    )


def build() -> tuple[dict[Path, bytes], list[str]]:
    """Every copied file's bytes, walked from ``ROOT_PACKAGE`` and each of ``ENTRY_MODULES``, and the modified modules."""
    files: dict[Path, bytes] = {}
    modified: list[str] = []
    seen: set[str] = set()
    members = stand_in_members()
    missing_stand_ins = sorted(set(CLOCK_STAND_INS.values()) - set(members))
    if missing_stand_ins:
        raise CloneError(f"{BUBBLE_FILE.name} binds no {missing_stand_ins}")
    queue = [ROOT_PACKAGE, *ENTRY_MODULES]
    while queue:
        name = queue.pop()
        if name in seen:
            continue
        seen.add(name)
        copied = generate(name, members)
        files[copied.path] = copied.data
        if copied.modified:
            modified.append(name)
        queue.extend(sorted(copied.imports - seen))
    missing = sorted((set(REFUSALS) | set(RUN_WRITERS) | set(RUN_READERS)) - seen)
    if missing:
        raise CloneError(
            f"REFUSALS, RUN_WRITERS or RUN_READERS name modules the copy does not hold: {missing}"
        )
    return files, sorted(modified)


def stale_files(files: dict[Path, bytes]) -> list[Path]:
    """Python files under ``CLONE_ROOT`` the build no longer writes."""
    held = {p for p in CLONE_ROOT.rglob("*.py") if "__pycache__" not in p.parts}
    return sorted(held - set(files) - OWN_FILES)


def main(argv: list[str] | None = None) -> int:
    """Write the copy, or with ``--check`` name each file that differs and exit 1."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="report, write nothing")
    args = parser.parse_args(argv)
    try:
        files, modified = build()
    except CloneError as exc:
        print(f"simulator_clone: refused: {exc}", file=sys.stderr)
        return 2
    differ = [
        p for p, d in sorted(files.items()) if not p.is_file() or p.read_bytes() != d
    ]
    extra = stale_files(files)
    summary = f"{len(files)} files, {len(modified)} modified"
    if args.check:
        for path in differ + extra:
            print(f"stale: {path.relative_to(REPO_ROOT).as_posix()}")
        print(f"simulator_clone: {summary}, {len(differ) + len(extra)} stale")
        return 1 if differ or extra else 0
    for path in differ:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(files[path])
    for path in extra:
        path.unlink()
    print(f"simulator_clone: {summary}; wrote {len(differ)}, removed {len(extra)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
