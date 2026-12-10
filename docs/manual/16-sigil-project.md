# The Sigil Project

Reference. A sigil is a complex function set for one domain, such as Python. It
holds that domain's canonized rules, workflows and restricted outputs as code
built into it, so no skill has to be loaded for each prompt. While a prompt is
processed, the sigil constrains input inference: it refuses an incompatible
input, applies the canonized rules and workflows to a compatible one, and
produces one or more valid outputs. Like a protein or a hormone, a sigil fits
only certain places and performs only its own function there.

Sigils sit under archetypes, the occupation-specific agents, and an archetype's
vernacular is the set of marks that call its sigils. An archetype's mind is
built from its sigils, one per language, in one repeating structure. The aim is
consistent, valid, professional results from prompts that word one objective
differently, with less drift and hallucination. It is not compression, and a
speed gain is secondary.

The project, Sigil-based Vernacular Condensate, is closed.

## The spine

Six things define every sigil.

*Proposed, not present:*

```
the sigil       one per domain, with its edition: PYTHON@1
its socket      the inputs it accepts, read in tiers: data type, then fit with the
                archetype's work, then the processing functions it requires
its canon       the domain's canonized rules, workflows and allowed outputs, as code inside it
its output      one or more outputs that meet the canon, or a refusal that names the tier or rule
its archetype   the occupation it serves; the archetype's mind is the set of its sigils
its mark        the short name in the archetype's vernacular that calls it
```

## What a hosted model allows

A sigil here can constrain what reaches the model, the shape of its call, and
what is accepted from it. It cannot constrain the inference between those
points. Whether that reach is enough for varied prompts to give one valid
result is the question the trial answers.

```
the model's inference     not reachable: in the documentation read, the Claude API
                          constrains token sampling only through a JSON Schema
the socket                reachable: a sigil called as a tool with a strict schema
the input rail            reachable: the prompt hook reads each prompt before the model
                          and can block it or add text beside it
the output rail           reachable: the tool hook can deny a write before it lands
the canon                 reachable: named analyzers run on each output, and a failed
                          rule sends the work back
```

## Measures

The project reads its results on four measures.

*Proposed, not present:*

```
consistency   one objective in many published wordings: how far each arm's outputs differ
validity      the task's hidden tests, such as EvalPlus's, which the sigil never runs;
              and each canon rule as a program check
placement     each sigil's socket table: a known-good and a known-bad input per row
refusal       each refused input names the tier that refused it
```

## Build order

The rows run from the Python canon up to the archetype's mind. Nothing is built
under this design, so every row reads unbuilt.

### Layer 0: the Python canon

| # | Concept | Subsystem | Status |
| --- | ------- | --------- | ------ |
| 1 | every rule the Python canon holds, in one list, each rule with its published source | none | unbuilt |
| 2 | the canonized workflow for a Python change, from request to accepted code, each step with its published source | none | unbuilt |

### Layer 1: the Python Sigil

| # | Concept | Subsystem | Status |
| --- | ------- | --------- | ------ |
| 3 | the socket: the three tiers, and a refusal that names the tier | none | unbuilt |
| 4 | the function set: rows 1 and 2 as code inside the sigil, giving one or more valid outputs | none | unbuilt |

### Layer 2: the prompt path

| # | Concept | Subsystem | Status |
| --- | ------- | --------- | ------ |
| 5 | the input rail: the sigil reads each Python prompt before the model | none | unbuilt |
| 6 | the output rail: each Python write meets the sigil's canon before it lands | none | unbuilt |

### Layer 3: the trial

| # | Concept | Subsystem | Status |
| --- | ------- | --------- | ------ |
| 7 | published tasks in published wordings, run by a plain archetype and by one holding the Python Sigil, paired; power sets the count, and the scoring is fixed and hashed, before the first run | none | unbuilt |

### Layer 4: the archetype's mind, built only after row 7 reads a gain

| # | Concept | Subsystem | Status |
| --- | ------- | --------- | ------ |
| 8 | the Coding Archetype built from its sigils, one per language, in one repeating structure | none | unbuilt |
| 9 | the vernacular: the marks the archetype reads, each calling one sigil | none | unbuilt |

## The sigils in the repository

Twelve sigils sit under `dev_harness/sigils/`, outside this design. They belong
to a separate archetype version, which is not deployed. The write hook runs none
of them, before a write or after it.

After each write of a Python file,
`dev_harness/hooks/archetype_gate.py, in _run_post` prints the archetype
verdict and no sigil line.

```python
    deadline = time.monotonic() + POST_BUDGET_S
    parts = []
    for module in modules:
        _debug_log(f"post: running {module} on {path.name}")
        parts.append(
            _summarize(_run_archetype(module, path, deadline=deadline),
                       module, path))
    if not parts:
        return 0
```

Before a write, `dev_harness/hooks/archetype_gate.py, in _run_pre` refuses the
write only when the archetype finds a new high or critical fault in it. The
hook reads no sigil marker file.

### The sigil pages

Each page states what one sigil reads, its outputs and flags, its command and
its rules. The sections after this list state once what the sigils share. The
nine coding sigils:

- [CODE.LOOP@1](16-sigil-project/code-loop.md)
- [CODE.IMPORT@1](16-sigil-project/code-import.md)
- [CODE.FLOW@1](16-sigil-project/code-flow.md)
- [CODE.VARIABLE@1](16-sigil-project/code-variable.md)
- [CODE.COLLECTION@1](16-sigil-project/code-collection.md)
- [CODE.OPTIMIZE@1](16-sigil-project/code-optimize.md)
- [CODE.TYPE@1](16-sigil-project/code-type.md)
- [CODE.REACH@1](16-sigil-project/code-reach.md)
- [CODE.SECURE@1](16-sigil-project/code-secure.md)

The other three sigils:

- [CODE.DEBUG.PYTHON@1](16-sigil-project/code-debug-python.md)
- [CITE.SYMBOL@3](16-sigil-project/cite-symbol.md)
- [TA.AUDIT@1](16-sigil-project/ta-audit.md)

Three pages cover the coding sigils as a set:

- [Rule run partitioning](16-sigil-project/rule-partition.md)
- [The OCIR cases](16-sigil-project/ocir-cases.md)
- [Which OCIR rows are cases](16-sigil-project/ocir-qualify.md)

### Outputs and flags

Each sigil gives one output for each input line, and each output carries a
flag. `dev_harness/sigils/core.py, in judge` gives both. A refusal at any tier
gives the output REJECTED, which reads BLOCK in every folder. The reason of a
refusal names its tier.

An output reads HOLD only in application source, and only when its reading
holds a merge. Each sigil page names the file that decides it, and states when a
reading holds. Application source is the src and desktop folders and the
main.py file, as `dev_harness/sigils/core.py, in APPLICATION_SOURCE` holds.

`dev_harness/sigils/core.py, in FLAGS` gives each flag its side, its condition
and the rule that follows it:

| Flag | Side | When | What follows |
| ---- | ---- | ---- | ------------ |
| BLOCK | input | a tier 0 refusal of a discipline whose skill omits the owner, a tier 1 or tier 2 refusal, a tier 3 refusal of an installed tool version the card does not hold, or a tier 3 output the card flags BLOCK | the work does not start |
| HOLD | output | a fault in application source code | the merge waits until it is fixed |
| FIX | output | a fault anywhere else, such as a document | the merge proceeds, and the fault is fixed at once |
| OPTIMIZE | output | a named optimization rule fires | the merge proceeds |
| PASS | output | the output is valid | nothing further |

Each card prints the flags its outputs can give, with what follows each. The six
sigils that run ruff add a follow-on rule for each fix class, as
[the ruff run](#the-ruff-run) states. CITE.SYMBOL and CODE.REACH each add one
to FIX, as their pages state.

### The command

Each sigil runs as a command through `dev_harness/sigils/core.py, in main`.
Each sigil page names the module that `<module>` stands for here:

```
python -m dev_harness.sigils.<module> <file>
python -m dev_harness.sigils.<module> --root <folder> <file>
python -m dev_harness.sigils.<module> --gate <file>
python -m dev_harness.sigils.<module> --card
```

The input file holds one input per line. The command skips an empty line and a
line that starts with #, and prints one JSON row for each other line.

The `--root` option names the tree that the inputs name. Without it, the root is
the repository that holds the working folder.

Without `--gate`, the command exits 1 when any input reads a flag other than
PASS. With `--gate`, it exits 1 only when an input reads BLOCK or HOLD.

The `--card` option prints the card as JSON and reads no input.

### The coding input

The nine coding sigils and CODE.DEBUG.PYTHON read one input form, which
`dev_harness/sigils/coding_input.py, in INPUT_FORM` states. One input line names
a Python file, or one def or class in that file. Tiers 1 and 2 come from that
module, the Coding Archetype's input module.

For a def or class, only the findings inside its lines count. Its lines run from
its first decorator to its last line, as
`dev_harness/sigils/coding_input.py, in read_python` gives them.

A construct sigil adds one condition to tier 2: Python's ast module must find a
node of the sigil's construct inside the input's lines. Tier 2 refuses an input
that holds none, and each construct sigil page names its nodes.
`dev_harness/sigils/code_flow.py, in _content_fault` holds the check for the
flow construct, and each construct sigil holds the same check with its own
nodes:

```python
def _content_fault(text: str, root: Path) -> str | None:
    """Return the tier 2 fault of `text`: `locate`'s, else `NO_FLOW`."""
    located = locate(text, root)
    if isinstance(located, str):
        return located
    _, source, (first, last) = located
    has_flow = any(
        isinstance(node, FLOW_NODES) and first <= node.lineno <= last
        for node in ast.walk(ast.parse(source))
    )
    return None if has_flow else NO_FLOW
```

### Tool versions

Each card records the version of each tool it runs. When a tool is missing, or
its installed version differs from the card,
`dev_harness/sigils/core.py, in version_fault` refuses the input at tier 3,
before any tool runs. The reason names the tool, the installed version and the
card's version. The command prints the version of each tool it ran.

### The ruff run

Six sigils run ruff: the five construct sigils and CODE.OPTIMIZE. Each card
records ruff 0.16.0, from `dev_harness/sigils/ruff_rules.py, in RUFF_BUILT`. The
file goes to ruff on standard input, from the folder of the file.

For each rule that fires, ruff's own rule page gives the rule's name, its fix
class, and its published faulty and corrected forms. The rule table on each of
the six sigil pages takes its name, text and fix columns from those pages. A
preview rule fires only with preview rules on.

A construct sigil runs ruff with preview rules on when its list holds a preview
rule. `dev_harness/sigils/code_collection.py, in _ruff_findings` passes that
setting, and each construct sigil holds the same function:

```python
def _ruff_findings(
    source: bytes, folder: Path, rules: tuple[str, ...]
) -> list[tuple[str, int]]:
    """Return each code and line of `rules` for `source` on stdin, run from `folder`; none when `rules` is empty."""
    if not rules:
        return []
    rows = check(source, folder, rules, preview=bool(PREVIEW))
    return [(row.code, row.line) for row in rows]
```

A construct sigil gives CLEAN when no rule on its list fires. Otherwise it gives
FINDINGS, which carries the rule id, the rule name, the line, the fix class and
both published forms of each finding.

The card of each of the six adds the follow-on rule of each fix class to what
follows its HOLD, FIX or OPTIMIZE flag, from
`dev_harness/sigils/fix_class.py, in FOLLOW_ON`. For a rule of fix class
always, the follow-on applies ruff's fix where ruff marks it safe, and reads the
file again. For fix class sometimes, it does the same where ruff offers a safe
fix for that line. A rule of fix class none becomes a task, with its published
corrected form.

`python -m dev_harness.sigils.fix_class` applies the safe fixes to a copy of the
file, and writes the named file only with `--write`.

### The construct scope

Five of the nine read one construct each: CODE.LOOP, CODE.IMPORT,
CODE.COLLECTION, CODE.FLOW and CODE.VARIABLE. None holds a list of ruff rules
of its own. Each takes the ruff rules that the construct scope places on its
construct and that the Python discipline houses under one of its
characteristics. A rule sits on a construct where its own published faulty
example raises its finding on that construct.
`dev_harness/sigils/construct_scope.py, in owners` climbs from the finding's
node to the first node that a construct sigil reads. One command writes the
scope beside the sigils, and each sigil reads it when it loads:

```
python -m dev_harness.sigils.construct_scope
```

`dev_harness/sigils/construct_rules.py, in take` also marks the rules that hold
a merge. A rule holds a merge when its code starts with PLE, the pylint error
class, or when it is F821, F822 or F823. These three are the pyflakes rules for
an undefined name, an undefined export and an undefined local, and each card
lists them in its undefined_names setting.

```python
    holding = tuple(
        code
        for code in rules
        if code.startswith(ERROR_CLASS) or code in UNDEFINED_NAMES
    )
    optimizing = tuple(code for code in rules if code in TYPING_ONLY_IMPORTS)
```

CLEAN reads PASS. FINDINGS reads HOLD only when the file the input line names
sits in application source and a rule that holds a merge fires. Every other
finding reads FIX.

### The tool scope

The other four hold the rules of named tools: CODE.OPTIMIZE holds ruff's,
CODE.TYPE holds mypy's and pyright's, CODE.SECURE holds bandit's and semgrep's,
and CODE.REACH holds vulture's. A tool sigil holds each rule in its tool's
scope that the Python discipline houses under one of the characteristics its
card names. CODE.LOOP, CODE.TYPE and CODE.SECURE hold their rules of their own
the same way, so each runs such a rule only while a discipline houses it.

`dev_harness/sigils/construct_rules.py, in hold`:

```python
def hold(
    tool: str, rules: Iterable[str], named: Sequence[str], characteristics: Sequence[str]
) -> Held:
    """Return the `Held` scope `rules` of `tool` that the `named` disciplines house under `characteristics`."""
    _check_named(named, characteristics)
    held: list[str] = []
    left: dict[str, str] = {}
    for rule in rules:
        why = why_left(tool, rule, named, characteristics)
        if why is None:
            held.append(rule)
        else:
            left[rule] = why
    return Held(tool, tuple(named), tuple(characteristics), tuple(held), left)
```

### Rules left off

The card's left setting names each scope rule that the card does not hold, with
the reason that `dev_harness/sigils/construct_rules.py, in why_left` gives:

```python
def why_left(
    tool: str, rule: str, named: Sequence[str], characteristics: Sequence[str]
) -> str | None:
    """Return why no `named` discipline houses `tool` rule `rule` under one of `characteristics`, or None when one does."""
    places = _housed().get((tool, rule), ())
    if any(name in named and found in characteristics for name, found in places):
        return None
    if places:
        return NOT_NAMED.format(housing=_housing_text(places))
    return _unplaced().get((tool, rule), UNHOUSED)
```

The reason is the rule's row in unplaced.json, the discipline and
characteristics that house the rule, or why the house holds no row for it. The
house, `dev_harness/disciplines/`, holds only the rules that the Coding
Archetype or a sigil runs. A sigil page that lists rules its card does not run
groups them by reason. On a construct sigil page, a reason can also come from
the construct scope: the rule sits on another construct, or on none.
