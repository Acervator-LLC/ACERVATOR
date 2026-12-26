"""Print each comment block a unified diff adds, with its word and sentence counts, when over the 20-word cap."""

import re
import sys
from pathlib import Path

COMMENT = re.compile(r"^\+\s*(#:?|//)\s?(.*)$")
FILE = re.compile(r"^\+\+\+ b/(.*)$")
CAP_WORDS = 20


def main() -> int:
    lines = Path(sys.argv[1]).read_text(encoding="utf-8", errors="replace").split("\n")
    current = ""
    block: list[str] = []
    over = 0

    def flush() -> None:
        nonlocal over
        if block:
            text = " ".join(block).strip()
            words = len(text.split())
            sentences = len([s for s in re.split(r"(?<=[.;:])\s+", text) if s])
            if words > CAP_WORDS:
                over += 1
                print(f"{current}: {words} words, {sentences} parts: {text[:220]}")
        block.clear()

    for line in lines:
        head = FILE.match(line)
        if head:
            flush()
            current = head.group(1)
            continue
        match = COMMENT.match(line)
        if match:
            block.append(match.group(2))
        else:
            flush()
    flush()
    print(f"over the cap: {over}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
