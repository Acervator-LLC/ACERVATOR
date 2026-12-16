"""DocsArchetype reads markdown through proselint, vale, jscpd and its own
structure, story, cover, credential and `proofread` rules."""

# ruff: noqa: S603
from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from collections.abc import Callable
from functools import partial
from pathlib import Path
from typing import Optional

from dev_harness.harness import web_analyzers
from dev_harness.harness.report import (
    REPO_ROOT,
    ArchetypeReport,
    Finding,
    cli_exit,
    duplication_scope,
    refuse_silent_failure,
    scan_rule_modules,
)
from dev_harness.harness.rules import proofread

__all__ = ["ArchetypeReport", "DocsArchetype", "Finding", "main"]


# proselint check families scored high, whatever severity proselint gave them.
_PROSELINT_HIGH_FAMILIES = {
    "security",  # credentials-in-docs class
}


def _normalize_proselint_severity(check: str) -> str:
    """Return high for a `_PROSELINT_HIGH_FAMILIES` check and low for every other."""
    if any(check.startswith(f) for f in _PROSELINT_HIGH_FAMILIES):
        return "high"
    return "low"


# House-style families, scored low whatever level vale gave them.
_VALE_STYLE_FAMILIES = ("write-good.",)

# Proofreading checks: high once a check's count over docs/ reads zero, else medium.
_VALE_PROOFREAD_SEVERITY = {
    "Vale.Spelling": "medium",
    "write-good.Illusions": "medium",
    "Proofread.Its": "high",
}


def _normalize_vale_severity(check: str, level: str) -> str:
    """Return the `_VALE_PROOFREAD_SEVERITY` of `check`, low for a style family,
    else medium at most."""
    if check in _VALE_PROOFREAD_SEVERITY:
        return _VALE_PROOFREAD_SEVERITY[check]
    if check.startswith(_VALE_STYLE_FAMILIES):
        return "low"
    return {"error": "medium", "warning": "medium", "suggestion": "low"}.get(
        level, "low"
    )


# The labels `api_logger._SENSITIVE_LABEL` masks in the application's own logs.
_CREDENTIAL_LABEL = (
    r"api[_-]?key|access[_-]?key|secret[_-]?key|private[_-]?key"
    r"|secret|password|passphrase|token|signature|authorization|credential"
)

# `api_logger._redact` prints 20 characters of a value it leaves unmasked.
_CREDENTIAL_VALUE_CHARS = 20

# The characters a base64, hex or URL-safe credential value is written in.
_CREDENTIAL_CHARS = r"A-Za-z0-9+/=._\-"

# One (shape, pattern) row per credential form, most specific first. Every
# pattern names the matched secret `value`.
_CREDENTIAL_SHAPES: tuple[tuple[str, re.Pattern[str]], ...] = (
    (
        "a private key block",
        re.compile(
            r"-----BEGIN (?:[A-Z]+ )*PRIVATE KEY-----"
            rf"[\s\\n]+(?P<value>[A-Za-z0-9+/=]{{{_CREDENTIAL_VALUE_CHARS},}})"
        ),
    ),
    (
        "a bearer token",
        re.compile(
            rf"(?i)\bbearer\s+(?P<value>[{_CREDENTIAL_CHARS}]"
            rf"{{{_CREDENTIAL_VALUE_CHARS},}})"
        ),
    ),
    (
        "a Coinbase key name",
        re.compile(
            r"organizations/(?P<value>[0-9a-fA-F][0-9a-fA-F-]{19,})"
            r"/apiKeys/[0-9a-fA-F-]{20,}"
        ),
    ),
    (
        "a hex private key",
        re.compile(r"(?i)(?<![0-9a-z])0x(?P<value>[0-9a-f]{64})(?![0-9a-z])"),
    ),
    (
        "a connection string carrying a password",
        re.compile(r"\b[a-z][a-z0-9+.\-]*://[^\s/:@]+:(?P<value>[^\s/@]+)@"),
    ),
    (
        "a labelled secret",
        re.compile(
            rf"(?i)(?<![A-Za-z0-9])(?:[a-z0-9]+[_-])?(?:{_CREDENTIAL_LABEL})"
            rf"(?![A-Za-z])\s*[=:]\s*[\"']?(?P<value>"
            rf"(?=[{_CREDENTIAL_CHARS}]*[0-9])(?=[{_CREDENTIAL_CHARS}]*[A-Za-z])"
            rf"[{_CREDENTIAL_CHARS}]{{{_CREDENTIAL_VALUE_CHARS},}})"
        ),
    ),
)

# A stand-in rather than a secret, including `api_logger.REDACTED` and the
# `0xYOUR_PRIVATE_KEY` of `contracts/deploy.py`.
_CREDENTIAL_PLACEHOLDER = re.compile(
    r"(?i)your|example|sample|dummy|fake|placeholder|redact|changeme"
    r"|insert|paste|todo|xxxx|^[.*x_\-]+$"
)


# Fenced blocks (``` / ~~~) and inline code spans (`...`).
_FENCE_RE = re.compile(r"^\s*(```|~~~)")
_INLINE_CODE_RE = re.compile(r"`[^`\n]*`")
# A blockquote line carries a quotation, not prose this archetype reviews.
_QUOTE_RE = re.compile(r"^\s{0,3}>")
# One heading pattern, shared by DOC005 and DOC013.
_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")


def _strip_markdown_code(text: str, inline: str = " ") -> str:
    """Return `text` with each `_FENCE_RE` block line blanked and each
    `_INLINE_CODE_RE` span turned to `inline`, line count kept."""
    out: list[str] = []
    in_fence = False
    for line in text.split("\n"):
        if _FENCE_RE.match(line):
            in_fence = not in_fence
            out.append("")
            continue
        out.append("" if in_fence else _INLINE_CODE_RE.sub(inline, line))
    return "\n".join(out)


def _blank_quotes(text: str) -> str:
    """Blank every blockquote line of `text`, keeping its line count.

    `_QUOTE_RE` matches the line, so no proselint or vale finding lands on a
    quotation.
    """
    return "\n".join("" if _QUOTE_RE.match(line) else line for line in text.split("\n"))


def _prose_text(text: str, code: str = "") -> str:
    """Return `text` with blockquotes and `proofread.blank_non_prose` regions
    blanked, and code turned to `code`."""
    inline = f" {code} " if code else " "
    return proofread.blank_non_prose(
        _blank_quotes(_strip_markdown_code(text, inline)), code
    )


class DocsArchetype:
    """Runs each of `tools` over a markdown target and returns one `ArchetypeReport`."""

    name = "documentation_quality"
    version = "1.4"
    tools = (
        "proselint",
        "vale",
        "jscpd",
        "structure",
        "contents",
        "story",
        "updates",
        "cover",
        "credentials",
        "proofread",
    )
    calibration_name = "docs"

    def load_calibration(self) -> str:
        from dev_harness.harness.calibrations import load

        return load(self.calibration_name)

    _DIATAXIS_KEYWORDS = re.compile(
        r"\b(Tutorial|How[- ]?to|Reference|Explanation)\b", re.IGNORECASE
    )

    def review(self, target: Path) -> ArchetypeReport:
        target = Path(target).resolve()
        report = ArchetypeReport(target=str(target))
        if not target.exists():
            report.errors.append(f"target not found: {target}")
            report.falsification = self._build_falsification(report)
            return report

        files = self._enumerate(target)
        pdfs = self._enumerate_pdfs(target)
        if not files and not pdfs:
            report.errors.append(f"no markdown/text/pdf files at: {target}")
            report.falsification = self._build_falsification(report)
            return report

        # `scanned` stays False on both returns above, so an empty report
        # cannot answer passed=True.
        report.scanned = True

        runners: list[tuple[str, Callable[[], tuple[list[Finding], str]]]] = []
        if files:
            runners += [
                ("proselint", partial(self._run_proselint, files)),
                ("vale", partial(self._run_vale, files)),
                ("jscpd", partial(self._run_jscpd, target, files)),
                ("structure", partial(self._run_structure, files)),
                ("story", partial(self._run_story, files)),
                ("updates", partial(self._run_updates, files)),
                ("cover", partial(self._run_cover, files)),
                ("credentials", partial(self._run_credentials, files)),
                ("proofread", partial(self._run_proofread, files)),
            ]
        if pdfs:
            runners.append(("contents", partial(self._run_contents, pdfs)))
        for tool_name, runner in runners:
            try:
                findings, status = runner()
                report.findings.extend(findings)
                report.tool_availability[tool_name] = status
            except FileNotFoundError:
                report.tool_availability[tool_name] = "missing"
                report.errors.append(f"{tool_name}: not installed")
            except subprocess.TimeoutExpired:
                report.tool_availability[tool_name] = "error"
                report.errors.append(f"{tool_name}: timed out")
            except Exception as e:
                report.tool_availability[tool_name] = "error"
                report.errors.append(f"{tool_name}: {type(e).__name__}: {e}")

        if files:
            scan_rule_modules(
                report,
                target,
                (
                    ("scaffolding", "dev_harness.harness.rules.scaffolding"),
                    ("hallucination", "dev_harness.harness.rules.hallucination"),
                ),
                (".md", ".txt"),
                files=files,
            )

        report.falsification = self._build_falsification(report)
        return report

    def _build_falsification(self, report: ArchetypeReport) -> str:
        """State the concrete conditions under which this docs report is wrong."""
        ok_tools = [t for t, s in report.tool_availability.items() if s == "ok"]
        missing = [t for t, s in report.tool_availability.items() if s == "missing"]
        parts = [
            "This documentation report is wrong if:",
            f"(a) any tool marked 'ok' ({', '.join(ok_tools) or 'none'}) "
            "produced non-parseable output that the archetype silently dropped;",
            f"(b) the target file/dir {report.target!r} was modified after review;",
            "(c) the Diataxis-mode signal in the doc's opening 500 chars was "
            "phrased in a way the regex missed (e.g., 'walkthrough' instead of "
            "'tutorial');",
            "(d) proselint's rule set was configured differently at review time "
            "than at re-verification time (e.g., ~/.proselintrc changed);",
        ]
        if missing:
            parts.append(
                f"(e) any tool marked 'missing' was in fact installed and "
                f"reachable at review time ({', '.join(missing)}); Vale in "
                "particular would materially widen recall on Google/Microsoft "
                "style compliance."
            )
        parts.append(
            f"(f) any of the {len(report.findings)} listed findings is a "
            "false positive when re-read by a human editor."
        )
        parts.append(
            "(g) DOC013 is wrong if the first contents row of README.md is not "
            "the cover page, if load_manual stops naming a cover, or if a page "
            "whose folder holds no README.md and 04-manual-parts.md is a cover; "
            "in each case the rule reports nothing and its silence is not a pass."
        )
        parts.append(
            "(h) DOC014 is wrong if a credential is written in a shape no row of "
            "_CREDENTIAL_SHAPES names, if its value is shorter than "
            f"{_CREDENTIAL_VALUE_CHARS} characters, or if it carries a word "
            "_CREDENTIAL_PLACEHOLDER matches; in each case the rule reports "
            "nothing and its silence is not a pass."
        )
        parts.append(
            "(i) DOC015 to DOC019 are wrong if proofread.sentences ends a "
            "sentence where no full stop ends it or joins two sentences, if a "
            "he-word's person is named before the sentence ahead of it, or if a "
            "clause after a conjunction opens on a subject proofread does not "
            "read; in each case the rule reports nothing and its silence is not "
            "a pass."
        )
        parts.append(
            "(j) a Vale.Spelling finding is wrong if its word is a product term "
            "the Acervator vocabulary under .vale/styles/config/vocabularies/ "
            "does not yet hold."
        )
        return " ".join(parts)

    # Captured transcripts, not authored documentation, so their prose is
    # not policed.
    _EXCLUDED_SEGMENTS = (
        "/raw/peer_reviewer_",
        "/raw_v2/peer_reviewer_",
        "/gui_raw/peer_reviewer_",
        "/docs_raw/peer_reviewer_",
    )

    def _is_excluded(self, path: Path) -> bool:
        posix = path.as_posix()
        return any(seg in posix for seg in self._EXCLUDED_SEGMENTS)

    def _enumerate(self, target: Path) -> list[Path]:
        if target.is_file():
            return [target] if target.suffix.lower() != ".pdf" else []
        files = sorted(list(target.rglob("*.md")) + list(target.rglob("*.txt")))
        return [p for p in files if not self._is_excluded(p)]

    def _enumerate_pdfs(self, target: Path) -> list[Path]:
        """Return the PDFs `_run_contents` reads under `target`."""
        if target.is_file():
            return [target] if target.suffix.lower() == ".pdf" else []
        return [p for p in sorted(target.rglob("*.pdf")) if not self._is_excluded(p)]

    def _run_contents(self, pdfs: list[Path]) -> tuple[list[Finding], str]:
        """Report every contents row of each PDF that misses its page or repeats a tab.

        `written_toc_misses` reads the rows off the contents page and runs
        `toc_row_miss`; `repeated_tab_rows` reads the same rows and reports a tab
        named by two sections. Both are `build_product_manual`'s own checks.
        """
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from tools.build_product_manual import (
            DEFAULT_DOCS_DIR,
            repeated_tab_rows,
            written_toc_misses,
        )

        findings: list[Finding] = []
        unread: list[str] = []
        for pdf in pdfs:
            rows, misses = written_toc_misses(pdf)
            if not rows:
                unread.append(pdf.name)
                continue
            _, repeats = repeated_tab_rows(pdf, DEFAULT_DOCS_DIR)
            findings.extend(
                Finding(
                    tool="contents",
                    severity="high",
                    file=str(pdf),
                    line=0,
                    rule_id=rule_id,
                    message=message,
                )
                for rule_id, group in (("DOC006", misses), ("DOC011", repeats))
                for message in group
            )
        if unread:
            return findings, f"unread: no contents rows in {', '.join(unread)}"
        return findings, "ok"

    # `parse_markdown` kinds the cover's declared role does not carry. `heading`
    # is split by level instead, so the title survives and a section does not.
    _BODY_ONLY_KINDS = ("table", "image", "code", "diagram", "bullet")
    _TITLE_LEVEL = 1

    def _run_cover(self, files: list[Path]) -> tuple[list[Finding], str]:
        """Report every block of a cover page that is not its title or epigraph.

        `load_manual` names the cover, and `README.md` declares that row carries
        the title and the epigraph, so a folder `load_manual` refuses declares no
        cover and yields nothing.
        """
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from tools.build_product_manual import (
            MANIFEST_FILE,
            PART_LIST_FILE,
            load_manual,
        )

        findings: list[Finding] = []
        for f in files:
            folder = f.parent
            if not all(
                (folder / name).is_file() for name in (MANIFEST_FILE, PART_LIST_FILE)
            ):
                continue
            try:
                manual = load_manual(folder, folder)
            except (FileNotFoundError, ValueError, OSError, KeyError, IndexError):
                continue
            if manual.cover.path.resolve() != f.resolve():
                continue
            findings.extend(self._cover_findings(f, MANIFEST_FILE))
        return findings, "ok"

    def _cover_findings(self, page: Path, manifest_name: str) -> list[Finding]:
        """Return one DOC013 per section of `page`, plus one for earlier body blocks.

        A section is a `parse_markdown` heading below `_TITLE_LEVEL`, and
        `_HEADING_RE` gives the line each heading sits on.
        """
        from tools.build_product_manual import parse_markdown

        text = page.read_text(encoding="utf-8", errors="replace")
        lines: dict[str, int] = {}
        for number, line in enumerate(text.split("\n"), start=1):
            match = _HEADING_RE.match(line)
            if match:
                lines.setdefault(match.group(2).strip(), number)
        place = (
            f"{manifest_name}'s first contents row declares this page carries the "
            f"title and the epigraph, and the contents print straight after it. "
            f"Move it to the part file its own part names."
        )
        findings: list[Finding] = []
        strays: list[str] = []
        for block in parse_markdown(text):
            if block.kind == "heading" and block.level > self._TITLE_LEVEL:
                findings.append(
                    Finding(
                        tool="cover",
                        severity="high",
                        file=str(page),
                        line=lines.get(block.text.strip(), 0),
                        rule_id="DOC013",
                        message=(
                            f"The cover page carries body material: the section "
                            f"{block.text.strip()!r}. {place}"
                        ),
                    )
                )
            elif not findings and block.kind in self._BODY_ONLY_KINDS:
                strays.append(block.kind)
        if strays:
            findings.append(
                Finding(
                    tool="cover",
                    severity="high",
                    file=str(page),
                    line=1,
                    rule_id="DOC013",
                    message=(
                        f"The cover page carries body material before its first "
                        f"section: {', '.join(strays)}. {place}"
                    ),
                )
            )
        return findings

    def _run_credentials(self, files: list[Path]) -> tuple[list[Finding], str]:
        """Report every credential written into one of `files`, one per secret.

        Each page is read whole, fenced blocks included, because a pasted
        credential usually sits in one. `_credential_findings` matches
        `_CREDENTIAL_SHAPES` and drops a `_CREDENTIAL_PLACEHOLDER` value.
        """
        findings: list[Finding] = []
        for f in files:
            findings.extend(
                self._credential_findings(
                    f, f.read_text(encoding="utf-8", errors="replace")
                )
            )
        return findings, "ok"

    def _credential_findings(self, page: Path, text: str) -> list[Finding]:
        """Return one DOC014 per credential in `text`, naming its shape only.

        A match overlapping one already reported is skipped, so a secret two
        shapes both name yields one finding. The secret never reaches the
        message, which this repository being public requires.
        """
        claimed: list[tuple[int, int]] = []
        findings: list[Finding] = []
        for shape, pattern in _CREDENTIAL_SHAPES:
            for match in pattern.finditer(text):
                if _CREDENTIAL_PLACEHOLDER.search(match.group("value")):
                    continue
                if any(
                    match.start() < end and start < match.end()
                    for start, end in claimed
                ):
                    continue
                claimed.append((match.start(), match.end()))
                findings.append(
                    Finding(
                        tool="credentials",
                        severity="high",
                        file=str(page),
                        line=text.count("\n", 0, match.start()) + 1,
                        rule_id="DOC014",
                        message=(
                            f"This page carries {shape}. A documentation page in "
                            f"a public repository must not hold a credential: "
                            f"delete it from the page and rotate the secret at "
                            f"the venue."
                        ),
                    )
                )
        return findings

    def _run_updates(self, files: list[Path]) -> tuple[list[Finding], str]:
        """Report every per-tab page whose dated update headings run backwards.

        `backward_update_rows` reads the dates through `story.entries`, the reader
        `DOC007` runs, so one parser serves the chronicle and the per-tab pages.
        """
        if str(REPO_ROOT) not in sys.path:
            sys.path.insert(0, str(REPO_ROOT))
        from tools.build_product_manual import backward_update_rows, update_entries

        pages = [
            f
            for f in files
            if update_entries(f.read_text(encoding="utf-8", errors="replace"))
        ]
        findings = [
            Finding(
                tool="updates",
                severity="high",
                file=str(page),
                line=row,
                rule_id="DOC012",
                message=message,
            )
            for page in pages
            for row, message in [(0, m) for m in backward_update_rows(page)]
        ]
        return findings, "ok"

    @staticmethod
    def _module_absent(proc: subprocess.CompletedProcess, tool: str) -> bool:
        """True when `python -m <tool>` failed because the module is gone.

        v3.24.34 (C43 follow-on). An absent module does NOT raise
        FileNotFoundError — stdout is EMPTY and the return code is
        non-zero, so `_run_proselint`'s output loop simply iterated
        nothing and the function returned "ok". Uninstalling proselint
        made this archetype report a clean prose review it never ran.

        NOTE: third copy of this check (see
        coding_archetype._module_absent and gui_archetype). Consolidation
        into one shared helper is docketed — a cross-module refactor does
        not belong mid-cascade.
        """
        if proc.returncode == 0:
            return False
        return f"No module named {tool}" in (proc.stderr or "")

    @staticmethod
    def _blanked_copy(source: Path) -> Optional[Path]:
        """Return a temporary copy of `source` holding only its prose, or None when
        `tempfile` cannot write one."""
        try:
            text = proofread.blank_quoted(
                _prose_text(source.read_text(encoding="utf-8", errors="replace"))
            )
            handle, name = tempfile.mkstemp(suffix=".md", prefix="docs_archetype_")
            os.close(handle)
            copy = Path(name)
            copy.write_text(text, encoding="utf-8")
        except OSError:
            return None
        return copy

    def _run_proselint(self, files: list[Path]) -> tuple[list[Finding], str]:
        """Invoke proselint per-file, parse its text output.

        proselint 0.16.0 ignores --output-format=json (regression) and
        always emits the 'full' text format: <file>:<line>:<col>: <check>: <msg>
        We parse that format directly rather than fight the tool.
        """
        findings: list[Finding] = []
        # <file>:<line>:<col>: <check_id>: <message>
        line_pat = re.compile(
            r"^(?P<file>.+?):(?P<line>\d+):(?P<col>\d+):\s+"
            r"(?P<check>[A-Za-z0-9_.]+):\s+(?P<msg>.+)$"
        )
        for f in files:
            tmp = self._blanked_copy(f)
            target = tmp or f
            proc = subprocess.run(
                [sys.executable, "-m", "proselint", "check", str(target)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                # proselint opens the file with the locale encoding; under
                # cp1252 a UTF-8 quote made it exit 0 printing nothing.
                env={**os.environ, "PYTHONUTF8": "1"},
                timeout=120,
            )
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            if self._module_absent(proc, "proselint"):
                return [], "missing"
            refuse_silent_failure(proc, "proselint")
            for raw_line in proc.stdout.splitlines():
                m = line_pat.match(raw_line)
                if not m:
                    continue
                check = m.group("check")
                findings.append(
                    Finding(
                        tool="proselint",
                        # proselint's text format doesn't carry severity;
                        # normalize by check-family only.
                        severity=_normalize_proselint_severity(check),
                        file=str(f),
                        line=int(m.group("line")),
                        rule_id=check,
                        message=m.group("msg"),
                    )
                )
        return findings, "ok"

    @staticmethod
    def _vale_suggestions(vale_bin: str, alert: dict) -> list[str]:
        """Return the `vale fix` spellings for `alert` that tie for the highest
        `difflib` ratio against its word."""
        import difflib

        proc = subprocess.run(
            [vale_bin, "fix", json.dumps(alert)],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        refuse_silent_failure(proc, "vale fix")
        word = alert.get("Match", "").lower()
        ratios = {
            spelling: difflib.SequenceMatcher(None, word, spelling.lower()).ratio()
            for spelling in json.loads(proc.stdout).get("suggestions") or []
        }
        best = max(ratios.values(), default=0.0)
        return sorted(s for s, ratio in ratios.items() if ratio == best)

    def _vale_correction(
        self, vale_bin: str, alert: dict, cache: dict[str, list[str]]
    ) -> list[str]:
        """Return the corrections the `Action` of `alert` gives, empty when it
        gives none."""
        action = alert.get("Action") or {}
        params = action.get("Params") or []
        match = alert.get("Match", "")
        if action.get("Name") == "replace" and params:
            return [params[0]]
        if action.get("Name") == "edit" and params[:1] == ["truncate"]:
            return [match.split(params[1])[0]] if len(params) > 1 else []
        if action.get("Name") == "suggest":
            if match not in cache:
                cache[match] = self._vale_suggestions(vale_bin, alert)
            return cache[match]
        return []

    def _run_vale(self, files: list[Path]) -> tuple[list[Finding], str]:
        vale_bin = shutil.which("vale")
        if vale_bin is None:
            raise FileNotFoundError("vale not on PATH")
        findings: list[Finding] = []
        suggestions: dict[str, list[str]] = {}
        for f in files:
            tmp = self._blanked_copy(f)
            target = tmp or f
            proc = subprocess.run(
                # vale resolves `.vale.ini` against the current directory.
                [vale_bin, "--output=JSON", str(target)],
                cwd=str(REPO_ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=120,
            )
            if tmp is not None:
                tmp.unlink(missing_ok=True)
            # vale reports a runtime error as JSON on stderr and leaves
            # stdout empty, which the check below would read as clean.
            refuse_silent_failure(proc, "vale")
            if not proc.stdout.strip():
                continue
            try:
                data = json.loads(proc.stdout)
            except json.JSONDecodeError:
                continue
            # vale JSON: {"path/to/file.md": [{"Check": "Google.Passive", "Line": N, "Severity": "warning", "Message": "..."}]}
            for _, alerts in data.items():
                for alert in alerts:
                    check = alert.get("Check", "unknown")
                    level = alert.get("Severity", "warning").lower()
                    message = alert.get("Message", "")
                    corrections = self._vale_correction(vale_bin, alert, suggestions)
                    if corrections:
                        quoted = " or ".join(f"'{c}'" for c in corrections)
                        message = f"{message} Correction: {quoted}."
                    findings.append(
                        Finding(
                            tool="vale",
                            severity=_normalize_vale_severity(check, level),
                            file=str(f),
                            line=alert.get("Line", 0),
                            rule_id=check,
                            message=message,
                        )
                    )
        return findings, "ok"

    @staticmethod
    def _run_proofread(files: list[Path]) -> tuple[list[Finding], str]:
        """Run `proofread.scan` over each of `files`, its code read as
        `proofread.CODE_WORD`."""
        findings = [
            finding
            for f in files
            for finding in proofread.scan(
                f,
                _prose_text(
                    f.read_text(encoding="utf-8", errors="replace"),
                    proofread.CODE_WORD,
                ),
            )
        ]
        return findings, "ok"

    @staticmethod
    def _run_jscpd(target: Path, files: list[Path]) -> tuple[list[Finding], str]:
        """Report the passages `files` repeat on another page.

        `duplication_scope` widens the run to the first-level directory
        holding `target`, and `web_analyzers.run_jscpd` keeps only the
        clones naming a page in `files`.
        """
        pages = [page for page in files if page.suffix == ".md"]
        if not pages:
            return [], "ok"
        return web_analyzers.run_jscpd(duplication_scope(target, "*.md"), pages)

    def _run_structure(self, files: list[Path]) -> tuple[list[Finding], str]:
        findings: list[Finding] = []
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            # H1 check: file should have exactly one H1 near the top
            h1s = re.findall(r"^# +\S.*$", text, re.MULTILINE)
            if not h1s:
                findings.append(
                    Finding(
                        tool="structure",
                        severity="medium",
                        file=str(f),
                        line=1,
                        rule_id="DOC001",
                        message="No H1 heading (single '# Title' line) found; the doc has no anchor.",
                    )
                )
            elif len(h1s) > 1:
                findings.append(
                    Finding(
                        tool="structure",
                        severity="low",
                        file=str(f),
                        line=1,
                        rule_id="DOC002",
                        message=f"Multiple H1 headings ({len(h1s)}). Conventional Markdown uses one H1 as title.",
                    )
                )
            # Duplicate-heading check (DOC005) — added 2026-07-24
            # Parse every heading (H1-H6) and flag any repeated text.
            heading_lines: list[tuple[int, str]] = []
            for i, line in enumerate(text.splitlines(), start=1):
                m = _HEADING_RE.match(line)
                if m:
                    heading_lines.append((i, m.group(2).strip().lower()))
            seen: dict[str, int] = {}
            for line_no, htext in heading_lines:
                if htext in seen:
                    findings.append(
                        Finding(
                            tool="structure",
                            severity="high",
                            file=str(f),
                            line=line_no,
                            rule_id="DOC005",
                            message=(
                                f"Duplicate heading text {htext!r} (also appears "
                                f"at line {seen[htext]}). Breaks TOC generation "
                                f"and reader navigation."
                            ),
                        )
                    )
                else:
                    seen[htext] = line_no
            # Diataxis-mode signal in first 500 chars
            head = text[:500]
            if not self._DIATAXIS_KEYWORDS.search(head):
                findings.append(
                    Finding(
                        tool="structure",
                        severity="low",
                        file=str(f),
                        line=1,
                        rule_id="DOC003",
                        message=(
                            "No Diataxis-mode signal in the document's opening 500 chars "
                            "(Tutorial / How-to / Reference / Explanation). "
                            "Consider stating the doc's mode explicitly."
                        ),
                    )
                )
            # Empty file guard
            if not text.strip():
                findings.append(
                    Finding(
                        tool="structure",
                        severity="high",
                        file=str(f),
                        line=1,
                        rule_id="DOC004",
                        message="Document is empty or whitespace-only.",
                    )
                )
        return findings, "ok"

    def _run_story(self, files: list[Path]) -> tuple[list[Finding], str]:
        """Run the Storyteller subtype over the declared story documents in files.

        A file `story.is_story` accepts but `story.unread_reasons` names is
        reported unread, never ok.
        """
        from dev_harness.harness.rules import story

        findings: list[Finding] = []
        unread: list[str] = []
        for f in files:
            text = f.read_text(encoding="utf-8", errors="replace")
            if not story.is_story(text):
                continue
            reasons = story.unread_reasons(text)
            if reasons:
                unread.append(f"{f.name} ({'; '.join(reasons)})")
            findings.extend(
                Finding(
                    tool=rf.tool,
                    severity=rf.severity,
                    file=rf.file,
                    line=rf.line,
                    rule_id=rf.rule_id,
                    message=rf.message,
                )
                for rf in story.scan(f, text)
            )
        if unread:
            return findings, f"unread: {', '.join(unread)}"
        return findings, "ok"


def main(argv: list[str] | None = None) -> int:
    argv = argv if argv is not None else sys.argv[1:]
    if not argv or argv[0] in ("-h", "--help"):
        print("usage: python -m dev_harness.harness.docs_archetype <path>")
        print(
            "       reviews Markdown/text docs with proselint, vale, jscpd"
            " and the archetype's own rules"
        )
        print("       jscpd reports a passage repeated on another page")
        return 2
    target = Path(argv[0])
    report = DocsArchetype().review(target)
    print(json.dumps(report.to_dict(), indent=2))
    return cli_exit(report)


if __name__ == "__main__":
    sys.exit(main())
