"""Exits 2 on a gated tool while a skill named in `RECORD_FILE` has no marker."""

import hashlib
import json
import os
import secrets
import shutil
import sys
from pathlib import Path

SKILL_DIR = Path.home() / ".claude" / "skills"
STATE_DIR = Path.home() / ".claude" / "hooks" / "_state" / "skills_loaded"
RECORD_FILE = "record.json"
REFUSED = 2


def session_dir(session: str) -> Path:
    """Returns the `STATE_DIR` folder named by 16 hex digits of `session`'s sha256."""
    return STATE_DIR / hashlib.sha256(session.encode("utf-8")).hexdigest()[:16]


def read_record(session: str) -> dict | None:
    """Returns `session`'s `RECORD_FILE`, or None when it is missing or unreadable."""
    path = session_dir(session) / RECORD_FILE
    try:
        record = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    if not isinstance(record, dict):
        return None
    boundary, names = record.get("boundary"), record.get("names")
    if not isinstance(boundary, str) or not boundary.isalnum():
        return None
    if not isinstance(names, list) or not all(isinstance(n, str) for n in names):
        return None
    return record


def write_record(folder: Path, record: dict) -> None:
    """Replaces `RECORD_FILE` in `folder` with `record` in one `Path.replace` step."""
    temporary = folder / f"{RECORD_FILE}.{os.getpid()}.tmp"
    temporary.write_text(json.dumps(record), encoding="utf-8")
    temporary.replace(folder / RECORD_FILE)


def all_skills() -> list[str]:
    """Returns every folder name under `SKILL_DIR` that holds `SKILL.md`."""
    return sorted(p.parent.name for p in SKILL_DIR.glob("*/SKILL.md"))


def on_session_start(session: str, source: str) -> int:
    """Starts a new boundary in `RECORD_FILE`, drops older ones and prints the names."""
    names = all_skills()
    folder = session_dir(session)
    boundary = secrets.token_hex(8)
    (folder / boundary).mkdir(parents=True)
    write_record(folder, {"boundary": boundary, "names": names})
    for older in folder.iterdir():
        if older.is_dir() and older.name != boundary:
            shutil.rmtree(older, ignore_errors=True)
    print(
        f"Context boundary ({source}). Load all {len(names)} skills with the "
        f"Skill tool before other work: {', '.join(names)}",
    )
    return 0


def on_skill_loaded(session: str, tool_input: dict) -> int:
    """Creates a marker for the `tool_input` skill in the session's boundary folder."""
    record = read_record(session)
    name = str(tool_input.get("skill", "")).rsplit(":", 1)[-1]
    if record is not None and name in record["names"]:
        (session_dir(session) / record["boundary"] / name).touch()
    return 0


def on_tool(session: str) -> int:
    """Exits 2 while a name in `session`'s `RECORD_FILE` has no boundary marker."""
    record = read_record(session)
    if record is None:
        return 0
    try:
        loaded = {p.name for p in (session_dir(session) / record["boundary"]).iterdir()}
    except OSError:
        loaded = set()
    held = [n for n in record["names"] if n not in loaded]
    if held:
        print(
            f"Refused: {len(held)} skills are not loaded since the last context "
            f"boundary. Load each with the Skill tool first: {', '.join(held)}",
            file=sys.stderr,
        )
        return REFUSED
    return 0


def main() -> int:
    """Routes the hook record on stdin by its `hook_event_name`."""
    payload = json.loads(sys.stdin.buffer.read().decode("utf-8", errors="replace"))
    session = str(payload.get("session_id", ""))
    event = payload.get("hook_event_name")
    if event == "SessionStart":
        return on_session_start(session, str(payload.get("source", "")))
    if event == "PostToolUse":
        return on_skill_loaded(session, payload.get("tool_input") or {})
    return on_tool(session)


if __name__ == "__main__":
    sys.exit(main())
