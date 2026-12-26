"""Append the bytes of argv[2] to the file argv[1], refusing when argv[1] does not end in a newline."""

import sys
from pathlib import Path

target, addition = Path(sys.argv[1]), Path(sys.argv[2])
data = target.read_bytes()
if not data.endswith(b"\n"):
    print("refused: the target does not end in a newline")
    sys.exit(1)
extra = addition.read_bytes().replace(b"\r\n", b"\n")
target.write_bytes(data + extra)
print(f"appended {len(extra)} bytes")
