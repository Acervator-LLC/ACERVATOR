# CODE.FLOW@1

Reference. CODE.FLOW@1 reads the if, try, with, return, raise, assert, pass and
del statements in one Python file against the 33 ruff rules it can run. The Coding Archetype
owns it. It is one sigil of [the sigil project](../16-sigil-project.md).

## Function and disciplines

CODE.FLOW@1 reads each if, try, with, return, raise, assert, pass and del
statement for a control path that fails, hides an error, opens a hole, wastes
work, or reads harder than Python's own form. It draws on the Python discipline,
under five characteristics: conventions, maintainability, performance efficiency,
reliability and security. Its rules are the ruff rules that
[the construct scope](../16-sigil-project.md#the-construct-scope) places on the
flow construct, of those the discipline houses under these characteristics.

`dev_harness/sigils/code_flow.py, in TAKEN`:

```python
DISCIPLINES = ("python",)
CHARACTERISTICS = (
    "conventions",
    "maintainability",
    "performance-efficiency",
    "reliability",
    "security",
)
TAKEN = take("flow", DISCIPLINES, CHARACTERISTICS)
```

## What it reads

CODE.FLOW@1's tier 2 accepts an input only when Python's ast module finds a flow
statement in the input's lines: an if, try, try star, with, async with, return,
raise, assert, pass or del statement.
[The coding input](../16-sigil-project.md#the-coding-input) states the rest of
tiers 1 and 2.

`dev_harness/sigils/code_flow.py, in FLOW_NODES`:

```python
FLOW_NODES = (
    ast.If,
    ast.Try,
    ast.TryStar,
    ast.With,
    ast.AsyncWith,
    ast.Return,
    ast.Raise,
    ast.Assert,
    ast.Pass,
    ast.Delete,
)
```

Tier 3 runs ruff on the 33 rules the card can run, of those that
[the selection](rule-partition.md#the-selection-each-sigil-runs) keeps for the
input. Three of the 33 are preview rules, so CODE.FLOW@1 runs ruff with preview
rules on.

## Outputs and flags

On CODE.FLOW@1, PLE0101 and PLE0704 hold a merge. They are the pylint error
rules for a value returned from an init method, and for a bare raise outside an
except clause. [The construct scope](../16-sigil-project.md#the-construct-scope)
gives the flag of each output.

## The command

CODE.FLOW@1 runs as the module `dev_harness.sigils.code_flow`, in the forms that
[the command](../16-sigil-project.md#the-command) lists. Its test pair and
sample tree sit in `harness_fixtures/sigil_code_flow/`.

## Rules

[The ruff run](../16-sigil-project.md#the-ruff-run) states where each column
comes from. CODE.FLOW@1 can run these 33 rules:

| Rule | ruff name | What it catches | Fix | Preview |
| --- | --- | --- | --- | --- |
| B012 | jump-statement-in-finally | Checks for `break`, `continue`, and `return` statements in `finally` blocks. | none | no |
| B029 | except-with-empty-tuple | Checks for exception handlers that catch an empty tuple. | none | no |
| B901 | return-in-generator | Checks for `return {value}` statements in functions that also contain `yield` or `yield from` statements. | none | yes |
| B904 | raise-without-from-inside-except | Checks for `raise` statements in exception handlers that lack a `from` clause. | none | no |
| E722 | bare-except | Checks for bare `except` catches in `try`-`except` statements. | none | no |
| F631 | assert-tuple | Checks for `assert` statements that use non-empty tuples as test conditions. | none | no |
| F707 | default-except-not-last | Checks for `except` blocks that handle all exceptions, but are not the last `except` block in a `try` statement. | none | no |
| FURB101 | read-whole-file | Checks for uses of `open` and `read` that can be replaced by `pathlib` methods, like `Path.read_text` and `Path.read_bytes`. | sometimes | yes |
| FURB103 | write-whole-file | Checks for uses of `open` and `write` that can be replaced by `pathlib` methods, like `Path.write_text` and `Path.write_bytes`. | sometimes | yes |
| FURB188 | slice-to-remove-prefix-or-suffix | Checks for code that could be written more idiomatically using [`str.removeprefix()`](https://docs.python.org/3/library/stdtypes.html#str.removeprefix) or [`str.removesuffix()`](https://docs.python.org/3/library/stdtypes.html#str.removesuffix). | always | no |
| G201 | logging-exc-info | Checks for uses of `logging.error` that pass `exc_info=True`. | none | no |
| PERF401 | manual-list-comprehension | Checks for `for` loops that can be replaced by a list comprehension. | sometimes | no |
| PLE0101 | return-in-init | Checks for `__init__` methods that return values. | none | no |
| PLE0704 | misplaced-bare-raise | Checks for bare `raise` statements outside of exception handlers. | none | no |
| PLR1708 | stop-iteration-return | Checks for explicit `raise StopIteration` in generator functions. | none | no |
| PLR1722 | sys-exit-alias | Checks for uses of the `exit()` and `quit()`. | sometimes | no |
| PLR1730 | if-stmt-min-max | Checks for `if` statements that can be replaced with `min()` or `max()` calls. | sometimes | no |
| PT012 | pytest-raises-with-multiple-statements | Checks for `pytest.raises` context managers with multiple statements. | none | no |
| PT017 | pytest-assert-in-except | Checks for `assert` statements in `except` clauses. | none | no |
| RET502 | implicit-return-value | Checks for the presence of a `return` statement with no explicit value, for functions that return non-`None` values elsewhere. | always | no |
| RET505 | superfluous-else-return | Checks for `else` statements with a `return` statement in the preceding `if` block. | sometimes | no |
| RET506 | superfluous-else-raise | Checks for `else` statements with a `raise` statement in the preceding `if` block. | sometimes | no |
| RET507 | superfluous-else-continue | Checks for `else` statements with a `continue` statement in the preceding `if` block. | sometimes | no |
| RET508 | superfluous-else-break | Checks for `else` statements with a `break` statement in the preceding `if` block. | sometimes | no |
| S101 | assert | Checks for uses of the `assert` keyword. | none | no |
| S110 | try-except-pass | Checks for uses of the `try`-`except`-`pass` pattern. | none | no |
| S112 | try-except-continue | Checks for uses of the `try`-`except`-`continue` pattern. | none | no |
| SIM102 | collapsible-if | Checks for nested `if` statements that can be collapsed into a single `if` statement. | sometimes | no |
| SIM107 | return-in-try-except-finally | Checks for `return` statements in `try`-`except` and `finally` blocks. | none | no |
| SIM116 | if-else-block-instead-of-dict-lookup | Checks for three or more consecutive if-statements with direct returns | none | no |
| SIM117 | multiple-with-statements | Checks for the unnecessary nesting of multiple consecutive context managers. | sometimes | no |
| TRY004 | type-check-without-type-error | Checks for type checks that do not raise `TypeError`. | none | no |
| TRY300 | try-consider-else | Checks for `return` statements in `try` blocks. | none | no |

## Rules left off

[Rules left off](../16-sigil-project.md#rules-left-off) states where each reason
comes from. CODE.FLOW@1 does not run these 19 rules:

| Reason | Rules |
| --- | --- |
| No discipline houses it. | ASYNC100, G202, RET501, SIM105, SIM114, TC005, PLE1205, PLE1206, PLR1711, FURB132, TRY203, TRY301, TRY400 |
| It reads text the AST does not hold, so it sits on no construct. | E701, PLR5501 |
| No discipline houses it, and neither the archetype nor a sigil runs this preview rule, so the house holds no row for it. | FURB131, RUF047, RUF050, RUF072 |
