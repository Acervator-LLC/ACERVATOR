"""Write the butterfly charts of ``PAGES_DIRNAME`` and its contents page from pydeps and the script name reading.

``python_edges`` runs pydeps on ``SRC_DIRNAME`` and on each outside file that imports it.
``script_edges`` reads the global names each script defines and uses, and each page that loads a script.
``write_pages`` writes one page per folder, the scripts page and the contents page, the same bytes on every run.
"""

from __future__ import annotations

import argparse
import ast
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from collections.abc import Iterable, Iterator
from pathlib import Path

from tools import simulator_clone

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC_DIRNAME = "src"
COPY_TOOL = Path(simulator_clone.__file__).resolve().relative_to(REPO_ROOT).as_posix()
COPY_DIR = simulator_clone.CLONE_ROOT.relative_to(REPO_ROOT).as_posix()
COPY_OWN = frozenset(
    path.relative_to(REPO_ROOT).as_posix() for path in simulator_clone.OWN_FILES
)
COPY_LINE = (
    f"`{COPY_TOOL}` writes every other module in this folder and below it as a copy"
    f" of the Live module at the same place under `{SRC_DIRNAME}/`."
    " Live's chart of that module stands for it."
)
COPY_RULE = "In the Simulator's copy, only the files the copy owns have a chart."
WEB_PARTS = ("src", "gui", "web")
SHELL_PARTS = ("desktop", "renderer")
SHELL_PAGE = "desktop/renderer/index.html"
SHELL_MANIFEST = "desktop/renderer/module_manifest.js"
MANUAL_PARTS = ("docs", "manual")
PAGES_DIRNAME = "18-program-structure"
CONTENTS_NAME = "18-program-structure.md"
CONTENTS_TITLE = "Program Structure Maps"
SCRIPTS_PAGE = "scripts.md"
COMMAND = "python -m tools.butterfly_charts"
# Below TOC_LEVELS in tools/build_product_manual.py, so no contents row names a module.
CHART_HEADING = "###"
SKIPPED_DIRS = frozenset(
    {
        ".git",
        ".venv",
        "__pycache__",
        "artifacts",
        "build",
        "dist",
        "harness_fixtures",
        "node_modules",
    }
)
SRC_IMPORT = re.compile(r"^\s*(?:from|import)\s+src\b", re.MULTILINE)
SCRIPT_TAG = re.compile(r"<script\s+src=\"([^\"]+\.js)\"")
MANIFEST_ENTRY = re.compile(r"^\s*\"([^\"]+\.js)\",?\s*$", re.MULTILINE)
GLOBAL_DEFINE = re.compile(
    r"\b(?:global|window|self|globalThis)\.([A-Za-z_$][\w$]*)\s*=(?!=)"
)
UMD_DEFINE = re.compile(
    r"\(\s*\w+\s*=\s*\w+\s*\|\|\s*self\s*\)\.([A-Za-z_$][\w$]*)\s*="
)
UMD_HEAD_CHARS = 4000
BLOCK_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)
LINE_COMMENT = re.compile(r"(^|[^:\\])//[^\n]*")
WORD = re.compile(r"[A-Za-z_$][\w$]*")
NODE_ID = re.compile(r"[^A-Za-z0-9]")
WEB_PREFIX = "/".join(WEB_PARTS) + "/"
IMPORT_LINE = re.compile(r"^\s*(?:import|export)\b|\brequire\(", re.MULTILINE)
MANUAL_COMMAND = re.compile(r"python -m (src(?:\.\w+)+)")
DEPLOY_PARTS = ("deploy",)
SHELL_IMPORT = re.compile(r"from (src(?:\.\w+)+) import")
JELLY_READING = "jelly 0.13.0, run over these scripts on 2026-11-30, read 0 of them."
SECOND_READING = (
    "A second reading on 2026-11-30 parsed each script with espree 11.2.0 and kept only names"
    " written as identifiers. It found the same 285 names and 190 of the 223 arrows. Each of the"
    " other 33 starts from a script that holds the name in a string and reads the global object"
    " through that string."
)
PLANTED_CALL = (
    "A call planted in a copy of `src/gui/web/system_status_tab.js`, reading `window.acervatorTokens`,"
    " which `src/gui/web/design_tokens.js` defines, drew one more arrow, between those two scripts."
    " The arrow left when the call was removed."
)


class UnreadImporterError(RuntimeError):
    """Raised when pydeps reads no import edge into ``SRC_DIRNAME`` from an outside file that imports it."""


def pydeps_version() -> str:
    """Return the version line ``pydeps --version`` prints."""
    done = subprocess.run(
        [sys.executable, "-m", "pydeps", "--version"],
        capture_output=True,
        text=True,
        check=True,
    )
    return done.stdout.strip()


def _run_pydeps(root: Path, target: str, only: list[str]) -> dict:
    """Return the pydeps json for ``target``; a relative node ``path`` joins the folder of a file ``target``, else becomes None."""
    with tempfile.TemporaryDirectory() as held:
        out = Path(held) / "deps.json"
        subprocess.run(
            [
                sys.executable,
                "-m",
                "pydeps",
                target,
                "--show-deps",
                "--no-output",
                "--no-config",
                "--max-bacon",
                "0",
                "--only",
                *only,
                "--deps-output",
                str(out),
            ],
            cwd=root,
            capture_output=True,
            text=True,
            check=True,
        )
        deps = json.loads(out.read_text(encoding="utf-8"))
    script = root / target
    folder = script.resolve().parent if script.is_file() else None
    for item in deps.values():
        recorded = item.get("path")
        if recorded and not Path(recorded).is_absolute():
            item["path"] = str(folder / recorded) if folder else None
    return deps


def _outside_files(root: Path) -> Iterator[Path]:
    """Yield every .py file outside ``SRC_DIRNAME`` and ``SKIPPED_DIRS`` whose text imports it."""
    for here, children, names in os.walk(root):
        rel = Path(here).relative_to(root)
        if rel.parts[:1] == (SRC_DIRNAME,):
            children[:] = []
            continue
        children[:] = sorted(c for c in children if c not in SKIPPED_DIRS)
        for name in sorted(names):
            path = Path(here) / name
            if name.endswith(".py") and SRC_IMPORT.search(
                path.read_text(encoding="utf-8", errors="replace")
            ):
                yield path


def _relative(root: Path, path: str | None) -> str | None:
    """Return ``path`` relative to ``root`` with forward slashes, or None outside ``root``."""
    if not path:
        return None
    try:
        return Path(path).resolve().relative_to(root).as_posix()
    except ValueError:
        return None


def _node_file(root: Path, name: str, item: dict) -> str | None:
    """Return the file of the pydeps node ``name``: its recorded ``path``, else the module file its dotted name names."""
    recorded = _relative(root, item.get("path"))
    if recorded:
        return recorded
    base = root.joinpath(*name.split("."))
    for candidate in (base.with_suffix(".py"), base / "__init__.py"):
        if candidate.is_file():
            return candidate.relative_to(root).as_posix()
    return None


def _file_edges(root: Path, deps: dict) -> set[tuple[str, str]]:
    """Return each (importer, imported) file pair inside ``root`` that a pydeps json holds."""
    files = {name: _node_file(root, name, item) for name, item in deps.items()}
    pairs = set()
    for name, item in deps.items():
        source = files.get(name)
        for imported in item.get("imports") or []:
            target = files.get(imported)
            if source and target and source != target:
                pairs.add((source, target))
    return pairs


def python_edges(root: Path) -> tuple[set[str], set[tuple[str, str]]]:
    """Return every module file under ``SRC_DIRNAME`` and each pydeps import edge into or out of one.

    An outside file adds its own edges into ``SRC_DIRNAME`` and nothing else, and one that adds none raises ``UnreadImporterError``.
    """
    deps = _run_pydeps(root, SRC_DIRNAME, [SRC_DIRNAME])
    modules = {
        path
        for path in (_node_file(root, name, item) for name, item in deps.items())
        if path
    }
    edges = _file_edges(root, deps)
    for outside in _outside_files(root):
        rel = outside.relative_to(root).as_posix()
        names = [
            rel,
            outside.name,
            ".".join(Path(rel).with_suffix("").parts),
            "__main__",
        ]
        found = _run_pydeps(root, rel, [SRC_DIRNAME, *names])
        for name in names:
            if name in found and not found[name].get("path"):
                found[name]["path"] = str(outside)
        kept = {
            (source, target)
            for source, target in _file_edges(root, found)
            if source == rel and target in modules
        }
        if not kept:
            raise UnreadImporterError(
                f"{rel} imports {SRC_DIRNAME}, and pydeps read no arrow from it"
                f" into {SRC_DIRNAME}/. No page was written."
            )
        edges |= kept
    return modules, edges


def copied(path: str) -> bool:
    """True when ``COPY_TOOL`` writes the module at ``path`` as a copy of a Live module."""
    return path.startswith(COPY_DIR + "/") and path not in COPY_OWN


def _drawn_here(rel: str) -> bool:
    """True when the manual-relative path ``rel`` is ``CONTENTS_NAME`` or a file under ``PAGES_DIRNAME``."""
    return rel == CONTENTS_NAME or rel.startswith(PAGES_DIRNAME + "/")


def entry_edges(root: Path, modules: set[str]) -> set[tuple[str, str]]:
    """Return each (runner, module) pair: a ``MANUAL_COMMAND`` in a manual file, or a ``SHELL_IMPORT`` in a deploy script.

    A file ``_drawn_here`` names is not read, so a command drawn once does not draw itself again.
    """
    pairs = set()
    manual = root.joinpath(*MANUAL_PARTS)
    docs = sorted(manual.rglob("*.md")) if manual.is_dir() else []
    for doc in docs:
        if _drawn_here(doc.relative_to(manual).as_posix()):
            continue
        for dotted in MANUAL_COMMAND.findall(doc.read_text(encoding="utf-8")):
            path = dotted.replace(".", "/") + ".py"
            if path in modules:
                pairs.add((f"python -m {dotted}", path))
    deploy = root.joinpath(*DEPLOY_PARTS)
    scripts = sorted(deploy.rglob("*.sh")) if deploy.is_dir() else []
    for script in scripts:
        for dotted in SHELL_IMPORT.findall(script.read_text(encoding="utf-8")):
            path = dotted.replace(".", "/") + ".py"
            if path in modules:
                pairs.add((script.relative_to(root).as_posix(), path))
    return pairs


def _strip_comments(text: str) -> str:
    """Return ``text`` without its block comments and line comments."""
    return LINE_COMMENT.sub(r"\1", BLOCK_COMMENT.sub(" ", text))


def _scripts(root: Path) -> list[Path]:
    """Return every script under ``WEB_PARTS`` and ``SHELL_PARTS``, sorted by path."""
    web = sorted(root.joinpath(*WEB_PARTS).rglob("*.js"))
    shell = sorted(root.joinpath(*SHELL_PARTS).glob("*.js"))
    return web + shell


def _load_edges(root: Path, by_name: dict[str, set[str]]) -> set[tuple[str, str]]:
    """Return each (loader, script) pair: ``SHELL_PAGE`` tags, ``SHELL_MANIFEST`` entries and Python literals."""
    loads = set()
    page = root / SHELL_PAGE
    if page.is_file():
        for src in SCRIPT_TAG.findall(page.read_text(encoding="utf-8")):
            tail = src.split("/gui/web/")[-1]
            loads |= {(SHELL_PAGE, rel) for rel in by_name.get(tail, ())}
    manifest = root / SHELL_MANIFEST
    if manifest.is_file():
        for name in MANIFEST_ENTRY.findall(manifest.read_text(encoding="utf-8")):
            loads |= {(SHELL_MANIFEST, rel) for rel in by_name.get(name, ())}
    for module in sorted(root.joinpath(SRC_DIRNAME).rglob("*.py")):
        tree = ast.parse(module.read_text(encoding="utf-8"), filename=str(module))
        literals = {
            node.value
            for node in ast.walk(tree)
            if isinstance(node, ast.Constant) and isinstance(node.value, str)
        }
        source = module.relative_to(root).as_posix()
        loads |= {(source, rel) for text in literals for rel in by_name.get(text, ())}
    return loads


def script_edges(
    root: Path,
) -> tuple[list[str], set[tuple[str, str]], set[tuple[str, str]], dict[str, str]]:
    """Return the scripts under ``WEB_PARTS``, the name edges, the ``_load_edges`` and each owned name.

    A name edge runs from a script to the one script that defines a global name its text holds.
    """
    texts: dict[str, str] = {}
    defined: dict[str, set[str]] = defaultdict(set)
    for path in _scripts(root):
        rel = path.relative_to(root).as_posix()
        raw = path.read_text(encoding="utf-8", errors="replace")
        texts[rel] = raw if "/vendor/" in rel else _strip_comments(raw)
        for name in GLOBAL_DEFINE.findall(texts[rel]):
            defined[name].add(rel)
        for name in UMD_DEFINE.findall(raw[:UMD_HEAD_CHARS]):
            defined[name].add(rel)
    owners = {name: min(where) for name, where in defined.items() if len(where) == 1}
    calls = set()
    for rel, text in texts.items():
        words = set(WORD.findall(text))
        calls |= {
            (rel, owner)
            for name, owner in owners.items()
            if owner != rel and name in words
        }
    web = sorted(rel for rel in texts if rel.startswith(WEB_PREFIX))
    by_name: dict[str, set[str]] = defaultdict(set)
    for rel in web:
        by_name[rel[len(WEB_PREFIX) :]].add(rel)
    return web, calls, _load_edges(root, by_name), owners


def _node(path: str) -> str:
    """Return the Mermaid node id of ``path``."""
    return "n_" + NODE_ID.sub("_", path)


def chart(
    subject: str,
    callers: Iterable[str],
    callees: Iterable[str],
    loaders: Iterable[str] = (),
    runners: Iterable[str] = (),
) -> str:
    """Return one Mermaid flowchart: ``runners``, ``loaders`` and ``callers`` into ``subject``, and ``subject`` into ``callees``."""
    lines = ["```mermaid", "flowchart LR", f'    {_node(subject)}["{subject}"]']
    for runner in sorted(set(runners)):
        lines.append(f'    {_node(runner)}["{runner}"] -->|runs| {_node(subject)}')
    for path in sorted(set(loaders)):
        lines.append(f'    {_node(path)}["{path}"] -->|loads| {_node(subject)}')
    for path in sorted(set(callers)):
        lines.append(f'    {_node(path)}["{path}"] --> {_node(subject)}')
    for path in sorted(set(callees)):
        lines.append(f'    {_node(subject)} --> {_node(path)}["{path}"]')
    lines.append("```")
    return "\n".join(lines)


def cycle_groups(nodes: Iterable[str], edges: set[tuple[str, str]]) -> list[list[str]]:
    """Return each group of two or more ``nodes`` that import each other round a loop, largest first."""
    graph: dict[str, list[str]] = defaultdict(list)
    for source, target in sorted(edges):
        graph[source].append(target)
    index: dict[str, int] = {}
    low: dict[str, int] = {}
    on_stack: set[str] = set()
    stack: list[str] = []
    groups: list[list[str]] = []
    for start in sorted(nodes):
        if start in index:
            continue
        index[start] = low[start] = len(index)
        stack.append(start)
        on_stack.add(start)
        work = [(start, iter(graph[start]))]
        while work:
            node, pending = work[-1]
            step = next(pending, None)
            if step is not None:
                if step not in index:
                    index[step] = low[step] = len(index)
                    stack.append(step)
                    on_stack.add(step)
                    work.append((step, iter(graph[step])))
                elif step in on_stack:
                    low[node] = min(low[node], index[step])
                continue
            work.pop()
            if work:
                parent = work[-1][0]
                low[parent] = min(low[parent], low[node])
            if low[node] == index[node]:
                group = []
                while True:
                    member = stack.pop()
                    on_stack.discard(member)
                    group.append(member)
                    if member == node:
                        break
                if len(group) > 1:
                    groups.append(sorted(group))
    return sorted(groups, key=lambda group: (-len(group), group))


def _folder_page(folder: str) -> str:
    """Return the page file name of ``folder``."""
    return folder.replace("/", "-") + ".md"


def _module_section(
    path: str, edges: set[tuple[str, str]], runs: set[tuple[str, str]]
) -> str:
    """Return the heading, the counts and the ``chart`` of the module at ``path``."""
    callers = sorted({source for source, target in edges if target == path})
    callees = sorted({target for source, target in edges if source == path})
    runners = sorted({runner for runner, target in runs if target == path})
    counts = f"Imported by {len(callers)}. Imports {len(callees)}."
    if runners:
        counts += f" Run by {len(runners)}."
    return "\n".join(
        [
            f"{CHART_HEADING} {path}",
            "",
            counts,
            "",
            chart(path, callers, callees, runners=runners),
            "",
        ]
    )


def folder_pages(
    modules: set[str], edges: set[tuple[str, str]], runs: set[tuple[str, str]]
) -> dict[str, str]:
    """Return the text of each folder page, keyed by its ``_folder_page`` name."""
    by_folder: dict[str, list[str]] = defaultdict(list)
    for path in modules:
        by_folder[path.rsplit("/", 1)[0]].append(path)
    pages = {}
    for folder, members in sorted(by_folder.items()):
        owner = "the Simulator's copy owns in" if folder == COPY_DIR else "in"
        head = [
            f"# Structure Map of {folder}",
            "",
            f"Reference. One chart for each of the {len(members)} Python modules {owner}"
            f" `{folder}/`, read as [{CONTENTS_TITLE}](../{CONTENTS_NAME}) explains.",
            "",
        ]
        if folder == COPY_DIR:
            head.extend([COPY_LINE, ""])
        body = [_module_section(path, edges, runs) for path in sorted(members)]
        pages[_folder_page(folder)] = "\n".join(head + body)
    return pages


def scripts_page(
    web: list[str],
    calls: set[tuple[str, str]],
    loads: set[tuple[str, str]],
    owners: dict[str, str],
    import_lines: int,
) -> str:
    """Return the scripts page: one ``chart`` per script under ``WEB_PARTS``, with the loaders of each."""
    head = [
        "# Structure Map of the Scripts",
        "",
        f"Reference. One chart for each of the {len(web)} scripts in `src/gui/web/`.",
        "A script calls another through a name that the other puts on the page's global object.",
        "No maintained call-graph tool reads such a call.",
        JELLY_READING,
        "madge and dependency-cruiser read only import lines.",
        f"Scripts here that hold an import line: {import_lines}.",
        "",
        "This page comes from the name reading in `tools/butterfly_charts.py, in script_edges`.",
        f"It finds {len(owners)} global names that exactly one script defines.",
        f"It draws {len(calls)} arrows, each from a script to the script that defines a name it uses.",
        "An arrow marked loads runs from a page, the shell's manifest or a Python module to a script it names.",
        "",
        SECOND_READING,
        PLANTED_CALL,
        "",
    ]
    body = []
    for rel in web:
        callers = {source for source, target in calls if target == rel}
        callees = {target for source, target in calls if source == rel}
        loaders = {source for source, target in loads if target == rel}
        body.extend(
            [
                f"{CHART_HEADING} {rel}",
                "",
                f"Loaded by {len(loaders)}. Used by {len(callers)}. Uses {len(callees)}.",
                "",
                chart(rel, callers, callees, loaders),
                "",
            ]
        )
    return "\n".join(head + body)


def contents_page(
    pages: dict[str, str],
    modules: set[str],
    edges: set[tuple[str, str]],
    web: list[str],
    version: str,
) -> str:
    """Return the contents page: the ``COMMAND``, the table of pages and each cycle group as a chart."""
    inner = {(s, t) for s, t in edges if s in modules and t in modules}
    groups = cycle_groups(modules, inner)
    lines = [
        f"# {CONTENTS_TITLE}",
        "",
        "Reference. A butterfly chart for every module of the program, drawn from the code as it stands.",
        COPY_RULE,
        "Each chart puts one module in the middle.",
        "The modules that import it are on its left, and the modules it imports are on its right.",
        "An arrow from A to B means that A imports B.",
        "An arrow marked runs comes from a command the manual documents, or from a deploy script.",
        "",
        "This command, run from the repository root, draws every page below:",
        "",
        "```",
        COMMAND,
        "```",
        "",
        f"If pydeps reads no arrow from a file outside `{SRC_DIRNAME}/` that imports `{SRC_DIRNAME}`, the command stops.",
        "It names that file and writes no page.",
        "",
        f"The Python charts come from {version}, the call-graph tool in the `dev` extra of `pyproject.toml`.",
        "pydeps reads every import line, at the top of a file or inside a function.",
        "It does not read a module that another loads by a name built while the program runs.",
        "",
        "| Page | Charts |",
        "| ---- | ------ |",
    ]
    for name in sorted(pages):
        if name != SCRIPTS_PAGE:
            count = pages[name].count(f"\n{CHART_HEADING} ")
            lines.append(f"| [{name}]({PAGES_DIRNAME}/{name}) | {count} modules |")
    lines.append(
        f"| [{SCRIPTS_PAGE}]({PAGES_DIRNAME}/{SCRIPTS_PAGE}) | {len(web)} scripts |"
    )
    lines.extend(
        [
            "",
            f"The pages draw {len(modules)} Python modules and {len(web)} scripts.",
            "",
            "## Cycle Groups",
            "",
            "A cycle group is two or more modules that import each other round a loop.",
            f"pydeps reads {len(groups)} of them among the charted modules.",
            "",
        ]
    )
    for number, group in enumerate(groups, start=1):
        members = set(group)
        lines.extend(
            [
                f"### Group {number}, {len(group)} Modules",
                "",
                "```mermaid",
                "flowchart LR",
            ]
        )
        for source, target in sorted(inner):
            if source in members and target in members:
                lines.append(
                    f'    {_node(source)}["{source}"] --> {_node(target)}["{target}"]'
                )
        lines.extend(["```", ""])
    return "\n".join(lines)


def write_pages(root: Path, out_dir: Path) -> list[Path]:
    """Write every page under ``out_dir`` from the tree at ``root``, and return the files written.

    A page left in ``PAGES_DIRNAME`` that this run does not write is removed.
    """
    modules, edges = python_edges(root)
    drawn = {path for path in modules if not copied(path)}
    pages = folder_pages(drawn, edges, entry_edges(root, drawn))
    web, calls, loads, owners = script_edges(root)
    import_lines = sum(
        1
        for rel in web
        if IMPORT_LINE.search(
            (root / rel).read_text(encoding="utf-8", errors="replace")
        )
    )
    pages[SCRIPTS_PAGE] = scripts_page(web, calls, loads, owners, import_lines)
    folder = out_dir / PAGES_DIRNAME
    folder.mkdir(parents=True, exist_ok=True)
    for stale in sorted(folder.glob("*.md")):
        if stale.name not in pages:
            stale.unlink()
    written = []
    for name, text in sorted(pages.items()):
        target = folder / name
        target.write_bytes(text.encode("utf-8"))
        written.append(target)
    contents = out_dir / CONTENTS_NAME
    text = contents_page(pages, drawn, edges, web, pydeps_version())
    contents.write_bytes(text.encode("utf-8"))
    written.append(contents)
    return written


def main(argv: list[str] | None = None) -> int:
    """Write the pages: ``--root`` names the tree to read and ``--out`` the manual folder; return 1 on ``UnreadImporterError``."""
    parser = argparse.ArgumentParser(description="Write the butterfly chart pages.")
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    out_dir = args.out.resolve() if args.out else root.joinpath(*MANUAL_PARTS)
    try:
        written = write_pages(root, out_dir)
    except UnreadImporterError as error:
        print(error, file=sys.stderr)
        return 1
    for path in written:
        print(path.relative_to(out_dir).as_posix())
    return 0


if __name__ == "__main__":
    sys.exit(main())
