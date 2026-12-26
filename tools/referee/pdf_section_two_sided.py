"""Print whether one sentence only the new section holds, and one only the old section holds, appear in each PDF."""

import re
import subprocess
import sys

from pypdf import PdfReader

MIN_WORDS = 9


def section_text(repo: str, ref: str, path: str, start: str, end: str) -> str:
    """Returns the page text from heading ``start`` up to heading ``end`` at ``ref``."""
    raw = subprocess.run(
        ["git", "-C", repo, "show", f"{ref}:{path}"], capture_output=True, check=True
    ).stdout
    lines = raw.decode("utf-8").splitlines()
    first = lines.index(start)
    last = next(i for i, line in enumerate(lines) if i > first and line == end)
    return "\n".join(lines[first:last])


def plain_sentences(text: str) -> list[str]:
    """Returns prose sentences of at least ``MIN_WORDS`` words that hold no markup character."""
    found = []
    for line in text.splitlines():
        if line.startswith(("|", "#", "```", "Code:", "    ")):
            continue
        for sentence in re.split(r"(?<=[.!?])\s+", line.strip()):
            if len(sentence.split()) >= MIN_WORDS and not re.search(
                r"[`*_\[\]|<>]", sentence
            ):
                found.append(sentence)
    return found


def flat(text: str) -> str:
    """Returns ``text`` with every whitespace run made one space."""
    return " ".join(text.split())


def pdf_text(path: str) -> str:
    """Returns the whole extracted text of the PDF at ``path``, whitespace flattened."""
    return flat(" ".join((page.extract_text() or "") for page in PdfReader(path).pages))


repo, page, start, end, old_ref, new_ref, old_pdf, new_pdf = sys.argv[1:9]
old_sentences = plain_sentences(section_text(repo, old_ref, page, start, end))
new_sentences = plain_sentences(section_text(repo, new_ref, page, start, end))
only_new = next(s for s in new_sentences if s not in old_sentences)
only_old = next(s for s in old_sentences if s not in new_sentences)
texts = {"old pdf": pdf_text(old_pdf), "new pdf": pdf_text(new_pdf)}
for label, sentence in (
    ("only in new section", only_new),
    ("only in old section", only_old),
):
    print(f"{label}: {sentence[:110]}")
    for pdf_label, text in texts.items():
        print(f"  {pdf_label}: {'found' if flat(sentence) in text else 'absent'}")
