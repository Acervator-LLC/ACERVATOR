"""Refuses a brief or an issue body edit that leaves out a directive comment, through `directive_ids`."""

import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import time
from pathlib import Path
from typing import NamedTuple

from block_uncanonized_workflow import COMMISSIONING, brief_of

SHELL_TOOLS = {"Bash", "PowerShell", "Monitor"}
REFUSED = 2
LOOKUP_BUDGET_S = 20.0
DEFAULT_REPO = "{owner}/{repo}"
DIRECTIVE_FILTER = (
    '.[] | select(.body | split("\\n")[0] | test("^#+ .*(?i)directive")) | .id'
)

ISSUE_REF = re.compile(r"(?<![\w/#&])#(\d{1,5})(?!\w)")
PAGE_REF = re.compile(r"docs/(?:manual|reference)/[\w./-]*?\.md(?![\w/-])")
GH_WORD = re.compile(r"\bgh\b", re.IGNORECASE)
EDIT_HINT = re.compile(r"\bissues?\b|\bgraphql\b", re.IGNORECASE)
UNSPLIT_EDIT = re.compile(r"\bgh(?:\.exe)?\s+(?:issue\s+edit|api)\b", re.IGNORECASE)
GH_PROGRAM = re.compile(r"(?:.*[\\/])?gh(?:\.exe)?", re.IGNORECASE)
ASSIGNMENT = re.compile(r"[A-Za-z_]\w*=")
ISSUE_NUMBER = re.compile(r"#?(\d+)")
ISSUE_URL = re.compile(r"https?://github\.com/([^/\s]+/[^/\s]+)/issues/(\d+)/?")
ISSUE_ENDPOINT = re.compile(
    r"(?:https?://api\.github\.com)?/?repos/([^/\s]+/[^/\s]+)/issues/(\d+)/?(?:\?\S*)?"
)
GIT_BASH_DRIVE = re.compile(r"/([A-Za-z])(/.*)?")
VARIABLE = re.compile(r"\$\{?(?:env:)?([A-Za-z_]\w*)\}?")
WORD_SETTING = re.compile(r"\$?([A-Za-z_]\w*)=(.*)", re.DOTALL)

OPERATOR_CHARS = ";&|\n"
CHDIR_WORDS = {"cd", "chdir", "pushd", "push-location", "set-location", "sl"}
WRAPPER_WORDS = {"command", "env", "exec", "nohup", "time"}
EDIT_VALUE_FLAGS = {
    "-b",
    "--body",
    "-F",
    "--body-file",
    "-t",
    "--title",
    "-m",
    "--milestone",
    "-R",
    "--repo",
    "--add-assignee",
    "--remove-assignee",
    "--add-label",
    "--remove-label",
    "--add-project",
    "--remove-project",
}
API_VALUE_FLAGS = {
    "-X",
    "--method",
    "-f",
    "--raw-field",
    "-F",
    "--field",
    "-H",
    "--header",
    "--input",
    "-q",
    "--jq",
    "-t",
    "--template",
    "--hostname",
    "--cache",
    "-p",
    "--preview",
}
FIELD_FLAGS = {"-f", "--raw-field", "-F", "--field"}
FILE_FIELD_FLAGS = {"-F", "--field"}
READ_METHODS = {"GET", "HEAD"}

FIX = (
    "Cite each directive comment id of the issue; a brief also names its manual or"
    " reference page. The directive: #1911, comment 8100808442.\n"
)
GRAPHQL_REFUSAL = (
    "a GraphQL updateIssue names its issue by node id, which this hook cannot read;"
    " edit the body with gh issue edit"
)


class LookupFailed(Exception):
    """Carries the cause `directive_ids` gives when an issue's comments cannot be read."""


class BodyEdit(NamedTuple):
    """One issue body edit: `issue`, `repo`, the `body` text or the `unread` cause, and `folder`."""

    issue: int
    repo: str
    body: str
    unread: str
    folder: Path


def directive_ids(issue: int, repo: str, folder: Path, deadline: float) -> list[int]:
    """Returns the ids of `issue` comments whose first line is a markdown heading naming a directive."""
    gh = shutil.which("gh")
    if gh is None:
        raise LookupFailed("gh is not on PATH")
    late = f"the lookups ran past their {LOOKUP_BUDGET_S:.0f} s budget"
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise LookupFailed(late)
    endpoint = f"repos/{repo}/issues/{issue}/comments?per_page=100"
    try:
        lookup = subprocess.Popen(
            [gh, "api", "--paginate", endpoint, "--jq", DIRECTIVE_FILTER],
            cwd=folder,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
    except OSError as fault:
        raise LookupFailed(f"gh did not start: {fault}") from None
    try:
        out, err = lookup.communicate(timeout=remaining)
    except subprocess.TimeoutExpired:
        lookup.kill()
        raise LookupFailed(late) from None
    if lookup.returncode != 0:
        said = err.strip().splitlines()
        cause = said[0] if said else "no message"
        raise LookupFailed(f"gh exited {lookup.returncode}: {cause}")
    words = out.split()
    stray = next((w for w in words if not (w.isascii() and w.isdigit())), None)
    if stray is not None:
        raise LookupFailed(f"gh answered {stray[:40]!r} where a comment id belongs")
    return [int(word) for word in words]


def uncited(
    text: str, issue: int, repo: str, folder: Path, deadline: float
) -> list[str]:
    """Returns a reason for each `directive_ids` id of `issue` missing from `text`, or the lookup's cause."""
    try:
        ids = directive_ids(issue, repo, folder, deadline)
    except LookupFailed as fault:
        return [f"#{issue}: its directive comments could not be read: {fault}"]
    return [
        f"#{issue}: directive comment {cid} is not cited"
        for cid in ids
        if not re.search(rf"(?<!\d){cid}(?!\d)", text)
    ]


def first_paragraph(text: str) -> str:
    """Returns `text` up to its first blank line."""
    return re.split(r"\n[ \t]*\n", text.replace("\r\n", "\n").strip(), maxsplit=1)[0]


def repo_root(folder: Path) -> Path:
    """Returns the nearest folder at or above `folder` holding `.git`, else `folder`."""
    return next(
        (up for up in (folder, *folder.parents) if (up / ".git").exists()), folder
    )


def brief_reasons(text: str, folder: Path) -> list[str]:
    """Returns each issue, page and directive comment a `COMMISSIONING` brief in `text` leaves out."""
    if not COMMISSIONING.search(text):
        return []
    reasons = []
    issues = sorted({int(n) for n in ISSUE_REF.findall(first_paragraph(text))})
    if not issues:
        reasons.append(
            "the first paragraph names no issue; open the brief with it as #<number>"
        )
    root = repo_root(folder)
    pages = sorted(set(PAGE_REF.findall(text)))
    if not pages:
        reasons.append("the brief names no page under docs/manual/ or docs/reference/")
    reasons.extend(
        f"{page} does not exist under {root}"
        for page in pages
        if not (root / page).is_file()
    )
    deadline = time.monotonic() + LOOKUP_BUDGET_S
    for issue in issues:
        reasons.extend(uncited(text, issue, DEFAULT_REPO, folder, deadline))
    return reasons


def segments(command: str, tool: str) -> list[list[str]]:
    """Splits `command` into word lists at `OPERATOR_CHARS`, keeping a PowerShell backslash literal."""
    lexer = shlex.shlex(command, posix=True, punctuation_chars=OPERATOR_CHARS)
    lexer.whitespace = " \t\r"
    lexer.whitespace_split = True
    lexer.commenters = ""
    if tool == "PowerShell":
        lexer.escape = ""
    parts: list[list[str]] = [[]]
    for word in lexer:
        if word and set(word) <= set(OPERATOR_CHARS):
            parts.append([])
        else:
            parts[-1].append(word)
    return [words for words in parts if words]


def gh_args(words: list[str]) -> list[str] | None:
    """Returns the words after `gh` in `words`, past assignments and `WRAPPER_WORDS`, else None."""
    at = 0
    while at < len(words) and (
        ASSIGNMENT.match(words[at]) or words[at].lower() in WRAPPER_WORDS
    ):
        at += 1
    if at < len(words) and GH_PROGRAM.fullmatch(words[at]):
        return words[at + 1 :]
    return None


def options(
    args: list[str], value_flags: set[str]
) -> tuple[list[tuple[str, str]], list[str]]:
    """Splits gh `args` into flag and value pairs for `value_flags`, and the positional words."""
    pairs: list[tuple[str, str]] = []
    positional: list[str] = []
    at = 0
    while at < len(args):
        word = args[at]
        flag, joined, value = word.partition("=")
        if word.startswith("--") and joined and flag in value_flags:
            pairs.append((flag, value))
        elif word in value_flags and at + 1 < len(args):
            pairs.append((word, args[at + 1]))
            at += 1
        elif not word.startswith("--") and len(word) > 2 and word[:2] in value_flags:
            pairs.append((word[:2], word[2:]))
        elif not word.startswith("-"):
            positional.append(word)
        at += 1
    return pairs, positional


def expand(raw: str, values: dict[str, str]) -> str:
    """Returns `raw` with each `VARIABLE` that `values` or the environment holds written in."""
    return VARIABLE.sub(
        lambda found: values.get(
            found.group(1), os.environ.get(found.group(1), found.group(0))
        ),
        raw,
    )


def record_settings(words: list[str], values: dict[str, str]) -> bool:
    """Records each variable `words` sets into `values`, and returns whether `words` only sets variables."""
    if len(words) == 3 and words[0].startswith("$") and words[1] == "=":
        values[words[0][1:]] = expand(words[2], values)
        return True
    settings = words[1:] if words[0] == "export" else words
    found = [WORD_SETTING.fullmatch(word) for word in settings]
    if not settings or None in found:
        return False
    for setting in found:
        if setting is not None:
            values[setting.group(1)] = expand(setting.group(2), values)
    return True


def shell_path(raw: str, folder: Path) -> Path:
    """Returns `raw` as a path from `folder`, reading a `GIT_BASH_DRIVE` prefix on Windows."""
    drive = GIT_BASH_DRIVE.fullmatch(raw)
    if drive and os.name == "nt":
        raw = f"{drive.group(1)}:{drive.group(2) or '/'}"
    path = Path(raw).expanduser()
    return path if path.is_absolute() else folder / path


def file_text(raw: str, folder: Path) -> tuple[str, str]:
    """Returns the text of file `raw` read from `folder`, or an empty text and the cause."""
    if raw == "-":
        return "", "the body comes from standard input, which this hook cannot read"
    path = shell_path(raw, folder)
    try:
        return path.read_text(encoding="utf-8", errors="replace"), ""
    except OSError as fault:
        return "", f"the file {path} cannot be read: {type(fault).__name__}"


def issue_edit(args: list[str], folder: Path) -> list[BodyEdit]:
    """Returns a `BodyEdit` for each issue a `gh issue edit` call with a body flag names."""
    pairs, positional = options(args, EDIT_VALUE_FLAGS)
    repo, body, unread, has_body = DEFAULT_REPO, "", "", False
    for flag, value in pairs:
        if flag in ("-b", "--body"):
            body, unread, has_body = value, "", True
        elif flag in ("-F", "--body-file"):
            body, unread = file_text(value, folder)
            has_body = True
        elif flag in ("-R", "--repo"):
            repo = "/".join(value.split("/")[-2:])
    if not has_body:
        return []
    edits = []
    for word in positional:
        url = ISSUE_URL.fullmatch(word)
        number = ISSUE_NUMBER.fullmatch(word)
        if url:
            edits.append(
                BodyEdit(int(url.group(2)), url.group(1), body, unread, folder)
            )
        elif number:
            edits.append(BodyEdit(int(number.group(1)), repo, body, unread, folder))
    return edits


def api_body(
    fields: list[tuple[str, str]], inputs: list[str], folder: Path
) -> tuple[bool, str, str]:
    """Returns whether `fields` or `inputs` carry a body, its text, and the cause it cannot be read."""
    found, body, unread = False, "", ""
    for flag, value in fields:
        key, joined, raw = value.partition("=")
        if key != "body" or not joined:
            continue
        found = True
        if flag in FILE_FIELD_FLAGS and raw.startswith("@"):
            body, unread = file_text(raw[1:], folder)
        else:
            body, unread = raw, ""
    for raw in inputs:
        text, cause = file_text(raw, folder)
        if cause:
            found, body, unread = True, "", cause
            continue
        try:
            data = json.loads(text)
        except ValueError:
            found, body, unread = True, "", f"the input file {raw} is not JSON"
            continue
        if isinstance(data, dict) and "body" in data:
            found, body, unread = True, str(data["body"]), ""
    return found, body, unread


def api_edit(args: list[str], folder: Path) -> tuple[list[BodyEdit], list[str]]:
    """Returns the `BodyEdit` of a `gh api` issue call, and a refusal for a GraphQL `updateIssue`."""
    pairs, positional = options(args, API_VALUE_FLAGS)
    if not positional:
        return [], []
    fields = [(flag, value) for flag, value in pairs if flag in FIELD_FLAGS]
    inputs = [value for flag, value in pairs if flag == "--input"]
    methods = [value.upper() for flag, value in pairs if flag in ("-X", "--method")]
    method = methods[-1] if methods else ("POST" if fields or inputs else "GET")
    if positional[0] == "graphql":
        texts = [value for _flag, value in fields]
        texts.extend(file_text(raw, folder)[0] for raw in inputs)
        joined = "\n".join(texts)
        if "updateIssue" in joined and "body" in joined:
            return [], [GRAPHQL_REFUSAL]
        return [], []
    target = ISSUE_ENDPOINT.fullmatch(positional[0])
    if target is None or method in READ_METHODS:
        return [], []
    found, body, unread = api_body(fields, inputs, folder)
    if not found:
        return [], []
    edit = BodyEdit(int(target.group(2)), target.group(1), body, unread, folder)
    return [edit], []


def body_edits(
    parts: list[list[str]], folder: Path
) -> tuple[list[BodyEdit], list[str]]:
    """Returns each `BodyEdit` in `parts`, following each `CHDIR_WORDS` change of folder and each variable set."""
    edits: list[BodyEdit] = []
    reasons: list[str] = []
    values: dict[str, str] = {}
    here = folder
    for written in parts:
        if record_settings(written, values):
            continue
        words = [expand(word, values) for word in written]
        if words[0].lower() in CHDIR_WORDS and len(words) > 1:
            here = shell_path(words[-1], here)
            continue
        args = gh_args(words)
        if args is None or len(args) < 2:
            continue
        if args[0] == "issue" and args[1] == "edit":
            edits.extend(issue_edit(args[2:], here))
        elif args[0] == "api":
            found, refused = api_edit(args[1:], here)
            edits.extend(found)
            reasons.extend(refused)
    return edits, reasons


def edit_reasons(command: str, tool: str, folder: Path) -> list[str]:
    """Returns a reason for each directive comment an issue body edit in `command` leaves out."""
    if not GH_WORD.search(command) or not EDIT_HINT.search(command):
        return []
    try:
        parts = segments(command, tool)
    except ValueError as fault:
        if UNSPLIT_EDIT.search(command):
            return [f"the command cannot be split into words: {fault}"]
        return []
    edits, reasons = body_edits(parts, folder)
    deadline = time.monotonic() + LOOKUP_BUDGET_S
    for edit in edits:
        if edit.unread:
            reasons.append(f"#{edit.issue}: {edit.unread}")
        else:
            reasons.extend(
                uncited(edit.body, edit.issue, edit.repo, edit.folder, deadline)
            )
    return reasons


def call_folder(payload: dict) -> Path:
    """Returns the payload's `cwd` when it names a folder, else the working folder."""
    raw = payload.get("cwd")
    folder = Path(raw) if isinstance(raw, str) and raw else Path.cwd()
    return folder if folder.is_dir() else Path.cwd()


def main() -> int:
    """Reads the payload on stdin and returns `REFUSED` with each reason the call carries on stderr."""
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict) or not isinstance(payload.get("tool_input"), dict):
        return 0
    tool = payload.get("tool_name")
    folder = call_folder(payload)
    if tool == "Agent":
        heading = "Dispatch refused: the brief leaves out what its issue directs."
        reasons = brief_reasons(brief_of(payload), folder)
    elif tool in SHELL_TOOLS:
        heading = "Issue body edit refused: the body leaves out what its issue directs."
        command = payload["tool_input"].get("command")
        reasons = (
            edit_reasons(command, str(tool), folder) if isinstance(command, str) else []
        )
    else:
        return 0
    if not reasons:
        return 0
    sys.stderr.write(heading + "\n" + "".join(f"  - {r}\n" for r in reasons) + FIX)
    return REFUSED


if __name__ == "__main__":
    sys.exit(main())
