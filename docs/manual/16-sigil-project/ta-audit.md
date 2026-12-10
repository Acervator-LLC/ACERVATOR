# TA.AUDIT@1

Reference. TA.AUDIT@1 reads one audit line on an indicator module. It answers
with the rank the model chose, when the module defines the name the line
audits. The TA Quant owns it. It is one sigil of
[the sigil project](../16-sigil-project.md).

## What it reads

One input line is one audit, in three fields split by a spaced bar: a citation,
a rank and a url. The citation names one indicator module and the class or
function audited, in the house form `<path>, in <symbol>`. The rank is the one
choice the model makes. The url names the published formula the model read the
module against. No model takes part in the check.

The sigil checks a rank the model chose. It does not compute an indicator or a
formula. The ranks follow `dev_harness/skills/ta-canon/SKILL.md, in RANK EVERY
DEPARTURE`: DIRECTION, then SIGNAL, then CONFIDENCE, then DOCUMENTATION. CLEAN
means the model found no departure.

Tier 1 accepts three fields. The citation must pass the path and symbol rules
of CITE.SYMBOL@3, and the rank and the url hold no space. Tier 2 accepts a path
that the indicators setting matches, a rank that is an output on the card, and
an https url that names a host. The indicators setting is
`src/trading/indicators/*.py`, and another repository names its own. Tier 3
runs the definition search of CITE.SYMBOL@3 on the citation.

TA.AUDIT@1 imports its citation rules and its definition search from
`dev_harness/sigils/citation.py, in data_type_fault` and `in definition_verdict`.
CITE.SYMBOL@3 imports the same two, and that module defines no sigil. A name
counts as defined by the rules on the [CITE.SYMBOL@3 page](cite-symbol.md).

`dev_harness/sigils/ta_audit.py, in _functions_verdict`:

```python
def _functions_verdict(line: str, root: Path) -> tuple[str, str]:
    """Return the rank where `definition_verdict` resolves, else `NOT_GROUNDED`."""
    citation, rank = _fields(line)[:2]
    output, reason = definition_verdict(citation, root)
    return (rank if output == RESOLVED else NOT_GROUNDED), reason
```

## Outputs and flags

| Output | Flag elsewhere | Flag in application source |
| ------ | -------------- | -------------------------- |
| CLEAN | PASS | PASS |
| DIRECTION | FIX | HOLD |
| SIGNAL | FIX | HOLD |
| CONFIDENCE | FIX | FIX |
| DOCUMENTATION | FIX | FIX |
| NOT_GROUNDED | BLOCK | BLOCK |

A rank is the output where all three tiers pass. NOT_GROUNDED is the output
where tier 3 finds no definition. It reads BLOCK, so a rank with no ground
never counts. A line whose chosen rank is NOT_GROUNDED reads NOT_GROUNDED too.

The indicator module the line names decides application source. DIRECTION and
SIGNAL read HOLD when that file sits in application source, and FIX anywhere
else.

`dev_harness/sigils/ta_audit.py, in _fault_file`:

```python
def _fault_file(line: str, root: Path) -> Path | None:
    """Return the module `line` names under `root`, or None if tier 1 refuses it."""
    return named_file(line, root, _data_type_fault, SETTINGS["separator"])
```

The card holds no tool version setting, so
`dev_harness/sigils/core.py, in version_fault` refuses none of its inputs.
[Outputs and flags](../16-sigil-project.md#outputs-and-flags) gives what follows
each flag.

## The command

TA.AUDIT@1 runs as the module `dev_harness.sigils.ta_audit`, in the forms that
[the command](../16-sigil-project.md#the-command) lists. Its test pairs and
sample tree sit in `harness_fixtures/sigil_ta_audit/`.

## Reasons on the card

The card holds no rule list, so it leaves no rule off. Its tiers decide every
verdict. For the citation, tier 1 and tier 3 give the reasons that
[CITE.SYMBOL@3 lists](cite-symbol.md#reasons-on-the-card), and tier 3 gives the
chosen rank where CITE.SYMBOL@3 gives RESOLVED. TA.AUDIT@1 adds these reasons:

| Tier | Verdict | Reason on the card |
| --- | --- | --- |
| tier 1 data type | REJECTED | not three fields: citation, rank and url |
| tier 2 content compatibility | REJECTED | path outside `src/trading/indicators/*.py` |
| tier 2 content compatibility | REJECTED | rank not in outputs |
| tier 2 content compatibility | REJECTED | url is not https |
| tier 2 content compatibility | REJECTED | url names no host |
| tier 3 required processing functions | the chosen rank | the file defines it |
