"""proofread.py: the Docs Archetype's sentence and person rules, DOC015 to DOC019,
run by `scan` over prose."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from dev_harness.harness.report import Finding

# ASD-STE100 sets 25 words as the most for a descriptive sentence.
RUN_ON_WORDS = 25

# Each rule is high once its count over docs/ reads zero, medium until then.
SEVERITY = {
    "DOC015": "medium",
    "DOC016": "medium",
    "DOC017": "medium",
    "DOC018": "medium",
    "DOC019": "medium",
}

# The word `scan` reads in place of a code span, path or identifier.
CODE_WORD = "CODE"

# A sentence this short, such as "Explanation." under a heading, is a label.
LABEL_WORDS = 2

CONNECTIVES = (
    "because",
    "although",
    "though",
    "but",
    "however",
    "unless",
    "whereas",
    "since",
)

FIRST_PERSON_FORM = {"he": "I", "him": "me", "his": "my", "himself": "myself"}

PERSON_NOUNS = frozenset(
    {
        "operator",
        "user",
        "trader",
        "investor",
        "developer",
        "founder",
        "cofounder",
        "co-founder",
        "creator",
        "inventor",
        "author",
        "owner",
        "admin",
        "administrator",
        "moderator",
        "agent",
        "representative",
        "engineer",
        "programmer",
        "designer",
        "maintainer",
        "contributor",
        "reviewer",
        "tester",
        "customer",
        "client",
        "member",
        "employee",
        "colleague",
        "friend",
        "partner",
        "boss",
        "manager",
        "director",
        "president",
        "chairman",
        "analyst",
        "advisor",
        "adviser",
        "consultant",
        "broker",
        "banker",
        "lawyer",
        "officer",
        "man",
        "boy",
        "guy",
        "gentleman",
        "father",
        "dad",
        "brother",
        "son",
        "husband",
        "uncle",
        "nephew",
        "grandfather",
        "cousin",
        "person",
        "someone",
        "somebody",
        "anyone",
        "anybody",
        "everyone",
        "nobody",
        "writer",
        "editor",
        "reader",
        "player",
        "winner",
        "buyer",
        "seller",
    }
)

_TABLE_ROW = re.compile(r"^[ \t]*\|.*$", re.M)
_HTML_COMMENT = re.compile(r"<!--.*?-->", re.S)
_HTML_TAG = re.compile(r"</?[A-Za-z][^>\n]*>")
_IMAGE = re.compile(r"!\[[^\]\n]*\]\([^)\n]*\)")
_LINK = re.compile(r"\[([^\]\n]*)\]\([^)\n]*\)")
_URL = re.compile(r"<?https?://[^\s<>)\]]+>?")
_PATH = re.compile(
    r"(?<![\w/])(?:~/|\.{1,2}/)?(?:[\w.-]+/)+"
    r"(?:[\w.-]+\.[A-Za-z0-9]{1,8}(?:, in \w+(?:\.\w+)*)?"
    r"|(?=[\s,;:)]|\.(?:\s|$)|$))"
)
_FILE_NAME = re.compile(
    r"(?<![\w/])[\w.-]+\.(?:py|md|toml|json|ya?ml|ini|m?js|ts|css|html|txt|ps1|sh"
    r"|spec|pdf|png|svg|csv|log|lock|cfg|zip|exe)\b(?:, in \w+(?:\.\w+)*)?"
)
_IDENTIFIER = re.compile(r"\b\w*_\w*\b")
_QUOTED = re.compile(
    r"“(?:[^”\n]|\n(?![ \t]*\n)){0,600}?”" r'|"(?:[^"\n]|\n(?![ \t]*\n)){0,400}?"'
)

_HEADING = re.compile(r"^\s{0,3}#{1,6}\s")
_RULE_LINE = re.compile(r"^\s*(?:-{3,}|\*{3,}|_{3,})\s*$")
_LIST_ITEM = re.compile(r"^\s*(?:[-*+]|\d{1,3}[.)])\s+")
_SENTENCE_END = re.compile(r"[.!?]+[\"”’')\]]*(?=\s+[\"“‘(\[_]*[A-Z0-9]|\s*$)")
_ABBREVIATIONS = frozenset(
    {"e.g", "i.e", "etc", "vs", "approx", "fig", "no", "mr", "mrs", "ms", "dr"}
    | {"st", "jr", "sr", "inc", "ltd", "co", "u.s", "cf", "al"}
)
_WORD = re.compile(r"[A-Za-z0-9](?:[\w'’-]|\.(?=\w))*")
_QUOTE_MARKS = "(“\"'*_"
_APOSTROPHES = "'’"

_SUBJECT = r"(?:I|you|he|she|it|we|they|this|that|these|those|there)"
_ADVERB = (
    r"(?:also|still|then|now|only|just|never|always|often|usually|already"
    r"|rarely|seldom|sometimes|even|really|actually|clearly|probably|simply|not)"
)
_AUX = (
    r"(?:am|is|are|was|were|has|have|had|do|does|did|will|would|shall|should|can"
    r"|could|may|might|must|cannot|(?:is|are|was|were|has|have|had|does|do|did|wo"
    r"|would|sha|should|ca|could|might|must)n['’]t)"
)
_CONTRACTED = r"(?:I|you|he|she|it|we|they|that|there)['’](?:s|m|re|ve|d|ll)"
_CONJUNCTION = re.compile(r"(?<=[^\s,;:(—–.!?-])(\s+)(but|yet|and|or)\s+")
_CLAUSE_AFTER = re.compile(
    rf"(?:[^,;:.!?“”\"]{{1,120}},\s+)?"
    rf"(?:{_SUBJECT}\s+(?:{_ADVERB}\s+)?{_AUX}|{_CONTRACTED})\b"
)
_PRONOUN_OBJECTS = frozenset(
    {"i", "you", "he", "she", "it", "we", "they", "me", "him", "her", "us", "them"}
)
_BARE_DEMONSTRATIVE = re.compile(
    rf"\b(this|these|those)\s+(?:{_ADVERB}\s+)?"
    rf"(?:{_AUX}|means|meant|leads|led|makes|made|causes|caused|happens|happened"
    r"|shows|showed|gives|gave|keeps|kept|allows|allowed|ensures|ensured|prevents"
    r"|prevented|requires|required|matters|mattered|explains|explained)\b",
    re.I,
)
_NAMED_BEFORE = re.compile(r"(?:\bof|[-–—:])\s*$", re.I)
_FIRST_PERSON = re.compile(r"\b(?:I|[Mm]e|[Mm]y|[Mm]ine|[Mm]yself)\b")
_THIRD_PERSON = re.compile(r"\b(?:[Hh]e|[Hh]im|[Hh]is|[Hh]imself)\b")
_NAMED_PERSON = re.compile(
    r"\b(?:Mr|Mrs|Ms|Dr|Sir)\.?\s+[A-Z]"
    r"|(?<![.!?]\s)\b[A-Z][a-z]+\s+[A-Z][a-z]+\b"
    r"|\b[A-Z][a-z]+\s+(?:said|told|asked|wrote|replied|answered|explained)\b"
)
_OPENING_WORDS = 6


@dataclass(frozen=True)
class Paragraph:
    """The (line number, line) rows of one paragraph, and whether a heading sits
    right above it."""

    rows: tuple[tuple[int, str], ...]
    after_heading: bool


@dataclass(frozen=True)
class Sentence:
    """One sentence, the `line` it starts on, its `quoted` spans, and whether it
    opens a section."""

    line: int
    text: str
    quoted: tuple[tuple[int, int], ...]
    opens_section: bool

    def outside_quotes(self, position: int) -> bool:
        """True when `position` in `text` falls outside every `quoted` span."""
        return all(not start <= position < end for start, end in self.quoted)

    def is_quotation(self) -> bool:
        """True when more than half of the words of `text` sit inside `quoted`
        spans."""
        found = list(_WORD.finditer(self.text))
        inside = sum(1 for m in found if not self.outside_quotes(m.start()))
        return bool(found) and inside * 2 > len(found)

    def opening(self) -> str:
        """Return the first `_OPENING_WORDS` words of `text`, for a finding's
        place."""
        return " ".join(self.text.split()[:_OPENING_WORDS])


def _blank(match: re.Match[str]) -> str:
    """Return `match` with every character but a newline turned to a space."""
    return re.sub(r"[^\n]", " ", match.group(0))


def blank_non_prose(text: str, fill: str = "") -> str:
    """Blank tables, HTML and images in `text`, keep link words, and turn URLs,
    paths and identifiers to `fill`."""
    for pattern in (_HTML_COMMENT, _TABLE_ROW, _HTML_TAG, _IMAGE):
        text = pattern.sub(_blank, text)
    text = _LINK.sub(lambda m: m.group(1).ljust(len(m.group(0))), text)
    for pattern in (_URL, _PATH, _FILE_NAME, _IDENTIFIER):
        text = pattern.sub(lambda m: f" {fill} " if fill else _blank(m), text)
    return text


def blank_quoted(text: str) -> str:
    """Blank each `_QUOTED` span of `text`, keeping its newlines."""
    return _QUOTED.sub(_blank, text)


def paragraphs(prose: str) -> list[Paragraph]:
    """Return the `Paragraph` list of `prose`, one per run of lines and one per
    list item."""
    out: list[Paragraph] = []
    rows: list[tuple[int, str]] = []
    heading_above = after = False
    for number, line in enumerate(prose.split("\n"), start=1):
        is_heading = bool(_HEADING.match(line))
        if not line.strip() or is_heading or _RULE_LINE.match(line):
            if rows:
                out.append(Paragraph(tuple(rows), after))
            rows = []
            heading_above = is_heading or (heading_above and not line.strip())
            continue
        if _LIST_ITEM.match(line) or not rows:
            if rows:
                out.append(Paragraph(tuple(rows), after))
            after = heading_above and not rows
            heading_above = False
            rows = [(number, _LIST_ITEM.sub("", line, count=1))]
            continue
        rows.append((number, line))
    if rows:
        out.append(Paragraph(tuple(rows), after))
    return out


def _ends_sentence(before: str) -> bool:
    """False when `before` is empty or its last word is one of `_ABBREVIATIONS`."""
    tokens = before.split()
    last = tokens[-1].lstrip(_QUOTE_MARKS).lower() if tokens else ""
    return bool(tokens) and last not in _ABBREVIATIONS


def sentences(prose: str) -> list[Sentence]:
    """Return every `Sentence` of `prose`, each `Paragraph` split at
    `_SENTENCE_END`."""
    out: list[Sentence] = []
    for paragraph in paragraphs(prose):
        starts: list[tuple[int, int]] = []
        parts: list[str] = []
        offset = 0
        for number, line in paragraph.rows:
            cleaned = line.replace("*", " ").strip()
            starts.append((offset, number))
            parts.append(cleaned)
            offset += len(cleaned) + 1
        joined = " ".join(parts)
        quoted = [(m.start(), m.end()) for m in _QUOTED.finditer(joined)]
        bounds: list[tuple[int, int]] = []
        start = 0
        for end_match in _SENTENCE_END.finditer(joined):
            if _ends_sentence(joined[start : end_match.start()]):
                bounds.append((start, end_match.end()))
                start = end_match.end()
        if joined[start:].strip():
            bounds.append((start, len(joined)))
        opens = paragraph.after_heading
        for first, last in bounds:
            sentence = _sentence(joined, first, last, starts, quoted, opens)
            out.append(sentence)
            opens = opens and len(words(sentence)) <= LABEL_WORDS
    return [s for s in out if _WORD.search(s.text)]


def _sentence(
    joined: str,
    start: int,
    end: int,
    starts: list[tuple[int, int]],
    quoted: list[tuple[int, int]],
    opens_section: bool,
) -> Sentence:
    """Build the `Sentence` at `joined[start:end]`, its line from `starts` and its
    spans cut from `quoted`."""
    raw = joined[start:end]
    first = start + len(raw) - len(raw.lstrip())
    text = raw.strip()
    line = next(number for offset, number in reversed(starts) if offset <= first)
    spans = tuple(
        (max(a, first) - first, min(b, first + len(text)) - first)
        for a, b in quoted
        if a < first + len(text) and b > first
    )
    return Sentence(line=line, text=text, quoted=spans, opens_section=opens_section)


def words(sentence: Sentence) -> list[str]:
    """Return the words of `sentence`, quoted words and each `CODE_WORD` included."""
    return _WORD.findall(sentence.text)


def _finding(path: Path, line: int, rule_id: str, message: str) -> Finding:
    """Build one proofreading `Finding` at the `SEVERITY` its `rule_id` carries."""
    return Finding(
        tool="proofread",
        severity=SEVERITY[rule_id],
        file=str(path),
        line=line,
        rule_id=rule_id,
        message=message,
    )


def run_on_findings(path: Path, sentence: Sentence) -> list[Finding]:
    """Return a DOC015 finding when `sentence` runs over `RUN_ON_WORDS` words."""
    count = len(words(sentence))
    if count <= RUN_ON_WORDS:
        return []
    return [
        _finding(
            path,
            sentence.line,
            "DOC015",
            f"Run-on sentence: the sentence opening '{sentence.opening()}' runs "
            f"{count} words, and ASD-STE100 sets {RUN_ON_WORDS} as the most for a "
            f"descriptive sentence. Split it into sentences.",
        )
    ]


def clause_comma_findings(path: Path, sentence: Sentence) -> list[Finding]:
    """Return a DOC016 finding for each conjunction joining two clauses with no
    comma before it."""
    out: list[Finding] = []
    for match in _CONJUNCTION.finditer(sentence.text):
        conjunction = match.group(2)
        before = sentence.text[: match.start()].split()
        if not sentence.outside_quotes(match.start(2)) or len(before) < 4:
            continue
        if before[-1].lower() in _PRONOUN_OBJECTS:
            continue
        if not _CLAUSE_AFTER.match(sentence.text, match.end()):
            continue
        out.append(
            _finding(
                path,
                sentence.line,
                "DOC016",
                f"'{before[-1]} {conjunction}' joins two clauses with no comma, in "
                f"the sentence opening '{sentence.opening()}'. Correction: "
                f"'{before[-1]}, {conjunction}'.",
            )
        )
    return out


def _names_its_noun(sentence: Sentence, match: re.Match[str]) -> bool:
    """True when the label, partitive `of` or section heading before `match`
    names the demonstrative's noun."""
    before = sentence.text[: match.start()]
    return bool(_NAMED_BEFORE.search(before)) or (
        sentence.opens_section and not before.strip()
    )


def bare_demonstrative_findings(path: Path, sentence: Sentence) -> list[Finding]:
    """Return a DOC017 finding for each `_BARE_DEMONSTRATIVE` pronoun that names
    no noun."""
    return [
        _finding(
            path,
            sentence.line,
            "DOC017",
            f"'{match.group(0)}' has no noun after '{match.group(1)}', in the "
            f"sentence opening '{sentence.opening()}'. Name the thing it means, as "
            f"in '{match.group(1)} <noun>'.",
        )
        for match in _BARE_DEMONSTRATIVE.finditer(sentence.text)
        if sentence.outside_quotes(match.start())
        and not _names_its_noun(sentence, match)
    ]


def connective_findings(path: Path, sentence: Sentence) -> list[Finding]:
    """Return a DOC018 finding for each of `CONNECTIVES` used twice or more in
    `sentence`."""
    out: list[Finding] = []
    for connective in CONNECTIVES:
        uses = [
            m
            for m in re.finditer(rf"\b{connective}\b", sentence.text, re.I)
            if sentence.outside_quotes(m.start())
        ]
        if len(uses) < 2:
            continue
        out.append(
            _finding(
                path,
                sentence.line,
                "DOC018",
                f"The sentence opening '{sentence.opening()}' uses '{connective}' "
                f"{len(uses)} times and could use better wording: give each clause "
                f"its own sentence.",
            )
        )
    return out


def _names_a_person(text: str) -> bool:
    """True when `text` holds one of `PERSON_NOUNS` or a `_NAMED_PERSON` shape."""
    lowered = {w.lower().strip(_APOSTROPHES) for w in _WORD.findall(text)}
    return bool(lowered & PERSON_NOUNS) or bool(_NAMED_PERSON.search(text))


def _person_count(found: list[Sentence], pattern: re.Pattern[str]) -> int:
    """Count the `pattern` words outside quotes across `found`."""
    return sum(
        1
        for sentence in found
        for m in pattern.finditer(sentence.text)
        if sentence.outside_quotes(m.start())
    )


def person_findings(path: Path, found: list[Sentence]) -> list[Finding]:
    """Return a DOC019 finding per he-word on a first-person page whose sentence,
    and the one before, name no person."""
    if _person_count(found, _FIRST_PERSON) <= _person_count(found, _THIRD_PERSON):
        return []
    out: list[Finding] = []
    previous = ""
    for sentence in found:
        for match in _THIRD_PERSON.finditer(sentence.text):
            if not sentence.outside_quotes(match.start()):
                continue
            if _names_a_person(previous + " " + sentence.text[: match.start()]):
                continue
            word = match.group(0)
            form = FIRST_PERSON_FORM[word.lower()]
            if word[0].isupper():
                form = form[0].upper() + form[1:]
            context = sentence.text[max(0, match.start() - 30) : match.end() + 30]
            out.append(
                _finding(
                    path,
                    sentence.line,
                    "DOC019",
                    f"The page is written in the first person, and '{word}' names its "
                    f"author in '...{context.strip()}...'. Correction: '{form}'.",
                )
            )
        previous = sentence.text
    return out


def scan(path: Path, prose: str) -> list[Finding]:
    """Run DOC015 to DOC019 over `prose`, its quotations excepted."""
    found = [s for s in sentences(prose) if not s.is_quotation()]
    out: list[Finding] = []
    for sentence in found:
        out.extend(run_on_findings(path, sentence))
        out.extend(clause_comma_findings(path, sentence))
        out.extend(bare_demonstrative_findings(path, sentence))
        out.extend(connective_findings(path, sentence))
    out.extend(person_findings(path, found))
    return sorted(out, key=lambda f: (f.line, f.rule_id))
