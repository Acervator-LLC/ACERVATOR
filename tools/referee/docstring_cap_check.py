"""Report docstrings over 20 words or one sentence in a branch's file that the base file lacks."""

import ast
import re
import subprocess
import sys

CAP_WORDS = 20
SENTENCE_END = re.compile(r"[.!?](?:\s|$)")
DEFINITIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)


def docstrings(source: str) -> dict:
    """Map ``<module>`` and each qualified name such as ``Class.method`` in ``source`` to its docstring."""
    tree = ast.parse(source)
    found = {"<module>": ast.get_docstring(tree)}

    def visit(node: ast.AST, prefix: str) -> None:
        for child in ast.iter_child_nodes(node):
            if isinstance(child, DEFINITIONS):
                name = f"{prefix}{child.name}"
                repeat = 2
                while name in found:
                    name = f"{prefix}{child.name}.{repeat}"
                    repeat += 1
                found[name] = ast.get_docstring(child)
                visit(child, f"{prefix}{child.name}.")
            else:
                visit(child, prefix)

    visit(tree, "")
    return {name: text for name, text in found.items() if text}


def show(ref: str, path: str) -> str:
    """Return `path` at git `ref`, or an empty string when it is absent there."""
    done = subprocess.run(
        ["git", "show", f"{ref}:{path}"],
        capture_output=True,
        text=True,
        encoding="utf-8",
    )
    return done.stdout if done.returncode == 0 else ""


def main() -> int:
    base, head = sys.argv[1], sys.argv[2]
    over = 0
    for path in sys.argv[3:]:
        before = docstrings(show(base, path) or "\n")
        after = docstrings(show(head, path))
        for name, text in after.items():
            if before.get(name) == text:
                continue
            words = len(text.split())
            sentences = len(SENTENCE_END.findall(text.strip()))
            if words > CAP_WORDS or sentences > 1 or "\n\n" in text:
                over += 1
                print(
                    f"{path}: {name}: {words} words, {sentences} sentences: {text[:120]!r}"
                )
    print("over the cap:", over)
    return 0


if __name__ == "__main__":
    sys.exit(main())
