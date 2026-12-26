"""Prints a PostToolUse note when the call's `stdout` holds as many lines as a `LINE_LIMIT` limit in its command."""

import json
import re
import sys

GATED_TOOLS = {"Bash", "PowerShell"}

LINE_LIMIT = re.compile(
    r"\|\s*(?:head|tail)\s+(?:-n\s*(\d+)|-(\d+))(?!\w)"
    r"|\|\s*select-object\s+-(?:first|last)\s+(\d+)(?!\w)",
    re.IGNORECASE,
)


def limits_of(command: str) -> list[int]:
    """Returns each line limit `LINE_LIMIT` finds in `command`, as whole numbers."""
    found = []
    for match in LINE_LIMIT.finditer(command):
        digits = next((group for group in match.groups() if group), None)
        if digits:
            found.append(int(digits))
    return found


def stdout_of(payload: dict) -> str:
    """Returns the `stdout` text of the payload's `tool_response`, or an empty string."""
    response = payload.get("tool_response")
    if isinstance(response, dict):
        text = response.get("stdout")
        return text if isinstance(text, str) else ""
    return response if isinstance(response, str) else ""


def main() -> int:
    """Reads the payload on stdin and prints the note when `limits_of` finds a limit `stdout` reaches."""
    try:
        payload = json.load(sys.stdin)
    except ValueError:
        return 0
    if not isinstance(payload, dict) or payload.get("tool_name") not in GATED_TOOLS:
        return 0
    tool_input = payload.get("tool_input")
    command = tool_input.get("command") if isinstance(tool_input, dict) else None
    limits = limits_of(command) if isinstance(command, str) else []
    if not limits:
        return 0
    held = len(stdout_of(payload).splitlines())
    limit = min(limits)
    if held < limit:
        return 0
    note = (
        f"A line limit of {limit} in this command may have cut its listing:"
        f" the output holds {held} lines. A cut listing is not a count."
        " Count the whole listing with `wc -l` or `grep -c` before quoting"
        " a number from it (ocir C180)."
    )
    output = {
        "hookSpecificOutput": {
            "hookEventName": "PostToolUse",
            "additionalContext": note,
        }
    }
    print(json.dumps(output))
    return 0


if __name__ == "__main__":
    sys.exit(main())
