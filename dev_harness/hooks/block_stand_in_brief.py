"""Refuses a brief that asks a unit to drive code against a stand-in venue, exchange, feed or endpoint."""

import json
import re
import sys

BRIEFS = {"Agent", "SendMessage"}

SENTENCE_END = re.compile(r"(?<=[.;!?])\s+|\n")

STAND_IN_WORD = r"(?:stand-?ins?|stood in|stands in|fake|mock(?:ed)?|loopback)"
SOURCE_WORD = r"(?:venue|exchange|feed|endpoint|connector|broker|candle source)s?"

STAND_IN = re.compile(
    r"\b" + STAND_IN_WORD + r"\b[^.;\n]{0,80}?\b" + SOURCE_WORD + r"\b"
    r"|\b" + SOURCE_WORD + r"\b[^.;\n]{0,80}?\b" + STAND_IN_WORD + r"\b"
    r"|\b(?:shape|build|write|make|serve)s?\b[^.;\n]{0,20}?\bstand-?ins?\b",
    re.IGNORECASE,
)

FORBIDS = re.compile(
    r"\b(?:no|never|not|nor|without)\b(?:\s+\S+){0,4}?\s+" + STAND_IN_WORD + r"\b"
    r"|\b(?:drop|delete|void|stop|overrides?|bans?|banned|forbids?|forbidden)\b[^.;\n]{0,80}?\b"
    + STAND_IN_WORD
    + r"\b|\b"
    + STAND_IN_WORD
    + r"\b[^.;\n]{0,80}?\b(?:made-up test|is void|are void|is banned|are banned)\b",
    re.IGNORECASE,
)

EMPTY_AS_PASS = re.compile(
    r"(?:no candle[^.\n]{0,80}(?:read as|counts as|is) (?:the )?(?:pass|green|reading)"
    r"|empty state[^.\n]{0,60}(?:is|counts as) (?:the )?(?:pass|green))",
    re.IGNORECASE,
)


def text_of(payload):
    """Returns the text a tool call carries, across the tool shapes."""
    data = payload.get("tool_input") or {}
    parts = [data.get(key) or "" for key in ("prompt", "message")]
    return "\n".join(part for part in parts if isinstance(part, str))


def stand_in_sentences(text):
    """Returns each sentence asking for a stand-in source that no clause of it forbids."""
    return [
        sentence.strip()
        for sentence in SENTENCE_END.split(text)
        if STAND_IN.search(sentence) and not FORBIDS.search(sentence)
    ]


def deny(reason: str, fix: str) -> None:
    """Prints the refusal to stderr and exits 2 to block the call."""
    sys.stderr.write("Dispatch refused: %s\n%s\n" % (reason, fix))
    sys.exit(2)


def main() -> int:
    """Reads the hook payload and refuses a stand-in drive or an empty end state read as a pass."""
    try:
        payload = json.load(sys.stdin)
    except (ValueError, OSError):
        return 0
    if payload.get("tool_name") not in BRIEFS:
        return 0
    text = text_of(payload)
    if not text:
        return 0
    asked = stand_in_sentences(text)
    if asked:
        deny(
            "the brief asks a unit to drive code against a stand-in for an outside"
            " source: " + asked[0][:240],
            "canonized-code-testing: a script with a stand-in exchange is a made-up"
            " test under any name, and pdb changes nothing. Name only the canon:"
            " the owning archetypes, black, flake8, the Truth Archetype, ci-gate."
            " The behaviour is read in the operator's own logs after the build"
            " (#1911 row 64, directive comment 8229599433).",
        )
    if EMPTY_AS_PASS.search(text):
        deny(
            "the brief reads an empty end state as a pass",
            "A bundle that ends at 'no candle' or 'no post' did not exercise the"
            " feature. Name it a non-reading, and require the end state the"
            " operator will see: hits, or a refusal with its cause named.",
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
