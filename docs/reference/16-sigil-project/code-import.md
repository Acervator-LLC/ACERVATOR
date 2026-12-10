# CODE.IMPORT@1

Reference. CODE.IMPORT@1 reads the import statements in one Python file
against the 25 ruff rules it can run. The Coding Archetype owns it. It is one sigil of
[the sigil project](../16-sigil-project.md).

## Function and disciplines

CODE.IMPORT@1 reads each import statement for an import that fails, slows the
start, hides the name it binds, or departs from Python's ordering, naming and
typing practice. It draws on the Python discipline, under four characteristics:
conventions, performance efficiency, reliability and typing. Its rules are the
ruff rules that [the construct scope](../16-sigil-project.md#the-construct-scope)
places on the import construct, of those the discipline houses under these
characteristics.

`dev_harness/sigils/code_import.py, in TAKEN`:

```python
DISCIPLINES = ("python",)
CHARACTERISTICS = ("conventions", "performance-efficiency", "reliability", "typing")
TAKEN = take("import", DISCIPLINES, CHARACTERISTICS)
```

## What it reads

CODE.IMPORT@1's tier 2 accepts an input only when Python's ast module finds an
import or from-import statement in the input's lines.
[The coding input](../16-sigil-project.md#the-coding-input) states the rest of
tiers 1 and 2.

`dev_harness/sigils/code_import.py, in IMPORT_NODES`:

```python
IMPORT_NODES = (ast.Import, ast.ImportFrom)
NO_IMPORT = "no import or from-import statement"
```

Tier 3 runs ruff on the 25 rules the card can run, of those that
[the selection](rule-partition.md#the-selection-each-sigil-runs) keeps for the
input. Each of the 25 needs an import statement, and tier 2 refuses an input
without one, so every input it accepts selects all 25. No rule of CODE.IMPORT@1
is a preview rule, so it runs ruff with preview rules off.

## Outputs and flags

On CODE.IMPORT@1, no rule holds a merge, so no finding reads HOLD.

OPTIMIZABLE reads OPTIMIZE in every folder, with the fields of FINDINGS, when
only TC001, TC002 or TC003 fires. These are the ruff rules for an import that
only type hints use. Moved under a type-checking block, such an import makes
`typing.get_type_hints` raise NameError on each function it annotates. A file
where TC001, TC002 or TC003 fires beside another rule reads FINDINGS and FIX.

`dev_harness/sigils/construct_rules.py, in TYPING_ONLY_IMPORTS`:

```python
# Their import moved under TYPE_CHECKING makes typing.get_type_hints raise NameError.
TYPING_ONLY_IMPORTS = ("TC001", "TC002", "TC003")
```

`dev_harness/sigils/code_import.py, in _functions_verdict`, the output for the findings:

```python
    output = OPTIMIZABLE if set(pages) <= set(OPTIMIZING) else FINDINGS
    holds = any(code in HOLDING for code in pages)
```

`dev_harness/sigils/code_import.py, in SIGIL`, the flag of each output:

```python
    outputs={
        CLEAN: FlagRow(Flag.PASS),
        FINDINGS: FlagRow(Flag.FIX, holds_in_source=bool(HOLDING)),
        OPTIMIZABLE: FlagRow(Flag.OPTIMIZE),
    },
```

[The construct scope](../16-sigil-project.md#the-construct-scope) gives the flag
of CLEAN and FINDINGS.

## The command

CODE.IMPORT@1 runs as the module `dev_harness.sigils.code_import`, in the forms
that [the command](../16-sigil-project.md#the-command) lists. Its test pair and
sample tree sit in `harness_fixtures/sigil_code_import/`.

## Rules

[The ruff run](../16-sigil-project.md#the-ruff-run) states where each column
comes from. CODE.IMPORT@1 can run these 25 rules:

| Rule | ruff name | What it catches | Fix |
| --- | --- | --- | --- |
| A004 | builtin-import-shadowing | Checks for imports that use the same names as builtins. | none |
| E401 | multiple-imports-on-one-line | Check for multiple imports on one line. | always |
| E402 | module-import-not-at-top-of-file | Checks for imports that are not at the top of the file. | sometimes |
| F401 | unused-import | Checks for unused imports. | sometimes |
| F403 | undefined-local-with-import-star | Checks for the use of wildcard imports. | none |
| F404 | late-future-import | Checks for `__future__` imports that are not located at the beginning of a file. | none |
| F406 | undefined-local-with-nested-import-star-usage | Check for the use of wildcard imports outside of the module namespace. | none |
| I001 | unsorted-imports | De-duplicates, groups, and sorts imports based on the provided `isort` settings. | sometimes |
| ICN001 | unconventional-import-alias | Checks for imports that are typically imported using a common convention, like `import pandas as pd`, and enforces that convention. | sometimes |
| N811 | constant-imported-as-non-constant | Checks for constant imports that are aliased to non-constant-style names. | none |
| N812 | lowercase-imported-as-non-lowercase | Checks for lowercase imports that are aliased to non-lowercase names. | none |
| N813 | camelcase-imported-as-lowercase | Checks for `CamelCase` imports that are aliased to lowercase names. | none |
| N814 | camelcase-imported-as-constant | Checks for `CamelCase` imports that are aliased to constant-style names. | none |
| N817 | camelcase-imported-as-acronym | Checks for `CamelCase` imports that are aliased as acronyms. | none |
| PLC0415 | import-outside-top-level | Checks for `import` statements outside of a module's top-level scope, such as within a function or class definition. | none |
| PLC2403 | non-ascii-import-name | Checks for the use of non-ASCII characters in import statements. | none |
| PLR0402 | manual-from-import | Checks for submodule imports that are aliased to the submodule name. | sometimes |
| PYI057 | byte-string-usage | Checks for uses of `typing.ByteString` or `collections.abc.ByteString`. | none |
| TC001 | typing-only-first-party-import | Checks for first-party imports that are only used for type annotations, but aren't defined in a type-checking block. | sometimes |
| TC002 | typing-only-third-party-import | Checks for third-party imports that are only used for type annotations, but aren't defined in a type-checking block. | sometimes |
| TC003 | typing-only-standard-library-import | Checks for standard library imports that are only used for type annotations, but aren't defined in a type-checking block. | sometimes |
| TC004 | runtime-import-in-type-checking-block | Checks for imports that are required at runtime but are only defined in type-checking blocks. | sometimes |
| TID252 | relative-imports | Checks for relative imports. | sometimes |
| UP023 | deprecated-c-element-tree | Checks for uses of the `xml.etree.cElementTree` module. | always |
| UP035 | deprecated-import | Checks for uses of deprecated imports based on the minimum supported Python version. | sometimes |

## Rules left off

[Rules left off](../16-sigil-project.md#rules-left-off) states where each reason
comes from. CODE.IMPORT@1 does not run these 2 rules:

| Reason | Rules |
| --- | --- |
| No discipline houses it. | UP010, UP029 |
