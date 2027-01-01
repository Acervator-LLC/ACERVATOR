# CODE.VARIABLE@1

Reference. CODE.VARIABLE@1 reads the names, assignments and function arguments
in one Python file against the 38 ruff rules it can run. The Coding Archetype owns it. It is
one sigil of [the sigil project](../16-sigil-project.md).

## Function and disciplines

CODE.VARIABLE@1 reads each binding, from an assignment to a function argument,
for a name that is wrong, unsafe, wasteful, untyped, or against Python's naming
conventions. It draws on the Python discipline, under five characteristics:
conventions, performance efficiency, reliability, security and typing. Its rules
are the ruff rules that
[the construct scope](../16-sigil-project.md#the-construct-scope) places on the
variable construct, of those the discipline houses under these characteristics.

`dev_harness/sigils/code_variable.py, in TAKEN`:

```python
DISCIPLINES = ("python",)
CHARACTERISTICS = (
    "conventions",
    "performance-efficiency",
    "reliability",
    "security",
    "typing",
)
TAKEN = take("variable", DISCIPLINES, CHARACTERISTICS)
```

## What it reads

CODE.VARIABLE@1's tier 2 accepts an input only when Python's ast module finds a
binding in the input's lines: an assignment, an annotated or augmented
assignment, a named expression, a function argument, or a global or nonlocal
statement. [The coding input](../16-sigil-project.md#the-coding-input) states
the rest of tiers 1 and 2.

`dev_harness/sigils/code_variable.py, in BINDING_NODES`:

```python
BINDING_NODES = (
    ast.Assign,
    ast.AnnAssign,
    ast.AugAssign,
    ast.NamedExpr,
    ast.arg,
    ast.Global,
    ast.Nonlocal,
)
```

Tier 3 runs ruff on the 38 rules the card can run, of those that
[the selection](rule-partition.md#the-selection-each-sigil-runs) keeps for the
input. No rule of CODE.VARIABLE@1 is a preview rule, so it runs ruff with
preview rules off.

## Outputs and flags

On CODE.VARIABLE@1, PLE0117, PLE0237, PLE0604, PLE0605 and F823 hold a merge.
The four pylint error rules are for a nonlocal name with no binding, an
assignment to an attribute that the class slots do not list, an export list
holding something other than a string, and an export list that is not a list or
a tuple. Of the three rules in the undefined_names setting, only F823 is on the
card, so it is the one that can fire.
[The construct scope](../16-sigil-project.md#the-construct-scope) gives the flag
of each output.

## The command

CODE.VARIABLE@1 runs as the module `dev_harness.sigils.code_variable`, in the
forms that [the command](../16-sigil-project.md#the-command) lists. Its test
pair and sample tree sit in `harness_fixtures/sigil_code_variable/`.

## Rules

[The ruff run](../16-sigil-project.md#the-ruff-run) states where each column
comes from. CODE.VARIABLE@1 can run these 38 rules:

| Rule | ruff name | What it catches | Fix |
| --- | --- | --- | --- |
| A001 | builtin-variable-shadowing | Checks for variable (and function) assignments that use the same names as builtins. | none |
| A002 | builtin-argument-shadowing | Checks for function arguments that use the same names as builtins. | none |
| ANN001 | missing-type-function-argument | Checks that function arguments have type annotations. | none |
| ANN401 | any-type | Checks that function arguments are annotated with a more specific type than `Any`. | none |
| ASYNC109 | async-function-with-timeout | Checks for `async` function definitions with `timeout` parameters. | none |
| DJ006 | django-exclude-with-model-form | Checks for the use of `exclude` in Django `ModelForm` classes. | none |
| DJ007 | django-all-with-model-form | Checks for the use of `fields = "__all__"` in Django `ModelForm` classes. | none |
| DJ012 | django-unordered-body-content-in-model | Checks for the order of Model's inner classes, methods, and fields as per the [Django Style Guide]. | none |
| E731 | lambda-assignment | Checks for lambda expressions which are assigned to a variable. | sometimes |
| E741 | ambiguous-variable-name | Checks for the use of the lowercase letter l, the capital letter o, or the capital letter I as variable names. | none |
| F823 | undefined-local | Checks for undefined local variables. | none |
| FURB187 | list-reverse-copy | Checks for list reversals that can be performed in-place in lieu of creating a new list. | always |
| N803 | invalid-argument-name | Checks for argument names that do not follow the `snake_case` convention. | none |
| N804 | invalid-first-argument-name-for-class-method | Checks for class methods that use a name other than `cls` for their first argument. | sometimes |
| N805 | invalid-first-argument-name-for-method | Checks for instance methods that use a name other than `self` for their first argument. | sometimes |
| N806 | non-lowercase-variable-in-function | Checks for the use of non-lowercase variable names in functions. | none |
| N815 | mixed-case-variable-in-class-scope | Checks for class variable names that follow the `mixedCase` convention. | none |
| N816 | mixed-case-variable-in-global-scope | Checks for global variable names that follow the `mixedCase` convention. | none |
| PERF403 | manual-dict-comprehension | Checks for `for` loops that can be replaced by a dictionary comprehension. | sometimes |
| PLC2401 | non-ascii-name | Checks for the use of non-ASCII characters in variable names. | none |
| PLE0117 | nonlocal-without-binding | Checks for `nonlocal` names without bindings. | none |
| PLE0237 | non-slot-assignment | Checks for assignments to attributes that are not defined in `__slots__`. | none |
| PLE0604 | invalid-all-object | Checks for the inclusion of invalid objects in `__all__`. | none |
| PLE0605 | invalid-all-format | Checks for invalid assignments to `__all__`. | none |
| PLW0642 | self-or-cls-assignment | Checks for assignment of `self` and `cls` in instance and class methods respectively. | none |
| PT019 | pytest-fixture-param-without-value | Checks for `pytest` test functions that should be decorated with `@pytest.mark.usefixtures`. | none |
| PYI032 | any-eq-ne-annotation | Checks for `__eq__` and `__ne__` implementations that use `typing.Any` as the type annotation for their second parameter. | always |
| PYI041 | redundant-numeric-union | Checks for parameter annotations that contain redundant unions between builtin numeric types (e.g., `int \| float`). | sometimes |
| PYI063 | pep484-style-positional-only-parameter | Checks for the presence of [PEP 484]-style positional-only parameters. | none |
| PYI064 | redundant-final-literal | Checks for redundant `Final[Literal[...]]` annotations. | sometimes |
| RUF013 | implicit-optional | Checks for the use of implicit `Optional` in type annotations when the default parameter value is `None`. | sometimes |
| RUF036 | none-not-at-end-of-union | Checks for type annotations where `None` is not at the end of a union. | sometimes |
| RUF059 | unused-unpacked-variable | Checks for the presence of unused variables in unpacked assignments. | sometimes |
| SIM113 | enumerate-for-loop | Checks for `for` loops with explicit loop-index variables that can be replaced with `enumerate()`. | none |
| UP013 | convert-typed-dict-functional-to-class | Checks for `TypedDict` declarations that use functional syntax. | sometimes |
| UP014 | convert-named-tuple-functional-to-class | Checks for `NamedTuple` declarations that use functional syntax. | sometimes |
| UP040 | non-pep695-type-alias | Checks for use of `TypeAlias` annotations and `TypeAliasType` assignments for declaring type aliases. | always |
| UP044 | non-pep646-unpack | Checks for uses of `Unpack[]` on Python 3.11 and above, and suggests using `*` instead. | always |

## Rules left off

[Rules left off](../16-sigil-project.md#rules-left-off) states where each reason
comes from. CODE.VARIABLE@1 does not run these 37 rules:

| Reason | Rules |
| --- | --- |
| No discipline houses it. | B003, PIE794, PIE796, F841, PLC0205, PLW0127, PLW0128, PLW0131, PLW0602, PLW0603, UP001 |
| No discipline houses it, and neither the archetype nor a sigil runs this preview rule, so the house holds no row for it. | PLR6104, RUF052 |
| Its finding sits on a part of the Assign that no construct owns. | ASYNC250, LOG002, SIM115, PLC0105, PLC0131 |
| Its finding sits on a part of the AnnAssign that no construct owns. | UP006, UP019 |
| Its finding sits on a part of the Return that no construct owns. | RET504, F405 |
| Its finding sits on a part of the withitem that no construct owns. | ASYNC230 |
| Its finding sits on a part of the ExceptHandler that no construct owns. | BLE001 |
| Its finding sits on a part of the Raise that no construct owns. | F901 |
| Its finding sits on the loop construct, so CODE.LOOP runs it. | B007, B031 |
| Its finding sits on the loop construct, and no discipline houses it. | B020, PLR1704, FURB148 |
| Its finding sits on the collection construct, and no discipline houses it. | F602 |
| Its finding sits on the flow construct, and no discipline houses it. | TRY401 |
| The climb from its finding reaches the FunctionDef before any construct. | PLE0118, RUF070 |
| The climb from its finding reaches the Lambda before any construct. | B023 |
| The climb from its finding reaches the ClassDef before any construct. | FURB189 |
| The climb from its finding reaches the Module before any construct. | RUF007 |
