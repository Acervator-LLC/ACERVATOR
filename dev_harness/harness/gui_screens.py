"""Every screen unit of both builds, rendered offscreen and read for empty background.

`screen_units` reads, from the source, the files each unit's build loads in each
variant, and `units_holding` names the units and variants that load one file.
`emit_screen` builds one unit in a child process and prints what `qt_reading` and
`PAGE_READ_JS` read off it. `screen_reading` runs that child and keeps its reading
in the temp folder under the digest of every file the build read.
"""

from __future__ import annotations

import ast
import hashlib
import importlib
import importlib.metadata
import importlib.util
import inspect
import json
import os
import platform
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import webbrowser
from functools import lru_cache
from pathlib import Path
from typing import Any

from dev_harness.harness.report import REPO_ROOT, Finding

SCREEN_TOOL = "gui-screens"

SCREEN_RULE = "GUI008"

HEADER_UNIT = "header_row"

TAB_PREFIX = "tab:"

SCREEN_PREFIX = "screen:"

FIXTURE_PREFIX = "fixture:"

VARIANTS: tuple[str, ...] = ("qt", "react")

_PY_TREE = "src/gui"

_WEB_TREE = "src/gui/web"

#: The registry whose loaders import every screen; its own imports are not followed.
_REGISTRY = "src/gui/variant_surface.py"

#: The window module that hosts every tab; its own imports are not followed.
_WINDOW = "src/gui/main_window.py"

_TAB_TREE = "src/gui/main_tabs/"

_REGISTER_CALL = "register"

_WINDOW_BUILD = "_setup_ui"

_BUILD_PREFIX = "_build_"

_TAB_SUFFIX = "_tab"

#: The modules the header row is built from, per variant.
_HEADER_ROOTS: dict[str, tuple[str, ...]] = {
    "qt": ("src/gui/main_tabs/header_strip.py",),
    "react": (
        "src/gui/main_tabs/header_strip_surface.py",
        "src/gui/react_history_panel.py",
    ),
}

#: The fixture screens, each rendered in the one variant its file is written for.
SCREEN_FIXTURES: dict[str, str] = {
    "harness_fixtures/gui_archetype/known_good_sibling_void.py": "qt",
    "harness_fixtures/gui_archetype/known_bad_sibling_void.py": "qt",
    "harness_fixtures/gui_archetype/near_miss_sibling_void.py": "qt",
    "harness_fixtures/gui_archetype/known_good_title_band.py": "qt",
    "harness_fixtures/gui_archetype/known_bad_title_band.py": "qt",
    "harness_fixtures/gui_archetype/near_miss_title_band.py": "qt",
    "harness_fixtures/gui_archetype/known_good_sibling_void.js": "react",
    "harness_fixtures/gui_archetype/known_bad_sibling_void.js": "react",
    "harness_fixtures/gui_archetype/near_miss_sibling_void.js": "react",
    "harness_fixtures/gui_archetype/known_good_title_band.js": "react",
    "harness_fixtures/gui_archetype/known_bad_title_band.js": "react",
    "harness_fixtures/gui_archetype/near_miss_title_band.js": "react",
}

#: The function a Python fixture screen defines, returning its top widget.
_FIXTURE_BUILD = "build"

#: The element a page fixture draws into.
_FIXTURE_ROOT_ID = "acervator-fixture-screen-root"

#: The environment variable `src/core/log_paths.py` reads for its log root.
_LOG_ROOT_ENV = "ACERVATOR_CRASH_LOG_ROOT"

#: The Chromium flag that sends every page request to a closed loopback port.
_PAGE_PROXY_FLAG = "--proxy-server=http://127.0.0.1:9"

_READINGS_DIR = "acervator_screen_readings"

#: How long one child build may run.
_CHILD_TIMEOUT_S = 600

#: How long one page reading may take.
_PAGE_TIMEOUT_MS = 20000

#: How often, and how many times, a page is asked whether it has finished drawing.
_PAGE_POLL_S = 0.1
_PAGE_POLLS = 150
_PAGE_STEADY_POLLS = 3

#: The least number of siblings that make a row the rule reads.
_ROW_FLOOR = 2

#: How many sibling names a finding quotes before it counts the rest.
_NAMES_QUOTED = 6

#: How many characters of a widget or element name a reading keeps.
_NAME_CHARS = 32

#: The characters of a child's error output a failed build quotes.
_STDERR_TAIL = 400

#: The element read each window, as one JSON string; `rows` and `bands` are what GUI008 grades.
PAGE_READ_JS = """(function () {
  "use strict";
  var REPLACED = { IMG: 1, CANVAS: 1, SVG: 1, VIDEO: 1, IFRAME: 1, INPUT: 1,
    BUTTON: 1, SELECT: 1, TEXTAREA: 1, PROGRESS: 1, METER: 1 };
  var CONTROLS = { BUTTON: 1, INPUT: 1, SELECT: 1, TEXTAREA: 1, OPTION: 1 };
  function px(value) { var n = parseFloat(value); return isNaN(n) ? 0 : n; }
  function boxOf(node) { return node.getBoundingClientRect(); }
  function styled(node) { return window.getComputedStyle(node); }
  function hidden(style) {
    return style.display === "none" || style.visibility === "hidden" ||
      style.visibility === "collapse";
  }
  function shown(node) {
    for (var walk = node; walk && walk.nodeType === 1; walk = walk.parentElement) {
      if (hidden(styled(walk))) { return false; }
    }
    return true;
  }
  function sized(node) { var r = boxOf(node); return r.width > 0 && r.height > 0; }
  function inFlow(node) {
    var place = styled(node).position;
    return place !== "absolute" && place !== "fixed";
  }
  function clear(colour) {
    return !colour || colour === "transparent" || /rgba\\([^)]*,\\s*0\\)$/.test(colour);
  }
  function paints(node) {
    var style = styled(node);
    if (hidden(style) || !sized(node)) { return false; }
    if (REPLACED[node.tagName.toUpperCase()]) { return true; }
    if (style.backgroundImage && style.backgroundImage !== "none") { return true; }
    if (!clear(style.backgroundColor)) { return true; }
    var edge = px(style.borderTopWidth) + px(style.borderRightWidth) +
      px(style.borderBottomWidth) + px(style.borderLeftWidth);
    if (edge > 0 && !clear(style.borderTopColor)) { return true; }
    for (var at = 0; at < node.childNodes.length; at++) {
      var child = node.childNodes[at];
      if (child.nodeType === 3 && child.nodeValue.trim() !== "") { return true; }
      if (child.nodeType === 1 && paints(child)) { return true; }
    }
    return false;
  }
  function inControl(node) {
    for (var walk = node; walk && walk.nodeType === 1; walk = walk.parentElement) {
      if (CONTROLS[walk.tagName.toUpperCase()] || walk.getAttribute("role") === "button") {
        return true;
      }
    }
    return false;
  }
  function named(node) {
    var tag = node.tagName.toLowerCase();
    var mark = node.getAttribute("data-part") || node.getAttribute("data-slot") ||
      node.getAttribute("aria-label") || node.id || "";
    if (!mark) { mark = (node.textContent || "").replace(/\\s+/g, " ").trim(); }
    mark = mark.slice(0, %(name_chars)d);
    return mark ? tag + "[" + mark + "]" : tag;
  }
  function lines(kids) {
    var held = kids.map(function (node) {
      var r = boxOf(node);
      return { node: node, left: r.left, right: r.right, top: r.top, bottom: r.bottom };
    });
    held.sort(function (a, b) { return a.top - b.top || a.left - b.left; });
    var out = [];
    held.forEach(function (one) {
      var line = out.length ? out[out.length - 1] : null;
      if (line && one.top < line.bottom - 0.5) {
        line.items.push(one);
        line.bottom = Math.max(line.bottom, one.bottom);
      } else {
        out.push({ items: [one], bottom: one.bottom });
      }
    });
    return out;
  }
  function readRow(node, style, rows) {
    var kids = [];
    for (var k = 0; k < node.children.length; k++) {
      var kid = node.children[k];
      if (inFlow(kid) && paints(kid)) { kids.push(kid); }
    }
    if (kids.length < %(floor)d) { return; }
    var box = boxOf(node);
    var left = box.left + px(style.borderLeftWidth) + px(style.paddingLeft);
    var right = box.right - px(style.borderRightWidth) - px(style.paddingRight);
    var declared = px(style.columnGap);
    lines(kids).forEach(function (line) {
      if (line.items.length < %(floor)d) { return; }
      var items = line.items.slice().sort(function (a, b) { return a.left - b.left; });
      var gap = 0;
      for (var s = 1; s < items.length; s++) {
        gap += Math.max(0, items[s].left - items[s - 1].right - declared);
      }
      rows.push({
        row: named(node),
        slots: items.map(function (one) { return named(one.node); }),
        head_px: Math.round(Math.max(0, items[0].left - left)),
        gap_px: Math.round(gap),
        tail_px: Math.round(Math.max(0, right - items[items.length - 1].right)),
        gap_declared_px: Math.round(declared)
      });
    });
  }
  function readBand(node, style, bands) {
    var legend = null;
    var first = null;
    for (var c = 0; c < node.children.length; c++) {
      var child = node.children[c];
      if (hidden(styled(child)) || !sized(child)) { continue; }
      if (child.tagName.toUpperCase() === "LEGEND" && legend === null) {
        legend = child;
        continue;
      }
      if (!inFlow(child) || !paints(child)) { continue; }
      var top = boxOf(child).top;
      if (first === null || top < first) { first = top; }
    }
    if (legend === null || first === null) { return; }
    var spreads = style.display.indexOf("flex") >= 0 || style.display.indexOf("grid") >= 0;
    var spacing = spreads ? px(style.rowGap) : 0;
    bands.push({
      title: (legend.textContent || "").replace(/\\s+/g, " ").trim().slice(0, %(name_chars)d),
      band_px: Math.max(0, Math.round(first - boxOf(legend).bottom - spacing)),
      spacing_px: Math.round(spacing)
    });
  }
  var rows = [];
  var bands = [];
  var nodes = document.body ? document.body.getElementsByTagName("*") : [];
  var drawn = 0;
  for (var at = 0; at < nodes.length; at++) {
    var node = nodes[at];
    var style = styled(node);
    if (hidden(style) || !sized(node) || !shown(node)) { continue; }
    drawn += 1;
    var flexRow = (style.display === "flex" || style.display === "inline-flex") &&
      style.flexDirection.indexOf("row") === 0;
    var grid = style.display === "grid" || style.display === "inline-grid";
    if ((flexRow || grid) && !inControl(node)) { readRow(node, style, rows); }
    if (node.tagName.toUpperCase() === "FIELDSET") { readBand(node, style, bands); }
  }
  return JSON.stringify({ rows: rows, bands: bands, drawn: drawn, elements: nodes.length });
})()""" % {
    "floor": _ROW_FLOOR,
    "name_chars": _NAME_CHARS,
}

#: Asked of a page until its element count holds steady.
_PAGE_STATE_JS = (
    "JSON.stringify([document.readyState, document.getElementsByTagName('*').length])"
)


@lru_cache(maxsize=None)
def _source_files(root_text: str) -> tuple[frozenset[str], frozenset[str]]:
    """The `.py` files under `_PY_TREE` and the files under `_WEB_TREE` in `root_text`."""
    root = Path(root_text)
    python = frozenset(
        path.relative_to(root).as_posix()
        for path in (root / _PY_TREE).rglob("*.py")
        if "__pycache__" not in path.parts
    )
    pages = frozenset(
        path.relative_to(root).as_posix()
        for path in (root / _WEB_TREE).rglob("*")
        if path.is_file()
    )
    return python, pages


@lru_cache(maxsize=None)
def _parsed(path_text: str) -> ast.Module:
    """The parse tree of the file at `path_text`, empty when it does not parse."""
    try:
        return ast.parse(
            Path(path_text).read_text(encoding="utf-8"), filename=path_text
        )
    except (OSError, SyntaxError, ValueError):
        return ast.Module(body=[], type_ignores=[])


def _module_rel(dotted: str, python: frozenset[str]) -> str | None:
    """The repo-relative file `dotted` names among `python`, a module or a package."""
    base = dotted.replace(".", "/")
    for candidate in (base + ".py", base + "/__init__.py"):
        if candidate in python:
            return candidate
    return None


def _type_checking(node: ast.If) -> bool:
    """True for an `if TYPE_CHECKING:` block, whose imports never run."""
    test = node.test
    if isinstance(test, ast.Name):
        return test.id == "TYPE_CHECKING"
    return isinstance(test, ast.Attribute) and test.attr == "TYPE_CHECKING"


def _import_statements(tree: ast.AST) -> list[ast.Import | ast.ImportFrom]:
    """Every import statement in `tree` at any depth, outside `TYPE_CHECKING` blocks."""
    found: list[ast.Import | ast.ImportFrom] = []
    stack: list[ast.AST] = [tree]
    while stack:
        node = stack.pop()
        for child in ast.iter_child_nodes(node):
            if isinstance(child, ast.If) and _type_checking(child):
                stack.extend(child.orelse)
                continue
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                found.append(child)
            stack.append(child)
    return found


def _from_target(rel: str, node: ast.ImportFrom) -> str | None:
    """The dotted module a `from` import in the file `rel` names, or None above the root."""
    if not node.level:
        return node.module or ""
    package = rel[:-3].split("/")[:-1]
    keep = len(package) - (node.level - 1)
    if keep <= 0:
        return None
    base = ".".join(package[:keep])
    return base + ("." + node.module if node.module else "")


def _joined_modules(tree: ast.AST, python: frozenset[str]) -> set[str]:
    """The modules `tree` names by joining a `src.gui` prefix literal to a string constant."""
    prefixes: set[str] = set()
    pieces: set[str] = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            pieces.add(node.value)
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left = node.left
            if isinstance(left, ast.Constant) and isinstance(left.value, str):
                if left.value.startswith("src.gui") and left.value.endswith("."):
                    prefixes.add(left.value)
    found: set[str] = set()
    for prefix in prefixes:
        for piece in pieces:
            hit = _module_rel(prefix + piece, python)
            if hit:
                found.add(hit)
    return found


@lru_cache(maxsize=None)
def _imported(root: Path, rel: str, python: frozenset[str]) -> frozenset[str]:
    """The files under `_PY_TREE` that the file `rel` imports, joined names included."""
    tree = _parsed(str(root / rel))
    found: set[str] = set()
    for node in _import_statements(tree):
        if isinstance(node, ast.Import):
            found.update(
                hit
                for hit in (_module_rel(alias.name, python) for alias in node.names)
                if hit
            )
            continue
        dotted = _from_target(rel, node)
        if dotted is None:
            continue
        hit = _module_rel(dotted, python)
        if hit:
            found.add(hit)
        found.update(
            sub
            for sub in (
                _module_rel(f"{dotted}.{alias.name}", python) for alias in node.names
            )
            if sub
        )
    return frozenset(found | _joined_modules(tree, python))


def _packages(rel: str, python: frozenset[str]) -> set[str]:
    """The package `__init__.py` files Python runs before it runs `rel`."""
    parts = rel.split("/")[:-1]
    return {
        candidate
        for candidate in (
            "/".join(parts[:at]) + "/__init__.py" for at in range(2, len(parts) + 1)
        )
        if candidate in python
    }


@lru_cache(maxsize=None)
def _named_pages(root: Path, rel: str, pages: frozenset[str]) -> frozenset[str]:
    """The files under `_WEB_TREE` a string constant in the file `rel` names whole."""
    return frozenset(
        f"{_WEB_TREE}/{node.value}"
        for node in ast.walk(_parsed(str(root / rel)))
        if isinstance(node, ast.Constant)
        and isinstance(node.value, str)
        and f"{_WEB_TREE}/{node.value}" in pages
    )


def _load_set(
    root: Path, roots: tuple[str, ...], assets: tuple[str, ...] = ()
) -> frozenset[str]:
    """Every file the build of `roots` loads: their imports at any depth, and the pages they name."""
    python, pages = _source_files(str(root))
    seen: set[str] = set()
    queue = [rel for rel in roots if rel in python]
    while queue:
        rel = queue.pop()
        if rel in seen:
            continue
        seen.add(rel)
        seen |= _packages(rel, python)
        if rel in (_REGISTRY, _WINDOW):
            continue
        queue.extend(_imported(root, rel, python) - seen)
    files = set(seen)
    for rel in seen:
        files |= _named_pages(root, rel, pages)
    files |= {
        f"{_WEB_TREE}/{name}" for name in assets if f"{_WEB_TREE}/{name}" in pages
    }
    return frozenset(files)


def _registered(
    root: Path,
) -> tuple[dict[str, str], dict[str, tuple[str | None, str | None]]]:
    """The screen titles `_REGISTRY` declares, and each screen's Qt and React root module."""
    python, _pages = _source_files(str(root))
    tree = _parsed(str(root / _REGISTRY))
    titles: dict[str, str] = {}
    loaders: dict[str, str | None] = {}
    for node in tree.body:
        if isinstance(node, ast.Assign) and isinstance(node.value, ast.Constant):
            for target in node.targets:
                if isinstance(target, ast.Name) and isinstance(node.value.value, str):
                    titles[target.id] = node.value.value
        if isinstance(node, ast.FunctionDef):
            loaders[node.name] = next(
                (
                    _module_rel(_from_target(_REGISTRY, sub) or "", python)
                    for sub in ast.walk(node)
                    if isinstance(sub, ast.ImportFrom) and sub.level
                ),
                None,
            )
    roots: dict[str, tuple[str | None, str | None]] = {}
    for node in tree.body:
        call = node.value if isinstance(node, ast.Expr) else None
        if (
            not isinstance(call, ast.Call)
            or getattr(call.func, "id", "") != _REGISTER_CALL
        ):
            continue
        names = [arg.id for arg in call.args if isinstance(arg, ast.Name)]
        if len(names) == len(VARIANTS) + 1:
            roots[names[0]] = (loaders.get(names[1]), loaders.get(names[2]))
    return titles, roots


def _tab_builders(root: Path) -> list[tuple[str, str, str]]:
    """Each tab builder `_WINDOW_BUILD` calls: its method, the module defining it and its class."""
    python, _pages = _source_files(str(root))
    methods: list[str] = []
    for node in ast.walk(_parsed(str(root / _WINDOW))):
        if isinstance(node, ast.FunctionDef) and node.name == _WINDOW_BUILD:
            methods.extend(
                sub.attr
                for sub in ast.walk(node)
                if isinstance(sub, ast.Attribute)
                and isinstance(sub.value, ast.Name)
                and sub.value.id == "self"
                and sub.attr.startswith(_BUILD_PREFIX)
                and sub.attr.endswith(_TAB_SUFFIX)
            )
    builders: list[tuple[str, str, str]] = []
    for method in dict.fromkeys(methods):
        for rel in sorted(one for one in python if one.startswith(_TAB_TREE)):
            for node in _parsed(str(root / rel)).body:
                if isinstance(node, ast.ClassDef) and any(
                    isinstance(item, ast.FunctionDef) and item.name == method
                    for item in node.body
                ):
                    builders.append((method, rel, node.name))
    return builders


def _named_screens(root: Path, rel: str, titles: dict[str, str]) -> frozenset[str]:
    """The screen constants the file `rel` imports from `_REGISTRY`."""
    return frozenset(
        alias.name
        for node in ast.walk(_parsed(str(root / rel)))
        if isinstance(node, ast.ImportFrom)
        and (node.module or "").endswith("variant_surface")
        for alias in node.names
        if alias.name in titles
    )


def _header_assets() -> tuple[str, ...]:
    """The page files `gui_archetype` loads into the header row's page."""
    from dev_harness.harness import gui_archetype

    return tuple(gui_archetype._HEADER_ROW_ASSETS)


@lru_cache(maxsize=None)
def screen_units(root_text: str) -> dict[str, dict[str, frozenset[str]]]:
    """Every screen unit in `root_text`, with the files its build loads per variant."""
    root = Path(root_text)
    titles, roots = _registered(root)
    units: dict[str, dict[str, frozenset[str]]] = {}
    claimed: set[str] = set()
    for method, rel, _class_name in _tab_builders(root):
        named = _named_screens(root, rel, titles)
        claimed |= named
        units[TAB_PREFIX + method] = {
            variant: _load_set(
                root,
                (rel, *(r for r in (roots[c][at] for c in named if c in roots) if r)),
            )
            for at, variant in enumerate(VARIANTS)
        }
    for const in sorted(set(roots) - claimed):
        units[SCREEN_PREFIX + const] = {
            variant: _load_set(root, tuple(r for r in (roots[const][at],) if r))
            for at, variant in enumerate(VARIANTS)
        }
    units[HEADER_UNIT] = {
        "qt": _load_set(root, _HEADER_ROOTS["qt"]),
        "react": _load_set(root, _HEADER_ROOTS["react"], _header_assets()),
    }
    for rel, variant in SCREEN_FIXTURES.items():
        units[FIXTURE_PREFIX + rel] = {variant: frozenset({rel})}
    return units


def units_holding(relative: str, root: Path = REPO_ROOT) -> list[tuple[str, str]]:
    """Each unit and variant whose build loads the repo-relative file `relative`."""
    return [
        (unit, variant)
        for unit, sides in sorted(screen_units(str(root)).items())
        for variant in VARIANTS
        if relative in sides.get(variant, frozenset())
    ]


def screen_files(root: Path = REPO_ROOT) -> frozenset[str]:
    """Every file under `_PY_TREE` and `_WEB_TREE` that some unit's build loads."""
    held: set[str] = set()
    for unit, sides in screen_units(str(root)).items():
        if unit.startswith(FIXTURE_PREFIX):
            continue
        for files in sides.values():
            held |= files
    python, pages = _source_files(str(root))
    return frozenset(held & (python | pages))


def unit_title(unit: str) -> str:
    """The name a finding gives `unit`."""
    if unit.startswith(TAB_PREFIX):
        return f"the tab {unit[len(TAB_PREFIX):]} builds"
    if unit.startswith(SCREEN_PREFIX):
        return f"the screen {unit[len(SCREEN_PREFIX):]}"
    if unit.startswith(FIXTURE_PREFIX):
        return f"the fixture screen {Path(unit[len(FIXTURE_PREFIX):]).name}"
    return "the header row"


class _NullStub(str):
    """An empty `str` that answers every call a screen makes on a collaborator the render has none of.

    `_NullStub` reads as 0 in arithmetic and comparison, as an empty `str` in text and JSON, and as empty in iteration.
    """

    def __new__(cls) -> "_NullStub":
        return super().__new__(cls, "")

    def __getattr__(self, name: str) -> "_NullStub":
        if name.startswith("__") and name.endswith("__"):
            raise AttributeError(name)
        return _NullStub()

    def __call__(self, *_args: object, **_kwargs: object) -> "_NullStub":
        return _NullStub()

    def __iter__(self) -> Any:
        return iter(())

    def __int__(self) -> int:
        return 0

    def __index__(self) -> int:
        return 0

    def __float__(self) -> float:
        return 0.0

    def __round__(self, _digits: object = None) -> int:
        return 0

    def __abs__(self) -> int:
        return 0

    def __neg__(self) -> int:
        return 0

    def __contains__(self, _item: object) -> bool:
        return False

    def __getitem__(self, _key: object) -> "_NullStub":
        return _NullStub()

    def __lt__(self, _other: object) -> bool:
        return False

    def __le__(self, _other: object) -> bool:
        return False

    def __gt__(self, _other: object) -> bool:
        return False

    def __ge__(self, _other: object) -> bool:
        return False

    def __add__(self, other: object) -> Any:
        return str.__add__(self, other) if isinstance(other, str) else other

    def __radd__(self, other: object) -> Any:
        return other

    def __sub__(self, other: object) -> Any:
        return 0 - other if isinstance(other, (int, float)) else 0

    def __rsub__(self, other: object) -> Any:
        return other

    def __mul__(self, _other: object) -> Any:
        return 0

    def __rmul__(self, _other: object) -> Any:
        return 0

    def __truediv__(self, _other: object) -> float:
        return 0.0

    def __rtruediv__(self, _other: object) -> float:
        return 0.0

    def __floordiv__(self, _other: object) -> int:
        return 0

    def __format__(self, spec: str) -> str:
        try:
            return format("", spec)
        except ValueError:
            return format(0, spec)

    def __hash__(self) -> int:
        return 0

    def __eq__(self, other: object) -> bool:
        return isinstance(other, str) and str.__eq__(self, other)


class _EmptySettings:
    """The settings store a screen reads; every key answers its default."""

    def get(self, _key: str, default: object = None) -> object:
        return default

    def set(self, _key: str, _value: object) -> None:
        return None


def _counted(calls: dict[str, int], name: str, refuse: bool) -> Any:
    """A stand-in for `name` that counts each call in `calls`, raising `OSError` when `refuse`."""

    def stand_in(*_args: object, **_kwargs: object) -> bool:
        calls[name] = calls.get(name, 0) + 1
        if refuse:
            raise OSError(f"{name} is refused while a screen is measured")
        return False

    return stand_in


def _guard_process(opened: set[str]) -> dict[str, int]:
    """Replace every socket, browser, sound and file-handler call with a counter, and record opened files."""
    calls: dict[str, int] = {}

    def audit(event: str, args: tuple) -> None:
        if event == "open" and args and isinstance(args[0], (str, bytes)):
            opened.add(os.fsdecode(args[0]))

    sys.addaudithook(audit)
    socket.socket.connect = _counted(calls, "socket.connect", True)  # type: ignore[method-assign]
    socket.socket.connect_ex = _counted(calls, "socket.connect_ex", True)  # type: ignore[method-assign]
    socket.create_connection = _counted(calls, "socket.create_connection", True)  # type: ignore[assignment]
    socket.getaddrinfo = _counted(calls, "socket.getaddrinfo", True)  # type: ignore[assignment]
    for name in ("open", "open_new", "open_new_tab"):
        setattr(webbrowser, name, _counted(calls, f"webbrowser.{name}", False))
    if hasattr(os, "startfile"):
        os.startfile = _counted(calls, "os.startfile", False)
    if importlib.util.find_spec("winsound") is not None:
        winsound = importlib.import_module("winsound")
        for name in ("PlaySound", "MessageBeep", "Beep"):
            setattr(winsound, name, _counted(calls, f"winsound.{name}", False))
    return calls


def _guard_qt(calls: dict[str, int], pages: bool) -> None:
    """Replace Qt's URL, beep and sound calls with counters, and send every Qt request to a closed port."""
    from PySide6.QtGui import QDesktopServices
    from PySide6.QtNetwork import QNetworkProxy
    from PySide6.QtWidgets import QApplication

    QDesktopServices.openUrl = _counted(calls, "QDesktopServices.openUrl", False)
    QApplication.beep = _counted(calls, "QApplication.beep", False)
    try:
        media = importlib.import_module("PySide6.QtMultimedia")
    except ImportError:
        media = None
    if media is not None:
        media.QSoundEffect.play = _counted(calls, "QSoundEffect.play", False)
        media.QMediaPlayer.play = _counted(calls, "QMediaPlayer.play", False)
    QNetworkProxy.setApplicationProxy(
        QNetworkProxy(QNetworkProxy.ProxyType.HttpProxy, "127.0.0.1", 9)
    )
    if pages:
        _guard_pages(calls)


def _guard_pages(calls: dict[str, int]) -> None:
    """Block every page request that is not the page's own inline content, counting each."""
    from PySide6.QtWebEngineCore import (
        QWebEngineProfile,
        QWebEngineUrlRequestInfo,
        QWebEngineUrlRequestInterceptor,
    )

    class _Interceptor(QWebEngineUrlRequestInterceptor):
        """Blocks each request whose scheme is not `data`, `about`, `qrc` or `file`."""

        def interceptRequest(self, info: QWebEngineUrlRequestInfo) -> None:
            if info.requestUrl().scheme() not in ("data", "about", "qrc", "file", ""):
                calls["page request"] = calls.get("page request", 0) + 1
                info.block(True)

    held = _Interceptor()
    QWebEngineProfile.defaultProfile().setUrlRequestInterceptor(held)
    calls.setdefault("page request", 0)
    globals()["_PAGE_INTERCEPTOR"] = held


def _paint_theme(app: Any) -> None:
    """Paint the stored-default theme on `app` the way `main.py, in main` does."""
    from src.gui.theme_engine import (
        DEFAULT_THEME_NAME,
        THEME_ACCENT,
        ThemeManager,
        stored_accent,
        stored_theme,
    )

    ThemeManager().apply_theme(
        stored_theme(DEFAULT_THEME_NAME), app, stored_accent(THEME_ACCENT)
    )


def _tab_host(mixin: type) -> Any:
    """A main window built from `mixin` alone, with a tab book and every other collaborator stubbed."""
    from PySide6.QtWidgets import QMainWindow, QTabWidget

    class _TabHost(mixin, QMainWindow):  # type: ignore[valid-type, misc]
        """The window one tab builder runs on."""

        def __init__(self) -> None:
            QMainWindow.__init__(self)
            self._main_tabs = QTabWidget()
            self._settings = _EmptySettings()
            self.setAccessibleName("Screen geometry window")
            self.setAccessibleDescription(
                "One tab built offscreen so its rows can be read."
            )

        def __getattr__(self, name: str) -> object:
            if name.startswith("__") and name.endswith("__"):
                raise AttributeError(name)
            return _NullStub()

    return _TabHost()


def _construct(cls: type) -> Any:
    """An instance of `cls`, each required positional and keyword-only argument a `_NullStub`."""
    try:
        return cls()
    except TypeError:
        required = [
            one
            for one in inspect.signature(cls).parameters.values()
            if one.default is inspect.Parameter.empty
        ]
        positional = [
            _NullStub()
            for one in required
            if one.kind
            in (
                inspect.Parameter.POSITIONAL_ONLY,
                inspect.Parameter.POSITIONAL_OR_KEYWORD,
            )
        ]
        named = {
            one.name: _NullStub()
            for one in required
            if one.kind is inspect.Parameter.KEYWORD_ONLY
        }
        return cls(*positional, **named)


def _twin_size(title: str, fallback: tuple[int, int]) -> tuple[int, int] | None:
    """The size the Qt build of the screen `title` opens at, or None when it cannot be built."""
    registry = importlib.import_module(_REGISTRY[:-3].replace("/", "."))
    try:
        twin = _construct(registry.surface_class(title, VARIANTS[0]))
    except Exception:
        return None
    size = _natural_size(twin, fallback)
    twin.close()
    twin.deleteLater()
    return size


def _natural_size(widget: Any, fallback: tuple[int, int]) -> tuple[int, int]:
    """The size `widget` opens at: its own resize, else its size hint, else `fallback`."""
    from PySide6.QtCore import Qt

    if not widget.testAttribute(Qt.WidgetAttribute.WA_Resized):
        hint = widget.sizeHint().expandedTo(widget.minimumSizeHint())
        if hint.width() > 0 and hint.height() > 0:
            widget.resize(hint)
    if widget.width() <= 0 or widget.height() <= 0:
        widget.resize(*fallback)
    return widget.width(), widget.height()


def _fixture_page(rel: str, tree: Path) -> Any:
    """A web view drawing the page fixture `rel` through `window.acervatorFixtureScreen.draw`."""
    from PySide6.QtWebEngineWidgets import QWebEngineView

    source = (tree / rel).read_text(encoding="utf-8")
    page = (
        '<!DOCTYPE html><html><head><meta charset="utf-8"><style>'
        "*{margin:0;padding:0;box-sizing:border-box}html,body{height:100%}"
        "</style></head><body>"
        f'<div id="{_FIXTURE_ROOT_ID}"></div>'
        "<script>" + source + "</script><script>window.acervatorFixtureScreen.draw("
        f'document.getElementById("{_FIXTURE_ROOT_ID}"));'
        "</script></body></html>"
    )
    view = QWebEngineView()
    view.setAccessibleName("Fixture screen page")
    view.setHtml(page)
    return view


def _fixture_widget(rel: str, tree: Path) -> Any:
    """The widget the Python fixture `rel` returns from its `_FIXTURE_BUILD` function."""
    spec = importlib.util.spec_from_file_location(
        "acervator_fixture_screen", tree / rel
    )
    if spec is None or spec.loader is None:
        raise RuntimeError(f"{rel} cannot be loaded as a module")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return getattr(module, _FIXTURE_BUILD)()


def _build_unit(
    unit: str, variant: str, tree: Path, windows: tuple[tuple[int, int], ...]
) -> tuple[Any, tuple[tuple[int, int], ...]]:
    """The top widget of `unit` in `variant`, and the window sizes it is read at."""
    if unit.startswith(FIXTURE_PREFIX):
        rel = unit[len(FIXTURE_PREFIX) :]
        if variant == "react":
            return _fixture_page(rel, tree), windows
        return _fixture_widget(rel, tree), windows
    if unit == HEADER_UNIT:
        from dev_harness.harness import gui_archetype

        width, height = windows[0]
        if variant == "react":
            return gui_archetype._header_row_page(width, height)[1], windows
        return gui_archetype._header_row_host()[1], windows
    if unit.startswith(TAB_PREFIX):
        method = unit[len(TAB_PREFIX) :]
        for name, rel, class_name in _tab_builders(tree):
            if name == method:
                module = importlib.import_module(rel[:-3].replace("/", "."))
                host = _tab_host(getattr(module, class_name))
                getattr(host, method)()
                host.setCentralWidget(host._main_tabs)
                return host, windows
        raise RuntimeError(f"no tab builder named {method}")
    registry = importlib.import_module(_REGISTRY[:-3].replace("/", "."))
    titles, _roots = _registered(tree)
    title = titles[unit[len(SCREEN_PREFIX) :]]
    widget = _construct(registry.surface_class(title, variant))
    twin = _twin_size(title, windows[0]) if variant != VARIANTS[0] else None
    if twin is not None:
        widget.resize(*twin)
        return widget, (twin,)
    return widget, (_natural_size(widget, windows[0]),)


def unit_roots(unit: str, variant: str, root: Path = REPO_ROOT) -> frozenset[str]:
    """The modules the build of `unit` in `variant` starts from, repo-relative."""
    if unit.startswith(FIXTURE_PREFIX):
        return frozenset({unit[len(FIXTURE_PREFIX) :]})
    if unit == HEADER_UNIT:
        return frozenset(_HEADER_ROOTS[variant])
    titles, roots = _registered(root)
    at = VARIANTS.index(variant)
    if unit.startswith(SCREEN_PREFIX):
        held = roots.get(unit[len(SCREEN_PREFIX) :], (None, None))[at]
        return frozenset({held} if held else ())
    found: set[str] = set()
    for method, rel, _class_name in _tab_builders(root):
        if TAB_PREFIX + method == unit:
            found.add(rel)
            found.update(
                held
                for held in (
                    roots[c][at]
                    for c in _named_screens(root, rel, titles)
                    if c in roots
                )
                if held
            )
    return frozenset(found)


def _qt_name(widget: Any) -> str:
    """A short name for `widget`: its object name, accessible name, text or class."""
    if widget is None:
        return "window"
    text = widget.objectName() or widget.accessibleName()
    if not text and callable(getattr(widget, "text", None)):
        text = str(widget.text())
    if not text and callable(getattr(widget, "title", None)):
        text = str(widget.title())
    text = " ".join(str(text).split())[:_NAME_CHARS]
    return f"{type(widget).__name__}[{text}]" if text else type(widget).__name__


def _qt_paints(widget: Any) -> bool:
    """False for a bare widget, frame or label that draws nothing, so its width reads as empty."""
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QFrame, QLabel, QWidget

    if type(widget) is QLabel:
        return bool(widget.text()) or not widget.pixmap().isNull()
    if type(widget) not in (QWidget, QFrame):
        return True
    if any(
        child.isVisible()
        for child in widget.findChildren(
            QWidget, options=Qt.FindChildOption.FindDirectChildrenOnly
        )
    ):
        return True
    if isinstance(widget, QFrame) and widget.frameShape() != QFrame.Shape.NoFrame:
        return True
    return bool(widget.autoFillBackground() or widget.styleSheet())


def _layout_paints(layout: Any) -> bool:
    """True when `layout` holds, at any depth, a visible widget that draws."""
    for at in range(layout.count()):
        item = layout.itemAt(at)
        widget = item.widget()
        if widget is not None and widget.isVisible() and _qt_paints(widget):
            return True
        inner = item.layout()
        if inner is not None and _layout_paints(inner):
            return True
    return False


def _item_slot(item: Any) -> dict | None:
    """The drawn extent of one layout item, or None for a spacer, a hidden or an empty item."""
    widget = item.widget()
    if widget is not None:
        if not widget.isVisible() or not _qt_paints(widget):
            return None
        rect = widget.geometry()
        name = _qt_name(widget)
    else:
        inner = item.layout()
        if inner is None or not _layout_paints(inner):
            return None
        rect = inner.geometry()
        name = type(inner).__name__
    if rect.width() <= 0 or rect.height() <= 0:
        return None
    return {"name": name, "x": rect.x(), "y": rect.y(), "w": rect.width()}


def _declared_gap(layout: Any, value: int, vertical: bool) -> int:
    """The spacing `layout` declares, else the style's layout spacing for its widget."""
    from PySide6.QtWidgets import QApplication, QStyle

    if value >= 0:
        return value
    widget = layout.parentWidget()
    style = widget.style() if widget is not None else QApplication.style()
    metric = (
        QStyle.PixelMetric.PM_LayoutVerticalSpacing
        if vertical
        else QStyle.PixelMetric.PM_LayoutHorizontalSpacing
    )
    return max(0, style.pixelMetric(metric, None, widget))


def _grid_lines(grid: Any) -> list[list[Any]]:
    """The items of each row of `grid` that span one row, top row first."""
    lines: dict[int, list[Any]] = {}
    for at in range(grid.count()):
        row, _column, row_span, _column_span = grid.getItemPosition(at)
        if row_span == 1:
            lines.setdefault(row, []).append(grid.itemAt(at))
    return [lines[row] for row in sorted(lines)]


def _row_of(layout: Any, slots: list[dict], gap: int) -> dict:
    """The empty width one laid-out row carries at its head, between its slots and at its tail."""
    box = layout.contentsRect()
    ordered = sorted(slots, key=lambda one: one["x"])
    between = sum(
        max(0, after["x"] - (before["x"] + before["w"]) - gap)
        for before, after in zip(ordered, ordered[1:])
    )
    return {
        "row": f"{_qt_name(layout.parentWidget())}/{type(layout).__name__}",
        "slots": [one["name"] for one in ordered],
        "head_px": max(0, ordered[0]["x"] - box.x()),
        "gap_px": between,
        "tail_px": max(
            0, box.x() + box.width() - (ordered[-1]["x"] + ordered[-1]["w"])
        ),
        "gap_declared_px": gap,
    }


def _layout_rows(top: Any) -> list[dict]:
    """Each horizontal box layout and grid row under `top` with `_ROW_FLOOR` or more drawn slots."""
    from PySide6.QtWidgets import QBoxLayout, QGridLayout

    rows: list[dict] = []
    stack = [top]
    across = (QBoxLayout.Direction.LeftToRight, QBoxLayout.Direction.RightToLeft)
    while stack:
        layout = stack.pop()
        stack.extend(
            inner
            for inner in (layout.itemAt(at).layout() for at in range(layout.count()))
            if inner is not None
        )
        if isinstance(layout, QBoxLayout) and layout.direction() in across:
            lines = [[layout.itemAt(at) for at in range(layout.count())]]
            gap = _declared_gap(layout, layout.spacing(), False)
        elif isinstance(layout, QGridLayout):
            lines = _grid_lines(layout)
            gap = _declared_gap(layout, layout.horizontalSpacing(), False)
        else:
            continue
        for items in lines:
            slots = [slot for slot in (_item_slot(item) for item in items) if slot]
            if len(slots) >= _ROW_FLOOR:
                rows.append(_row_of(layout, slots, gap))
    return rows


def _group_option(box: Any) -> Any:
    """The style option `QGroupBox` paints `box` with, as its own `initStyleOption` fills it."""
    from PySide6.QtWidgets import QStyle, QStyleOptionFrame, QStyleOptionGroupBox

    option = QStyleOptionGroupBox()
    try:
        box.initStyleOption(option)
        return option
    except (AttributeError, TypeError):
        option.initFrom(box)
    option.text = box.title()
    option.lineWidth = 1
    option.textAlignment = box.alignment()
    option.subControls = (
        QStyle.SubControl.SC_GroupBoxFrame | QStyle.SubControl.SC_GroupBoxLabel
    )
    if box.isCheckable():
        option.subControls |= QStyle.SubControl.SC_GroupBoxCheckBox
    if box.isFlat():
        option.features |= QStyleOptionFrame.FrameFeature.Flat
    return option


def _title_band(box: Any) -> dict | None:
    """The empty height between `box`'s title and its first drawn row, past its layout's spacing."""
    from PySide6.QtWidgets import QGridLayout, QStyle

    layout = box.layout()
    if layout is None:
        return None
    tops = [
        slot["y"]
        for slot in (_item_slot(layout.itemAt(at)) for at in range(layout.count()))
        if slot
    ]
    if not tops:
        return None
    label = box.style().subControlRect(
        QStyle.ComplexControl.CC_GroupBox,
        _group_option(box),
        QStyle.SubControl.SC_GroupBoxLabel,
        box,
    )
    declared = (
        layout.verticalSpacing()
        if isinstance(layout, QGridLayout)
        else layout.spacing()
    )
    spacing = _declared_gap(layout, declared, True)
    return {
        "title": " ".join(box.title().split())[:_NAME_CHARS],
        "band_px": max(0, min(tops) - (label.y() + label.height()) - spacing),
        "spacing_px": spacing,
    }


def qt_reading(shown: Any) -> dict:
    """Every row and every titled group `shown` and its visible widgets draw, as GUI008 reads them."""
    from PySide6.QtWidgets import QGroupBox, QWidget

    rows: list[dict] = []
    bands: list[dict] = []
    drawn = 0
    for widget in [shown, *shown.findChildren(QWidget)]:
        if not widget.isVisible():
            continue
        drawn += 1
        layout = widget.layout()
        if layout is not None:
            rows.extend(_layout_rows(layout))
        if isinstance(widget, QGroupBox) and widget.title():
            band = _title_band(widget)
            if band is not None:
                bands.append(band)
    return {"rows": rows, "bands": bands, "drawn": drawn}


def _run_page(view: Any, app: Any, script: str) -> object:
    """Run `script` on `view`'s page and return what its last expression answers."""
    from PySide6.QtCore import QEventLoop, QTimer

    loop = QEventLoop()
    held: dict[str, object] = {}

    def answered(value: object) -> None:
        held["value"] = value
        loop.quit()

    view.page().runJavaScript(script, 0, answered)
    QTimer.singleShot(_PAGE_TIMEOUT_MS, loop.quit)
    loop.exec()
    app.processEvents()
    return held.get("value")


def _settle_page(view: Any, app: Any) -> None:
    """Wait until `view`'s page has loaded and its element count holds steady."""
    last = None
    steady = 0
    for _ in range(_PAGE_POLLS):
        app.processEvents()
        time.sleep(_PAGE_POLL_S)
        state = _run_page(view, app, _PAGE_STATE_JS)
        now = json.loads(state) if isinstance(state, str) else None
        if now and now[0] == "complete" and now == last:
            steady += 1
            if steady >= _PAGE_STEADY_POLLS:
                return
        else:
            steady = 0
        last = now


def _page_readings(shown: Any, app: Any) -> list[dict]:
    """What `PAGE_READ_JS` reads off each visible web view in `shown`, `shown` itself included."""
    if importlib.util.find_spec("PySide6.QtWebEngineWidgets") is None:
        return []
    from PySide6.QtWebEngineWidgets import QWebEngineView

    views = shown.findChildren(QWebEngineView)
    if isinstance(shown, QWebEngineView):
        views.insert(0, shown)
    readings: list[dict] = []
    for view in views:
        if not view.isVisible():
            continue
        _settle_page(view, app)
        read = _run_page(view, app, PAGE_READ_JS)
        reading = json.loads(read) if isinstance(read, str) and read else None
        if not reading or not reading.get("drawn"):
            raise RuntimeError(
                f"{_qt_name(view)} drew nothing, so its page gave no reading"
            )
        readings.append(reading)
    return readings


def _window_reading(shown: Any, app: Any) -> dict:
    """The Qt and page readings of `shown` at its present size, merged."""
    qt = qt_reading(shown)
    pages = _page_readings(shown, app)
    if qt["drawn"] <= 1 and not pages:
        raise RuntimeError(f"{_qt_name(shown)} drew no widget, so it gave no reading")
    rows = [dict(row, surface="qt") for row in qt["rows"]]
    bands = [dict(band, surface="qt") for band in qt["bands"]]
    for page in pages:
        rows.extend(dict(row, surface="page") for row in page.get("rows", []))
        bands.extend(dict(band, surface="page") for band in page.get("bands", []))
    return {
        "w": shown.width(),
        "h": shown.height(),
        "rows": rows,
        "bands": bands,
        "widgets": qt["drawn"],
        "page_elements": sum(int(page.get("drawn", 0)) for page in pages),
    }


def _tree_reads(tree: Path, opened: set[str]) -> list[str]:
    """Every file under `tree` the build imported or opened, repo-relative."""
    paths = {getattr(module, "__file__", None) for module in list(sys.modules.values())}
    paths |= set(opened)
    reads: set[str] = set()
    base = tree.resolve()
    for path in paths:
        if not path:
            continue
        try:
            rel = Path(path).resolve().relative_to(base).as_posix()
        except (OSError, ValueError):
            continue
        if "__pycache__" not in rel and (base / rel).is_file():
            reads.add(rel)
    return sorted(reads)


def _read_unit(
    unit: str,
    variant: str,
    tree: Path,
    windows: tuple[tuple[int, int], ...],
    calls: dict,
) -> dict:
    """Build `unit` in `variant` and read it at each window it is read at."""
    if variant == "react" and importlib.util.find_spec("PySide6.QtWebEngineWidgets"):
        importlib.import_module("PySide6.QtWebEngineWidgets")
    from PySide6.QtWidgets import QApplication

    app = QApplication.instance() or QApplication([])
    _guard_qt(calls, variant == "react")
    _paint_theme(app)
    shown, sizes = _build_unit(unit, variant, tree, windows)
    readings = []
    for width, height in sizes:
        shown.resize(width, height)
        shown.show()
        app.processEvents()
        readings.append(_window_reading(shown, app))
    shown.close()
    app.processEvents()
    return {"windows": readings}


def emit_screen(
    unit: str, variant: str, tree: Path, windows: tuple[tuple[int, int], ...]
) -> int:
    """Print one unit's reading in one variant as JSON on stdout; a build that raises prints why."""
    opened: set[str] = set()
    calls = _guard_process(opened)
    try:
        reading = _read_unit(unit, variant, tree, windows, calls)
    except Exception as exc:
        reading = {"windows": [], "error": f"{type(exc).__name__}: {exc}"}
    reading["unit"] = unit
    reading["variant"] = variant
    reading["left_process"] = dict(calls)
    reading["reads"] = _tree_reads(tree, opened)
    print(json.dumps(reading), flush=True)
    return 0


def rule_digest() -> str:
    """The digest of this module and `gui_archetype`, the code every reading was taken with."""
    here = Path(__file__).resolve().parent
    held = hashlib.sha256()
    for name in ("gui_screens.py", "gui_archetype.py"):
        held.update((here / name).read_bytes())
    return held.hexdigest()


def _runtime() -> str:
    """The interpreter, Qt binding and platform a reading depends on beside the tree."""
    try:
        binding = importlib.metadata.version("PySide6")
    except importlib.metadata.PackageNotFoundError:
        binding = "absent"
    return f"{sys.version}|PySide6 {binding}|{platform.platform()}"


def _digest(path: Path) -> str:
    """The sha256 of the file at `path`, empty when it cannot be read."""
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return ""


def _store(unit: str, variant: str, windows: tuple[tuple[int, int], ...]) -> Path:
    """Where the reading of `unit` in `variant` at `windows` is kept."""
    key = hashlib.sha256(f"{unit}|{variant}|{windows}".encode()).hexdigest()[:32]
    return Path(tempfile.gettempdir()) / _READINGS_DIR / f"{key}.json"


def _kept(store: Path, root: Path, rule: str) -> dict | None:
    """The kept reading at `store` while every file its build read still has the digest it had."""
    try:
        held = json.loads(store.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if held.get("rule") != rule or held.get("runtime") != _runtime():
        return None
    reads = held.get("reads") or {}
    if not reads or any(_digest(root / rel) != digest for rel, digest in reads.items()):
        return None
    reading = held.get("reading")
    return reading if isinstance(reading, dict) else None


def _keep(store: Path, root: Path, rule: str, reading: dict) -> None:
    """Write `reading` to `store` with the digest of every file its build read, in one replace."""
    store.parent.mkdir(parents=True, exist_ok=True)
    held = {
        "rule": rule,
        "runtime": _runtime(),
        "reads": {rel: _digest(root / rel) for rel in reading.get("reads", [])},
        "reading": reading,
    }
    fresh = store.with_name(f"{store.stem}.{os.getpid()}.tmp")
    fresh.write_text(json.dumps(held), encoding="utf-8")
    os.replace(fresh, store)


def _child_reading(unit: str, variant: str, root: Path) -> dict:
    """Run `emit_screen` for `unit` in a child with a scratch home and return what it printed."""
    scratch = Path(tempfile.mkdtemp(prefix="acervator_screen_home_"))
    env = dict(os.environ)
    for name in (
        "HOME",
        "USERPROFILE",
        "LOCALAPPDATA",
        "APPDATA",
        "MPLCONFIGDIR",
        _LOG_ROOT_ENV,
    ):
        env[name] = str(scratch)
    env["QT_QPA_PLATFORM"] = "offscreen"
    env["ACERVATOR_VARIANT"] = variant
    env["PYTHONPATH"] = str(root)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env["QTWEBENGINE_CHROMIUM_FLAGS"] = _PAGE_PROXY_FLAG
    command = [
        sys.executable,
        "-m",
        "dev_harness.harness.gui_archetype",
        "--emit-screen",
        unit,
        "--variant",
        variant,
        "--tree",
        str(root),
    ]
    try:
        proc = subprocess.run(
            command,
            capture_output=True,
            text=True,
            cwd=str(REPO_ROOT),
            env=env,
            timeout=_CHILD_TIMEOUT_S,
        )
    finally:
        shutil.rmtree(scratch, ignore_errors=True)
    lines = (proc.stdout or "").strip().splitlines()
    if not lines:
        raise RuntimeError(
            f"{unit}/{variant} printed nothing, exit {proc.returncode}: "
            f"{(proc.stderr or '')[-_STDERR_TAIL:]}"
        )
    return json.loads(lines[-1])


def screen_reading(
    unit: str,
    variant: str,
    windows: tuple[tuple[int, int], ...],
    rule: str,
    root: Path = REPO_ROOT,
) -> dict:
    """The reading of `unit` in `variant`: the kept one while its reads are unchanged, else a fresh build."""
    store = _store(unit, variant, windows)
    kept = _kept(store, root, rule)
    if kept is not None:
        return kept
    reading = _child_reading(unit, variant, root)
    if not reading.get("error"):
        _keep(store, root, rule, reading)
    return reading


def _finding(target: Path, message: str) -> Finding:
    """One GUI008 finding from the render, at high."""
    return Finding(
        tool=SCREEN_TOOL,
        severity="high",
        file=str(target),
        line=0,
        rule_id=SCREEN_RULE,
        message=message,
    )


def _named(slots: list[str]) -> str:
    """The sibling names a finding quotes, the rest counted."""
    shown = ", ".join(slots[:_NAMES_QUOTED])
    more = len(slots) - _NAMES_QUOTED
    return f"{shown} and {more} more" if more > 0 else shown


def screen_findings(
    target: Path, unit: str, variant: str, reading: dict
) -> list[Finding]:
    """A GUI008 finding for each empty band under a title and each row void `reading` holds."""
    findings: list[Finding] = []
    for window in reading.get("windows", []):
        where = f"{unit_title(unit)}, {variant} build, at {window['w']}x{window['h']}"
        for band in window.get("bands", []):
            empty = int(band.get("band_px", 0))
            if empty > 0:
                findings.append(
                    _finding(
                        target,
                        f"{where}: the group titled {band['title']!r} draws {empty} px of "
                        f"empty background under its title, past its "
                        f"{band['spacing_px']} px spacing. Move its first row up under "
                        f"the title.",
                    )
                )
        for row in window.get("rows", []):
            for edge, told in (
                ("head_px", "before its first sibling"),
                ("gap_px", "between its siblings"),
                ("tail_px", "after its last sibling"),
            ):
                empty = int(row.get(edge, 0))
                if empty > 0:
                    findings.append(
                        _finding(
                            target,
                            f"{where}: the row {row['row']} of {_named(row['slots'])} "
                            f"draws {empty} px of empty background {told}. Share that "
                            f"width across the siblings that draw.",
                        )
                    )
    return findings


def falsification(report_findings: int) -> str:
    """What would prove a `SCREEN_TOOL` reading wrong."""
    return (
        f"(d5) the {SCREEN_TOOL} reading is wrong if: a screen file is loaded by a "
        f"build only through a path `screen_units` does not follow -- an import "
        f"through {_REGISTRY} or {_WINDOW}, a module name built in code other than "
        f"a src.gui prefix joined to a string constant, or a page file named other "
        f"than by a whole string constant; a row or title draws empty background "
        f"inside a slot's own box, such as a wide label with short text or a button "
        f"wider than its label, which GUI008 does not read; a page, tab or stack "
        f"page hidden when the screen opens, a dialog a press opens, or a row a "
        f"form layout lays out, none of which is read; a window other than the "
        f"tab windows or a dialog's own size changes the rows; a screen built "
        f"with an empty stub for each argument draws less than it draws with "
        f"real data, or one that cannot be built that way hides a fault from a "
        f"file another screen also loads, whose verdict keeps that other reading "
        f"and lists the failure at info; or a kept reading outlived a change "
        f"outside the files its build read, such as a font; "
        f"{report_findings} finding(s) rest on it."
    )
