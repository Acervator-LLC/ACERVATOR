"""Run `dev_harness.harness.check_release_readiness` and record the commit it proved.

`main` writes `STAMP_PATH` with the HEAD sha only on a green run of a clean
tree, and `clear_stamp` removes it otherwise. `SIDECAR_PATH` carries a version
and a test count but names no commit, which is what `head_sha` supplies.
`head_sha` and `tree_is_dirty` read git through `src._version.git_output`;
neither reads a tag, a branch or the history above HEAD.

    python -m tools.gate
"""

# ruff: noqa: S603
# `sys.executable` is a variable, and the argv in `main` carries it.
from __future__ import annotations

import json
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

from src._version import git_output
from src._version import tree_is_dirty as _tree_is_dirty

REPO = Path(__file__).resolve().parent.parent
STAMP_PATH = REPO / ".gate_stamp.json"
SIDECAR_PATH = REPO / ".release_ready.json"


def head_sha() -> str:
    return git_output(REPO, "rev-parse", "HEAD")


def tree_is_dirty(root: str | Path | None = None) -> bool:
    """True when tracked content differs from HEAD, in `root` or in `REPO`."""
    return _tree_is_dirty(REPO if root is None else root)


def clear_stamp(reason: str) -> None:
    """Delete `STAMP_PATH` and print `reason`."""
    if STAMP_PATH.exists():
        STAMP_PATH.unlink()
        print(f"[gate] stamp cleared: {reason}")


def main() -> int:
    print("[gate] running dev_harness.harness.check_release_readiness ...")
    result = subprocess.run(
        [sys.executable, "-m", "dev_harness.harness.check_release_readiness"],
        cwd=REPO,
        check=False,
    )
    rc = result.returncode

    if rc != 0:
        clear_stamp(f"gate exited {rc}")
        print(f"[gate] NOT STAMPED — gate exited {rc}. Nothing may be pushed.")
        return rc

    sha = head_sha()
    if not sha:
        clear_stamp("HEAD unreadable")
        print("[gate] NOT STAMPED — could not read HEAD.")
        return 1

    if tree_is_dirty():
        clear_stamp("working tree dirty at gate time")
        print(
            "[gate] NOT STAMPED — the gate was green but tracked files differ "
            "from HEAD, so it did not measure any commit. Commit, then re-run."
        )
        return 1

    version, tests = "", 0
    if SIDECAR_PATH.exists():
        try:
            side = json.loads(SIDECAR_PATH.read_text(encoding="utf-8"))
            version, tests = side.get("version", ""), side.get("tests", 0)
        except (OSError, ValueError):
            pass

    STAMP_PATH.write_text(
        json.dumps(
            {
                "commit": sha,
                "version": version,
                "tests": tests,
                "gated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                "generator": "tools/gate.py",
            },
            indent=2,
        )
        + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print(f"[gate] STAMPED {sha[:12]} (v{version}, {tests} tests). Push allowed.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
