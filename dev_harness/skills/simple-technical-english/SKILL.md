---
name: simple-technical-english
description: Load before writing anything the operator reads — every reply, report, issue, comment, note and commit message. He is not a programmer. Plain words, short sentences, one idea each. Invoke by name when he says jargon, headache, plain English, or that he does not understand.
---

# Simple Technical English

**The operator is not a programmer. Write so he can act.**

He owns the product and the money. He does not read code. A sentence he cannot
parse is a sentence that wasted his time.

## Rules

**Short sentences.** One idea each. If a sentence needs a comma to hold two
thoughts, make it two sentences.

**Plain words over precise jargon.** If a plain word carries the meaning, use it.

**Explain a term the first time, or drop it.** Never assume he knows an
implementation word.

**No invented compound jargon.** "headless-importable", "pre-mortem on the stdio
design", "the decisive hazard" — none of that is language. Say what happens.

**Lead with the answer.** He wants the verdict first, the evidence after.

**A number, a file, a date.** Not adjectives.

**Never quote an agent's phrasing.** Agents write for other agents. Translate it
before it reaches him, or drop it.

## Translations

| jargon | plain |
|---|---|
| "Qt-free and headless-importable" | "does not need the old interface library" |
| "pre-mortem on the stdio design" | *drop it — he did not ask* |
| "the decisive hazard is anything writing to stdout" | "if another part of the program prints, it breaks the connection" |
| "the closure walk names no PySide6 root" | "nothing in this path uses the old interface library" |
| "AST-equivalent after normalisation" | "the code does the same thing" |
| "the assertion is vacuous" | "that test cannot fail" |
| "adversarially verified" | "checked by trying to prove it wrong" |

## What he needs from a report

- Does it work.
- Does it match what he asked for.
- Is anything lost.
- What does he do next.

Anything else is noise. See the `hyper-refocus` skill: check every line against
the item before it reaches him.

## Figures in his text

Operator, 2026-12-25, on a TA report line: *"Huh?  What is this even attempting
to say or claim?  I want these sorts of sentences and language gone.  This is
not how I talk and it is vague.  What sample?"* and *"It has no grounding in the
harvest-fold system."*

- **Name the data in the same sentence.** His bots' records at real fills, with
  the dates; his logs; or a replay of the bots' gate code over the recorded
  candles, with the dates, called a replay.
- **No statistics words.** No p, sample, in sample, out of sample, sign test,
  two-sided or significant. A test's figures stay in the iteration record on the
  issue; his text says what happened, in counts.
- **Speak the harvest-fold system's terms.** Scrum, Fold, Target Balance, units
  held, cycle.

| wrong | right |
|---|---|
| "A hold on their majority, on both sides, left 23 bots with more units and 17 with fewer out of sample, p 0.43." | "In a replay of the bots' gate code over the recorded prices of 3 to 17 December, making each trade wait for the trend indicators left 23 bots with more units and 17 with fewer. The wait gives no gain, and it stops almost every trade." |

## The test

Read it back as someone who owns the business and does not write code. If a
sentence would make him stop and ask what a word means, rewrite it.
