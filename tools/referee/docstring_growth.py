"""Print the word count of named docstrings at two git refs, telling an edited older docstring from a grown one."""

import sys

from docstring_cap_check import docstrings, show


def docstring_words(ref: str, path: str, name: str) -> int:
    """Return the word count of qualified ``name``'s docstring in ``path`` at ``ref``, or -1 when it is absent there."""
    source = show(ref, path)
    if not source:
        return -1
    text = docstrings(source).get(name)
    return len(text.split()) if text else -1


def main() -> int:
    base, head = sys.argv[1], sys.argv[2]
    for pair in sys.argv[3:]:
        path, name = pair.split("::")
        print(
            f"{path} {name}: {docstring_words(base, path, name)} -> {docstring_words(head, path, name)} words"
        )
    return 0


if __name__ == "__main__":
    sys.exit(main())
