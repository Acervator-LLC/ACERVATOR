# CODE.COLLECTION@1

Reference. CODE.COLLECTION@1 reads the tuples, lists, sets and dictionaries in
one Python file against the 23 ruff rules it can run. The Coding Archetype owns it. It is one
sigil of [the sigil project](../16-sigil-project.md).

## Function and disciplines

CODE.COLLECTION@1 reads each tuple, list, set and dictionary, written out, built
or called, for contents that are wrong, wasteful, unsafe, unclear, untyped or
against convention. It draws on the Python discipline, under six characteristics:
conventions, maintainability, performance efficiency, reliability, security and
typing. Its rules are the ruff rules that
[the construct scope](../16-sigil-project.md#the-construct-scope) places on the
collection construct, of those the discipline houses under these
characteristics.

`dev_harness/sigils/code_collection.py, in TAKEN`:

```python
DISCIPLINES = ("python",)
CHARACTERISTICS = (
    "conventions",
    "maintainability",
    "performance-efficiency",
    "reliability",
    "security",
    "typing",
)
TAKEN = take("collection", DISCIPLINES, CHARACTERISTICS)
```

## What it reads

CODE.COLLECTION@1's tier 2 accepts an input only when Python's ast module finds
a collection in the input's lines: a tuple or list written out and read as a
value, a set or dictionary written out, a list, set or dictionary comprehension,
or a call to tuple, list, set or dict by that name.
[The coding input](../16-sigil-project.md#the-coding-input) states the rest of
tiers 1 and 2.

`dev_harness/sigils/code_collection.py, in _is_collection`:

```python
def _is_collection(node: ast.expr) -> bool:
    """Report whether `node` writes out, builds or calls a tuple, list, set or dict."""
    if isinstance(node, DISPLAY_NODES):
        return isinstance(node.ctx, ast.Load)
    if isinstance(node, ast.Call):
        return isinstance(node.func, ast.Name) and node.func.id in BUILDERS
    return isinstance(node, COLLECTION_NODES)
```

Tier 3 runs ruff on the 23 rules the card can run, of those that
[the selection](rule-partition.md#the-selection-each-sigil-runs) keeps for the
input. Two of the 23 are preview rules, so CODE.COLLECTION@1 runs ruff with
preview rules on.

## Outputs and flags

On CODE.COLLECTION@1, F822 is the one rule that holds a merge. It is the
pyflakes rule for an undefined name in a module's export list.
[The construct scope](../16-sigil-project.md#the-construct-scope) gives the flag
of each output.

## The command

CODE.COLLECTION@1 runs as the module `dev_harness.sigils.code_collection`, in
the forms that [the command](../16-sigil-project.md#the-command) lists. Its test
pair and sample tree sit in `harness_fixtures/sigil_code_collection/`.

## Rules

[The ruff run](../16-sigil-project.md#the-ruff-run) states where each column
comes from. CODE.COLLECTION@1 can run these 23 rules:

| Rule | ruff name | What it catches | Fix | Preview |
| --- | --- | --- | --- | --- |
| B006 | mutable-argument-default | Checks for uses of mutable objects as function argument defaults. | sometimes | no |
| C400 | unnecessary-generator-list | Checks for unnecessary generators that can be rewritten as list comprehensions (or with `list()` directly). | always | no |
| C414 | unnecessary-double-cast-or-process | Checks for unnecessary `list()`, `reversed()`, `set()`, `sorted()`, and `tuple()` call within `list()`, `set()`, `sorted()`, and `tuple()` calls. | always | no |
| C419 | unnecessary-comprehension-in-call | Checks for unnecessary list or set comprehensions passed to builtin functions that take an iterable. | sometimes | no |
| C420 | unnecessary-dict-comprehension-for-iterable | Checks for unnecessary dict comprehension when creating a dictionary from an iterable. | sometimes | no |
| F634 | if-tuple | Checks for `if` statements that use non-empty tuples as test conditions. | none | no |
| F822 | undefined-export | Checks for undefined names in `__all__`. | none | no |
| G101 | logging-extra-attr-clash | Checks for `extra` keywords in logging statements that clash with `LogRecord` attributes. | none | no |
| NPY201 | numpy2-deprecation | Checks for uses of NumPy functions and constants that were removed from the main namespace in NumPy 2.0. | sometimes | no |
| PERF101 | unnecessary-list-cast | Checks for explicit casts to `list` on for-loop iterables. | always | no |
| PIE800 | unnecessary-spread | Checks for unnecessary dictionary unpacking operators (`**`). | sometimes | no |
| PLC0208 | iteration-over-set | Checks for iteration over a `set` literal in which each element is a literal. | always | no |
| PLR6201 | literal-membership | Checks for membership tests on `list` and `tuple` literals. | always | yes |
| PLW0244 | redefined-slots-in-subclass | Checks for a re-defined slot in a subclass. | none | yes |
| PT007 | pytest-parametrize-values-wrong-type | Checks for the type of parameter values passed to `pytest.mark.parametrize`. | always | no |
| PYI061 | redundant-none-literal | Checks for redundant `Literal[None]` annotations. | sometimes | no |
| RUF008 | mutable-dataclass-default | Checks for mutable default values in dataclass attributes. | none | no |
| RUF012 | mutable-class-default | Checks for mutable default values in class attributes. | none | no |
| RUF022 | unsorted-dunder-all | Checks for `__all__` definitions that are not ordered according to an "isort-style" sort. | sometimes | no |
| RUF023 | unsorted-dunder-slots | Checks for `__slots__` definitions that are not ordered according to a [natural sort](https://en.wikipedia.org/wiki/Natural_sort_order). | sometimes | no |
| S104 | hardcoded-bind-all-interfaces | Checks for hardcoded bindings to all network interfaces (`0.0.0.0`). | none | no |
| S607 | start-process-with-partial-path | Checks for the starting of a process with a partial executable path. | none | no |
| S609 | unix-command-wildcard-injection | Checks for possible wildcard injections in calls to `subprocess.Popen()`. | none | no |

## Rules left off

[Rules left off](../16-sigil-project.md#rules-left-off) states where each reason
comes from. CODE.COLLECTION@1 does not run these 21 rules:

| Reason | Rules |
| --- | --- |
| No discipline houses it. | B013, B033, B039, C401, C402, C403, C404, C405, C406, C408, C409, C410, C411, C418, F601, RUF048, RUF068 |
| It reads text the AST does not hold, so it sits on no construct. | COM812, COM818, COM819, RUF031 |
