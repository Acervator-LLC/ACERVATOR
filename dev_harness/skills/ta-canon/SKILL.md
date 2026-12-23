---
name: ta-canon
description: Verify an indicator against its published formula before touching it. Use when reading, changing, adding, debugging or auditing any technical indicator, any confidence or direction it produces, or any constant inside it.
---

# TA Canon

## The law

**An indicator's math is published. Where the code departs from it, the code is
wrong.**

Three rules, all operator-issued 2026-08-15:

1. **THE PUBLISHED FORMULA DECIDES.** Not the docstring, not the comment, not the
   git history, not what a previous session intended.
2. **NO BLENDING.** Each indicator computes its own math from raw candle data. A
   value produced by a sibling indicator is a defect.
3. **NO DELETION.** A behaviour that is wrong gets corrected, never removed.

> "The math and formulae for how indicators are calculated is established. You do
>  not get to make fucking excuses."
> "ARE INDICATORS BLENDED TOGETHER AND NOT HAVING DISCRETE MATH?"
> "You do not get the option to disable an indicator."

## A DEVIATION IS NOT A DECISION

A departure from canon is a **defect with a fix**, not an option with a trade-off.
Reporting one back to the operator as a ruling he must make is a way of avoiding
the law, and it was refused:

> "No it is not. I said no deviations from canon. I do not give a fuck which
>  Claude instance or session induced it."

**Provenance is irrelevant.** "A previous session added this" is not a defence. No
deviation earns tenure by surviving.

The operator rules on **PRIORITY** — which defect is fixed first. Never on whether
a deviation may stand.

## THE INCIDENT THAT PRODUCED THIS SKILL. One indicator, five defects.

The Slingshot, audited 2026-08-15:

| finding | measured |
|---|---|
| **The attribution was conflated.** The tooltip credits Chris Moody's squeeze detector. Moody's published `CM_SlingShotSystem` (2014) is an EMA trend-and-pullback system with **no Bollinger Band, no Keltner Channel, no squeeze**. The name is his; the math is not. | two primary sources |
| **A direction test that inverted the canon.** `squeeze_bull = close > mid`, where the canonical bullish entry REQUIRES `close < emaFast` with direction from a separate momentum quantity. | made a whole branch statically unsatisfiable |
| **The branch had never executed.** | 0 fires in 130,000+ evaluations, seven independent sweeps, plus an exhaustive 20,736-tuple domain proof |
| **Correcting it changed 300 decisions**, and almost all in one direction. | 296 stopped firing, 4 started |
| **A six-bar squeeze hold with no canonical basis.** | supplied 78% of the corrected fire rate; strict canon fires at 2.88%, LESS than the broken code |
| **An unanchored coefficient**, `penetration * 8`. | one `close = 0.0` tick produced BULLISH at confidence **1.0000** where the old code gave NEUTRAL at 0.0000 |

**ONE indicator.** Finding this much in one member of a family is evidence about
the population. Audit the family; never fix the member and report the class healthy.

## HOW TO ESTABLISH THE CANON

**Use the web. Cite primary sources. A formula asserted without a citation is
worthless.**

- The original author's publication where one exists — a TradingView script page,
  a paper, a book chapter.
- A charting reference: StockCharts ChartSchool, Investopedia, the exchange's own
  documentation.
- **Where published variants differ, give BOTH**, then say which the code is
  closest to and justify the choice.

**CHECK THE ATTRIBUTION ITSELF.** The class name, the docstring and the
operator-facing tooltip are three surfaces that can disagree, and on the Slingshot
all three named a source that had never published the math in question. Compare
them explicitly.

## RANK EVERY DEPARTURE

**DIRECTION** > **SIGNAL** > **CONFIDENCE** > **DOCUMENTATION**

- **DIRECTION** — inverts or misassigns a trade. Fix first, always.
- **SIGNAL** — changes whether the indicator fires.
- **CONFIDENCE** — changes only vote strength. Still reaches a gate through the
  confidence floor.
- **DOCUMENTATION** — a comment, name or tooltip that lies about the code.

## DRIVE IT. A STRUCTURAL ARGUMENT IS NOT EVIDENCE.

For every departure, run the real code on a realistic series and show what it
produces against what the canon requires, **as numbers**. The dead branch above was
proved by measuring, not by reading — and the reading came first and was believed
for a whole session before anyone measured it.

The series must carry a **flat window, a gap, a spike, a zero-volume bar, a
single-candle case and sub-cent prices**. A smooth ramp hides division-by-zero,
flat-window and gap behaviour, which is exactly where indicator code breaks.

## UNANCHORED CONSTANTS

Every magic coefficient, threshold and multiplier is either **canonical** or
**invented**. For each invented one, **drive its input domain and report the maximum
and minimum it can produce.**

**AN UNANCHORED CONSTANT IS NOT SAFE MERELY BECAUSE NOBODY EDITED IT.** `* 8` was
tuned against an input the code then widened, and the widening was correct — the
constant became dangerous without being touched. When a change widens any input
domain, re-drive every constant downstream of it.

**You may not invent a scale to replace one.** Where the canon defines no
confidence formula, the repair is to CLOSE THE DOMAIN feeding the existing one, not
to fabricate a new coefficient.

## THE BLENDING CHECK

Name every value the indicator reads and where each is computed. Raw candle fields
and the indicator's own helpers are legitimate. **A value produced by a sibling
indicator is a finding**, whatever a docstring says about it — a docstring naming
Heikin Ashi as a direction input does not license reading Heikin Ashi's output.

If a corrected formula needs a quantity the indicator does not compute, **compute it
inside that indicator**.

## THE SELL SIDE AND THE BUY SIDE ARE MIRRORED

Operator, 2026-12-05:

> Also understand that any refinement in terms of TA interpetation for the sell side must be mirrored for the buy side.  I missed stating this as a rule before so it should be part of TA Canon.  TA signals just invert or oscillate in most cases so we have to reflect their function symetrically on both sides of the market.

**A change to how a signal is read for a sale is made, in the same unit, to how it
is read for a buy, and the reverse.** The upper band contact mirrors the lower one,
an overbought extreme mirrors an oversold one, a bearish reversal mirrors a bullish
one, and lost upward momentum mirrors lost downward momentum.

- **Write both readings before the first edit.** The sell-side reading, its buy-side
  twin, and the threshold or condition each uses.
- **A threshold that is not the reflection of its twin is a defect.** RSI 70 mirrors
  30, and a band position of 100% mirrors 0%. Where a published formula states an
  asymmetry, cite it; the canon decides.
- **The decision sweep reports both sides.** A change that moves decisions on one
  side and none on the other is a defect until a reading shows the other side
  already had the behaviour.
- **A brief that names one side names both.**

This covers how a signal is read. A trading rule of his that names one side stays
as he wrote it.

## THE CONTROL, WHEN A FORMULA CORRECTION SHIPS

**The numeric-equality control does not apply.** The output SHOULD move; proving it
did not would prove the repair failed.

The replacement is the **DECISION SWEEP** through the real consumers —
`build_scrumming_scrum_chain()` and `build_scrumming_fold_chain()`, the same objects
`ScrummingBot.tick()` builds. `ChainResult.should_fire` IS the decision. Report
decisions changed **per direction, as a number**.

**HONOUR THE FLAGS.** `flag_require_ta_bullish` and `flag_fold_require_ta_bearish`
short-circuit the gate. A harness that omitted the first reported 4 changed
decisions where the truth was 166.

**A CONFIDENCE RISE CAN BLOCK A BUY.** `is_bullish` and `is_bearish` both accept
NEUTRAL, so flipping consensus off NEUTRAL removes `is_bearish` and can stop a fold.
Measure both directions, never only the intuitive one.

**EVERY OTHER INDICATOR MUST BE UNCHANGED.** Hash the others over the series, with a
sabotage arm proving the hash is live.

## WHAT THE HARNESS CANNOT SEE YET

Neither `coding_archetype` nor `ta_archetype` has a rule for a **statically
unsatisfiable conjunction**, a **blended input**, or an **unanchored coefficient**.
Both reported the file `passed=True` with a branch that provably could not execute
on any input.

These are **PROPOSED RULES**. Only an archetype implements them; `dev_harness/harness/` is
off-limits to everyone else.

## THE DEPARTMENT LEADS ARE ASPECTS OF THIS ARCHETYPE

The operator asked for them on 2026-12-17, #412 comment 7825181133.

**Every TA report carries the ten Department Leads' reading.** Each Lead is a
fictional reviewer. It holds one domain of the published trading canon, and it reads
the report's data and the current code in its own simulated voice. **The opinion is
simulated. The facts are not.** No Lead is named for or credited to a real person,
in any file. A published indicator or pattern name, such as Bollinger Bands, keeps
its published form.

| Lead | Domain | Standard |
| --- | --- | --- |
| L1, Market Structure Lead | accumulation phases, composite demand, structural reads | price action follows supply and demand imbalances, and volume is their footprint |
| L2, Volatility Bands Lead | envelopes, bandwidth, percent-position, confirmation discipline | bands alone are half a system; fading bands without independent confirmation is the most common misuse |
| L3, Mean Reversion Lead | regime-conditional mean reversion, precondition filters, context gates | the setup is the signal within the right regime; preconditions come before indicator values |
| L4, Oscillators Lead | momentum oscillators, ATR, trend-strength indices | indicators are tools with specific best uses, and structural context comes before an oscillator's reading |
| L5, Tail Risk Lead | fat-tail discipline, anti-fragility, asymmetric payoff design | build for convex payoffs; accept small losses to keep large upsides |
| L6, Systematic Discipline Lead | trend following, mechanical rules, trader-psychology regulation | design for discipline, so discipline is a property of the equations |
| L7, Capital Allocation Lead | position sizing, risk-first design, asymmetric reward to risk | play defence first; size reflects conviction and the acceptable loss |
| L8, Empirical Validation Lead | statistical edge measurement, pattern performance data, out-of-sample discipline | a pattern's name does not make it useful; only measured performance over large samples separates edge from story |
| L9, Multi-Timeframe Lead | multi-scale gating, alignment, trader discipline | the macro timeframe sets direction, the intermediate finds the wave, the tactical times the entry, and all three agree |
| L10, Grand Advisor | the line of least resistance, pyramiding with conviction | pyramid with the line and liquidate against it; conviction is earned by price action, not anticipation |

The roster, the domains and the standards are Part 6 of the legacy manual,
"Department Leads Review", quoted role by role with each last status in #412 comment
7825301005.

**Three decisions stand.** Part 6 decided not to build classical trend following
(L6), hard stops (L7), or tape reading and order-book depth (L10):
`git show 70828320~1:docs/manual/12-adr-index-and-glossary.md`, section "Three
things deliberately not built". Each of those Leads restates its objection at every
reading, and the decision stays until the operator changes it.

### The reading, per Lead

```
verdict        one line, in the Lead's simulated voice
last reading   quoted with its status from the newest earlier reading, which is named
satisfied      what in this report's data and the current code meets the standard
improved       what changed since the last reading; each code claim as path, in symbol
pushes back    across all bots, in the platform's own terms and settings, with the
               measured effect, or "not measured" and the reading that would measure it
```

One synthesis across the ten closes the section.

### What each reading obeys

- **Every figure names its source beside it**: the report's own figure, or a count
  re-measured from the export with its command. A reading runs no sweep of its own.
- **Every code claim names code the running program reaches from `main.py`**, as
  `path, in symbol`. An improvement that cites code nothing reaches is false. A
  function with no caller is a pushback, stated through the code that should call it.
- **A last reading is quoted, never paraphrased.** The newest earlier reading is the
  previous TA report's Leads' section, in the history of
  `docs/manual/20-ta-report.md`. Before it come Part 6, in #412 comment 7825301005,
  and the April review of 20 April 2026 at the root of commit `be6aa048`. The April
  review prints real names: its verdicts 1 to 10 are L1 to L10, and no name in it is
  ever written.
- **Sell and buy are read as mirrors**, by the section above.
- **A public copy names no asset, balance, fill, price or bot id.** The Truth
  Archetype reads each new section with `--item <issue>`, with its public-text rule
  run on the main tree, where the gitignored export it reads lives.

Measured on 2026-12-17, at the first reading under this section: the spring, W-bottom
and M-top detectors Part 6 closed L1 and L2 on have no caller in either gate chain or
in the twelve voters, and the Efficiency Ratio gate Part 6 placed on the fold side
stands in the scrum chain only. **A Lead checks its last status against the current
code before it repeats it.**

## FALSIFICATION

This skill is wrong if:

- A published formula turns out ambiguous enough that two competent readings build
  different indicators, and the code must then encode a choice the canon does not
  make. Record the choice and its reasoning rather than pretending canon decided.
- Matching the canon measurably degrades accumulation against the deviation, which
  would mean the deviation was a deliberate, valuable adaptation — in which case it
  needs recording as one, with its evidence, not silent tenure.
- The decision sweep shows a formula correction changing no decisions at all, which
  would mean the indicator does not reach a gate and the audit effort is misplaced.
- Auditing a family finds every other member canon-clean, which would make the
  population inference wrong and single-indicator fixes sufficient.
- A published formula reads one side of the market in a way its mirror does not.
  Then the canon decides that indicator, and the asymmetry is cited, not mirrored.

Related: `harness-law`, `two-sided-control`, `unit-decomposition`.
