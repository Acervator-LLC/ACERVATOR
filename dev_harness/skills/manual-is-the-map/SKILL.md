---
name: manual-is-the-map
description: The product manual is the orientation point. Load when closing an issue, shipping a feature, or reporting work complete — the manual entry changes in the same unit, or the work is not done.
---

# The manual is the map

The product manual is where the operator orients. He does not read code. When
the software changes and the manual does not, the map stops matching the ground
— and he is navigating by the map.

**A unit that changes what the software does, changes the manual in the same
unit.** Not afterwards, not in a follow-up, not on a list.

## What triggers an update

```
an issue closes                  the entry citing it loses the citation
a feature ships                  "In development." becomes real code
a proposal is built              "Proposed, not present" becomes the shipped block
a setting gains a reader         "nothing reads it" becomes what reads it
a control is removed             the entry says so, or goes
a number changes meaning         the entry carries the new meaning
a screen becomes reachable       it stops being listed as not built
```

## The entry standard does not change

His line first, byte-identical. Then what it does today. Then exactly one of: a
code block of real code, a block marked "Proposed, not present", or the sentence
"In development." At most two inline code spans in a paragraph or bullet.

**No sentence of the operator's is ever deleted or reworded.** Prove it with the
token multiset and both its controls before you land.

**One exception: proofreading.** Operator, 2026-12-15 (#1911 comment
7745896318): *"I need the Docs Archetype to proofread because I am a bit bad at
it."* A unit whose brief assigns proofreading corrects his sentences on its pages:
spelling, grammar, punctuation, grammatical person, a run-on split into
sentences, and wording a proofread marks. His meaning, claims and voice stay.
The pull request lists each corrected sentence before and after, and the token
proof reads every other sentence of his unchanged.

## One current entry per subject

Operator, 2026-12-09: *"Completed Units should have a recurring, current status
entry after completion.  Entries must cite code built in relation to the Unit."*

Each completed unit keeps one current status entry on the page that owns its
subject, citing the code built for it as `path, in symbol`. A later change
updates that entry in place. Under a sentence of his the code moved past sits
one line beginning Now:, and an existing Now: line is updated, never joined by a
second.

A page never holds an OVERTAKEN note, a dated heading or note, or an issue, PR or
row number. A unit-written line a change makes false is replaced or removed,
never kept beside its correction; the git log keeps the history.

Measured twice: 1,521 pages on 2026-10-30, and 1,230 pages with 266 OVERTAKEN
notes on 2026-12-09. Both came from briefs that kept every sentence and added
the current reading beside it.

## The check

**No drift reader is committed, and none may be written** — a file that reports
on other code is forbidden here. Read the three drifts yourself, against the
issue tracker and the tree.

The three kinds of drift are: an issue the manual cites as open that GitHub
has closed, an entry saying "In development." whose named symbol now exists in
the tree, and a proposal marked "Proposed, not present" that is present. The
manual is not current while any remains.

Look for all three when you close an issue and when you land a feature. Finding
none is not proof the manual is right — it proves only that these three drifts
are absent. Reading the entry is still the job.

## Why this is a rule and not a habit

Measured this session: 95 settings carried a description and no code block, six
code citations named the wrong module, three passages proposed removing
constants a repair had already removed, and a screen that no longer exists had a
full walkthrough. Every one of those was written true and went stale because the
code moved and the page did not.

The operator's words, 2026-09-05: *"Need a SKILL or rule to update the manual
with issues being cleared or features being built out. It will serve as our
guide and orientation point going forward."*

## The one thing that makes this cheap

Update the entry while the change is in front of you. The unit that shipped the
feature knows the config key, the range, the default and every reader — it
measured them to build the thing. A later unit has to rediscover all of it.

## The PDF is part of the delivery

Operator, 2026-09-05: *"If the Manual received updates, you have to be sure to
reproduce the PDF before this specific item is considered sync'd. This
should also be a per unit action."*

He reads `docs/Acervator-Product-Manual.pdf`. The markdown under `docs/manual/`
is the source; the PDF is what reaches him. A source edit that does not reach
the render has not reached him at all.

**A unit that edits any page under `docs/manual/` rebuilds and commits the PDF
in the same unit.** Not at the end of a session, not when somebody notices.

```
python -m tools.build_product_manual      five verifiers green, 77 figures
read the COMMITTED copy back              page count and image count
pypdf for your passage in the tracked PDF exits 1 while the PDF is behind
```

Reading the committed copy back matters. A build that succeeded and a commit
that carries the built bytes are two different claims, and a 200-page binary
fails silently.

The freshness check is part of `git status --porcelain` as well, so a tree can be on the
right commit with nothing unpushed and still be out of step. Both must be clean
before an item counts as delivered.

### The three commands, in this order

The build writes into `artifacts/manual/`, which the ignore file excludes. The
copy the operator opens is tracked one directory up. A build on its own
therefore changes nothing he can read.

```
python -m tools.build_product_manual
copy the built file over docs/Acervator-Product-Manual.pdf and commit it
python -c "<the read below>" "<a sentence from the passage you wrote>"
```

The read takes the sentence as its argument. It exits 0 when the tracked PDF
holds that sentence and 1 when it does not, so it reports a copy that is behind.

```python
import sys

from pypdf import PdfReader

pdf = PdfReader("docs/Acervator-Product-Manual.pdf")
pages = (" ".join((page.extract_text() or "").split()) for page in pdf.pages)
sys.exit(0 if sys.argv[1] in " ".join(pages) else 1)
```

Run it twice before trusting it. A sentence the manual carries exits 0, and a
sentence it does not carry exits 1. A read that answers 0 to both is reading
nothing.
