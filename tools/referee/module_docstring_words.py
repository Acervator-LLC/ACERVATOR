"""Print the module docstring word count of argv[3] at the two git refs argv[1] and argv[2]."""

import ast
import re
import subprocess
import sys

for ref in sys.argv[1:3]:
    shown = subprocess.run(
        ["git", "show", f"{ref}:{sys.argv[3]}"],
        capture_output=True,
        check=False,
    )
    if shown.returncode != 0:
        print(ref, "absent")
        continue
    text = ast.get_docstring(ast.parse(shown.stdout.decode("utf-8"))) or ""
    print(ref, len(re.findall(r"\S+", text)), "words")
