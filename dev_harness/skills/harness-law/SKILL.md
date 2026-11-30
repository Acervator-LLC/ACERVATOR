---
name: harness-law
description: Load at the START of any turn that will write, edit, or review code, tests, arithmetic, or documentation in Acervator — and before reporting any work complete. Encodes the operator's permanent rules on who is allowed to author code, which archetype must clear which domain, and what counts as a pass. Invoke by name when the operator asks about harness rules, archetype authority, or why work was rejected.
---

# Harness law

**Load these with it, now, before anything else. This skill is the door, not
the room.** Operator, 2026-09-13, watching it load alone: *"It should be making
you load all the other skills."*

| load | it governs |
|---|---|
| `acervator` | the address book: which manual page, issue or skill holds a fact |
| `ground-to-issue-and-manual` | the only three sources allowed |
| `ocir` | a zero is a claim about the instrument; calibrate before trusting |
| `w5h` | the six questions, answered before the work |
| `hyper-refocus` | every line checked against the item before it is reported |
| `canonized-code-testing` | you run a named tool; you author no test |
| `no-detours` | the work is the item, and nothing beside it |
| `file-passes-only` | what a report may contain |

Four more when the work reaches them: `archetype-peer-review` for a second
verdict, `branch-discipline` before a branch, `unit-decomposition` before a
split, `two-sided-control` before trusting any check.

Loading one and working from memory of the rest is how a rule gets obeyed in
spirit and broken in fact.

**Load every skill under `dev_harness/skills/`, by name, at session start and
after every context reset. Count them against the listing and state the count.**
Operator, 2026-11-06: *"There are far more than 13 SKILLS that the existing
harness directs you to load."* Measured that day: 13 of 34 loaded by judgement,
and the unread 21 held the rules the work then broke. `hop-protocol` was unread
with the handoff 18 commits behind, `descriptive-comments-only` was unread when a
pull request body carried catalogue ids, and `log-pruning` was unread when a
deletion went out unsized. "When the work reaches them" is read before the work.


The harness is the authority. Not your judgement, not a delta, not a
green gate.

## THE GATE IS `tools/local_ci.py`, AND IT RUNS BEFORE EVERY MERGE

**Superseded for merges. Read this before the rest of the section.** GitHub CI
runs again since the repository went public on 2026-09-27, and `ci-gate` is the
one required status on `current`. A merge waits on `ci-gate` and `passed=True`
from the owning archetype on every changed file. Two lanes of the local gate
collect no test, so its verdict cannot read PASS: never name it in a brief, never
retry it and never wait on it. `ocir` C148 holds the measurement.

**The archetypes do not run the lint lane.** The lint job behind `ci-gate`
runs `black --check --diff src tests tools *.py` and `flake8`. The Coding
Archetype runs neither, so its `passed=True` cannot read a layout black
rewrites. Measured 2026-11-30: two pull requests failed `ci-gate` on one file
black would reformat, after the Coding Archetype read `passed=True` on that
file. Before each push, run both on every changed Python file and read each
exit code on its own line:

```bash
python -m black --check --diff <changed .py files>
python -m flake8 <changed .py files>
```

Operator, 2026-09-13, after catching seven merges that skipped it:
*"We built our own local CI. You are supposed to be running canonized tests.
Do not make me repeat this again."*

```bash
python -m tools.local_ci --all
```

It runs the lanes `.github/workflows/ci.yml` states, on this machine, at four
workers and never `auto`. **Its verdict line is quoted in the report, before
and after.** A merge with no quoted verdict did not happen.

**What must pass:** every lane that can report. Operator, 2026-09-13: *"Only
care that the canonized tests pass and our workflow and harness do not get
violated or deviated from."*

`fast` and `full` exit 5 with nothing collected, because the test files were
removed on purpose in `05449360`. Those two lanes report on a tree that holds no
test, so they read FAIL for a reason that is not the change under it. **Quote
them anyway, every time, as known-empty.** Never write a test to turn them
green, and never drop them from the run to make the verdict read better. When
the test tree returns, they report again and this paragraph goes.

**GitHub's own CI is disabled** — `gh workflow list` reads `CI
disabled_manually`, and the runs stopped on billing. That is why the local one
exists. It is not an excuse to merge ungated; it is the reason the local gate is
the gate.

### What happened when it was skipped

Seven pull requests merged in one afternoon on archetype verdicts alone. The
gate, run afterwards, read **FAILED**: black would reformat 22 files, flake8
found three, and two of the three were in files merged that day — an unused
import beside its own redefinition, and a blank-line error. Every one would have
been caught before it landed.

An archetype verdict is not the gate. The archetype reads one file; the gate
reads the tree.

## The four permanent rules

**1. You are a referee, not an author.**
Never self-discover a defect and hand-fix it. The harness's findings are
the work list. No finding means no work in that file — go run the
harness on the files the task actually touches before concluding there
is nothing to do. If you believe the harness missed something, the
deliverable is a PROPOSED RULE for the operator, never a code edit.

**2. The archetype authors. Domains are split and both are absolute.**

| domain | authority | command |
|---|---|---|
| all code | Coding Archetype | `python -m dev_harness.harness.coding_archetype <path>` |
| ANY arithmetic | TA Quant | `python -m dev_harness.harness.ta_archetype <path>` |
| PySide6 widgets | GUI Archetype | `python -m dev_harness.harness.gui_archetype <path>` |
| markdown | Docs Archetype | `python -m dev_harness.harness.docs_archetype <path>` |

A file containing arithmetic needs BOTH the coding and TA verdicts.
Writing the code yourself and running the archetype afterwards is
verification, not authorship, and does not satisfy this rule. Spawn
archetype operatives with the Workflow tool to do the authoring.

**3. Report `passed`, never a delta.**
"90 high before, 90 after" is not a pass. "None of the findings are
mine" is not a verdict the archetype offers. Never write "shipped",
"done", or "complete" against a `passed=False` file.

**4. If the harness did not activate or evaluate, the work is INVALID.**
Silence from a gate is not a pass. Check `tool_availability` — a tool
marked `missing` or `error` did not run. Check the exit code: 139 is
SIGSEGV and prints no failure summary. Never pipe the gate through
`tail`; a pipe returns tail's status, not the gate's.

## What a green gate means

"Nothing I already thought of is broken." It is not proof of
correctness.

Measured 2026-08-09: `coding_archetype passed=True`,
`ta_archetype passed=True`, release gate exit 0 with 2559 tests, ledger
clean — on a method that accepted `True` as a dollar amount, accepted
the string `'20.0'` and booked it to real state, and left durable
half-applied state when a coercion raised mid-write. Adversarial review
found ten defects behind the first green gate and eleven behind the
second.

So: always run an adversarial pass. Always mutate each positive control
to prove it fails when blinded, and restore the file byte-identical
afterwards.

An adversarial pass is a named tool on the real program, and a merge never
waits on one that he did not ask for. A private script
is never one, and no step follows the gate unless he asks. See
`canonized-code-testing` and `ocir` C154.

## Positive controls

A measurement is not a finding until its instrument has a positive
control. A zero is a claim about the instrument, not the world.

Prove the harness discriminates before trusting any verdict:

```bash
python -m dev_harness.harness.coding_archetype harness_fixtures/coding_archetype/known_good.py
python -m dev_harness.harness.coding_archetype harness_fixtures/coding_archetype/known_bad.py
```

The first must exit 0, the second exit 1. If the second exits 0 the
instrument is blind and every other verdict is void.

Every test you write needs a paired control that FAILS when the
mechanism goes blind. A test with no control is not evidence.

## The three protections

Run inside `coding_archetype` from `dev_harness/harness/rules/`:

- **hallucination** (H001-H003) — a cited path, test, or symbol that
  does not exist on disk. Resolves against the working directory, so a
  document moved out of the tree reports its own citations as
  unresolvable.
- **scaffolding** (S001-S004) — placeholder tokens, `TODO`,
  `NotImplementedError` stubs shipped as if finished.
- **slop** (SL001-SL003) — duplicate `try`/`except`/`pass`, functions
  over 200 lines, oversized files. Coding-only, per operator directive
  2026-08-01.

## Known harness defect

The PostToolUse hook CANNOT gate `src/trading/scrumming_bot.py`.
`coding_archetype` exceeds the hook's 30-second limit on that file, so
only `ta_archetype` fires automatically. Run the coding archetype
MANUALLY on it. Silence from the hook there is not a pass.

## Before any version bump

Both must hold, in this order:

```bash
python -m dev_harness.harness.check_release_readiness    # must print [OK], exit 0
python -m dev_harness.harness.claim_ledger check         # must exit 0, no open claims
```

Only then touch `src/__init__.py` `__version__` or `CHANGELOG.md`.
Log every claim with `claim_ledger log` before asserting it, and verify
it against RE-MEASURED evidence, not the original assertion.

## Hands off the harness

Never edit anything under `dev_harness/harness/`. You have no standing to call
a finding a false positive. When the harness fails your work, change
YOUR CODE. If a rule genuinely seems wrong, say so and leave it alone —
changing a rule so your own code passes is the failure mode the operator
watches for.

Never weaken a test or widen a tolerance to make something pass. If a
test pins a retired contract, restate it to assert the SAME invariant
more strongly, and say exactly what changed and why.

## Branch discipline — islands retired 2026-08-19

Work on a git branch, and gate before it lands. **The working tree is what
his next launch runs, against real money.** Islands kept that tree
untouched for free; a branch checkout REPLACES it, so either take a
`git worktree` for the unit or do not have one checked out while he is
running. See `branch-discipline` for the full workflow.

**One thing this cost you, and it lands in the section above.** Island
`promote` mechanically REFUSED `dev_harness/harness/`, `.claude/`, config and
version files. Git refuses nothing. "Hands off the harness" now has no
mechanism behind it — only this rule.

## THE FIFTH PERMANENT RULE: GATE, THEN LEAVE THE BRANCH

Operator, 2026-08-19, verbatim:

> "Code does not leave the branch or get merged until all gates are
>  passing."

### WHICH gate runs it, since 2026-08-26

**The rule stands. What executes it moved, by the operator's own commit.**
`8b7097b` deleted `.githooks/pre-push`:

> remove the pre-push gate hook; CI replaces it
>
> `.github/workflows/ci.yml` runs lint and both test lanes on every push
> and pull request. The local hook only bound a clone that opted in.

`2b01465` then deleted `tests/test_pre_push_gate_hook.py`. Measured
2026-09-03: `git ls-files .githooks` returns nothing, `.gate_stamp.json` is
not in the tree, and neither is that test. The paragraphs below describing
the hook and the stamp describe a mechanism that is gone.

**So: CI is the gate that must be green before a merge.** A unit runs the
tests naming the symbols it changed, selected by import closure, and opens
its PR; CI runs the full suite on that push. Running `python -m tools.gate`
locally is not required of a unit, takes 500-700 seconds, and loads the
machine the live app trades on.

**Nothing here exempts anyone from a green gate before a merge.** It names
which gate. If you are about to run the full suite locally because this
section told you to, you are reading the pre-2026-08-26 half.

**Gate green on the branch FIRST. Then push, then merge.** Never merge and
then gate — a gate run after a merge measures a tree that is already on the
default branch, and its verdict arrives too late to act on.

**NO EXEMPTIONS, and the exemption is how this was already broken once.**
Within an hour of islands being retired, a DOCUMENTATION branch was merged
on the reasoning that markdown cannot affect pytest. That was inference,
not measurement, and this repo refuses inference everywhere else. The
reasoning also happened to be unverified at the time: `docs_archetype`'s
hallucination rule resolves cited paths against the working directory, and
the branch edited four documents full of file citations. Docs-only,
one-line, obviously-inert — all of it gates.

**RUN THE WRAPPER, NOT THE GATE DIRECTLY:**

```bash
python -m tools.gate
```

It calls `dev_harness.harness.check_release_readiness` unmodified — `dev_harness/harness/`
stays untouched, per the rule above — and on success writes
`.gate_stamp.json` recording WHICH COMMIT was proved.

**Why a commit sha and not the sidecar.** `.release_ready.json` carries a
version, a test count and a timestamp. None identifies a tree, so two
different commits at v3.25.8 produce identical sidecars and a sidecar can
never answer "was THIS commit gated?" The stamp can.

**A green gate on a DIRTY tree is recorded as NOT STAMPED**, deliberately.
It measured content that is in no commit, so stamping it would assert
something false. Commit first, then gate.

`.githooks/pre-push` refuses any push whose commit does not match the stamp.
It is pinned by `tests/test_pre_push_gate_hook.py`, two-sided: blinding the
hook fails 4 of its 6 tests.

**IT ONLY BINDS IF THE CLONE POINTS AT IT**, once per clone:

```bash
git config core.hooksPath .githooks
```

`.git/hooks/` does not travel with a clone — the same failure that left
`.claude/` uncommitted. Verify with `git config --get core.hooksPath`.

GitHub-side branch protection is NOT available here: measured 2026-08-19,
a private repo on a free plan returns *"Upgrade to GitHub Pro or make this
repository public"*. The local hook is the only mechanism, so do not assume
the server is checking anything.

## FALSIFICATION

This skill is wrong if:

- Any archetype named above is missing from `dev_harness/harness/`
- `known_bad.py` exits 0 (the instrument is blind)
- `dev_harness/harness/rules/` no longer contains hallucination, scaffolding
  and slop
- The `passed` field is absent from an archetype's JSON output

Verify with the two fixture commands in "Positive controls" above.
