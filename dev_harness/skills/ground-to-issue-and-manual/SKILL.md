---
name: ground-to-issue-and-manual
description: Load before writing any brief, report or claim. Names the only three grounding sources — the issue, the Product Manual, and the loaded skills — and refuses any other. Invoke by name when the operator says grounding, drift, regression trap, or alternate reference.
---

# Ground to the issue and the manual

**Three sources, and nothing else.**

```
the issue          what the work is        gh issue view <n>
the Product Manual what the product is     docs/manual/
the skills         how the work is done    loaded by name
```

Operator, 2026-09-06: *"You keep setting regression traps because you keep
creating alternate reference and grounding points. Skills get loaded. Harness
enforces. You ground to Issues and the Product Manual ONLY."*

## The trap this closes

A private notes file is written to carry standing rules. Briefs point at it. It
drifts from what he actually said, and every unit reading it inherits the drift
— **while looking perfectly disciplined.** The units obeyed; they obeyed the
wrong document.

Measured: `UNIT_RULES.md` and `DIRECTIVES.md` in a temporary folder became the
authority in every brief for days. Neither is in the repository. Neither is
reviewed. Neither is his.

**Any file I author that units are told to obey is an alternate grounding point,
whatever it is called and wherever it sits.**

## Where each kind of thing belongs

| a durable rule about how work is done | a skill under `dev_harness/skills/` |
| a fact about what the product is | the Product Manual |
| a fact about what the work is | the issue |
| a measurement from a run | the debug report for that file |
| anything else | it does not need to exist |

A skill is canon: it lives in the repository, it is loaded by name, and it is
his to read. A notes file in a temp directory is none of those.

## Writing a brief

Cite only:

```
gh issue view <n>          the item
docs/manual/<page>.md      the product
Skill: <name>              the discipline
```

**Never a path outside the repository.** Never a file I wrote to hold rules.
If a rule matters enough to put in a brief, it matters enough to be a skill.

## Copying rules into a brief

Restating a rule inline is the same trap wearing a different coat: the copy
drifts from the skill the moment the skill changes.

**Name the skill and let the unit load it.** Quote his own words where they are
the point — a verbatim directive is evidence, not a second source.

## Going elsewhere is how unauthorized work begins

Operator, 2026-09-06: *"YOUR AVOIDING THE CITED GROUNDED AND GOING ELSEWHERE TO
MAKE UP UNAUTHORIZED ITEMS AND WORK FLOWS IS THE FUCKING PROBLEM."*

**Every unauthorized thing on this project started as a look somewhere else.**
A search returns something the issue never mentioned; that becomes a finding;
the finding becomes a step; the step becomes a workflow he never approved. By
then it looks like diligence.

The issue and the manual state what the work is. **Searching the tree for it
produces a second answer, and when the two disagree nothing says which is
right.** Measured here: a search reported 69 of 76 conversion rows unreachable
because it could not resolve relative imports. The issue's own table said
otherwise. Acting on the search would have quarantined History, Console and
Trading.

### Banned

- Searching or listing to discover what belongs to an item the issue describes.
- Deriving a fact the issue or the manual already states.
- Confirming a cited fact by a second method of your own.

### Allowed

- Opening a file the issue or the manual names. The citation gives the path.
- Running the program under `debugpy` or `pdb` and reading what it reports —
  that is behaviour, not a lookup.
- `git` and `gh` for history and issues.

### When the cited source looks wrong

That is a finding, and it goes back to him. Name the exact line and what the
running program did instead. **Never route around it.** Work done against a
private belief about the tree is work nobody can check, and it is unauthorized
however correct it turns out to be.

## A citation grounds only the behaviour it states

**Quote his sentence that states the behaviour being built.** A sentence that
names the subject and states something else is not a ground. Reading a behaviour
into it is an inference, and an inference passes every check that asks only
whether the cited line exists.

Measured on #1836, 2026-11-29. Row 9's "why" quoted "Stack Mode enables Stack
Tranches which operate on the Sell or Scrum side" and built a sale's Stack
Tranches. Section 11 of `docs/manual/05-novel-concepts.md` states "Stack Tranches
spawn after a Fold (Buy) occurs". The sale's Stack Tranches sold a live bot far
below its Target Balance, and he shut his build down.

**A row describes his design, never the code's present behaviour.** A row the
referee writes from what the code does today is a description, and a unit that
grounds to it builds the code's past forward. Measured the same day: row 9's
wording came from `ScrummingBot._open_stack_from_scrum`, not from his words.

Before a row or a brief goes out, ask of each quoted sentence:

```
does this sentence state the behaviour this row builds,
or am I reading the behaviour into it?
```

When the answer is the second, the row is not dispatched. Where no sentence of
his states the behaviour, or two of his sentences disagree, the row goes to him
as one line inside its issue.

## A figure his sentence names comes from the venue that reports it

When his sentence names a figure a venue reports, the brief names the venue's
documented call and field that carry it, with the page that documents them,
before any unit builds. Where no documented call is found, the gap goes to him
as one line before any substitute is built. Working the figure out from other
data is a substitute, and no sentence of his asked for it. The figure covers
every active exchange; nothing is built for one venue alone.

Measured on #1866, 2026-12-16. Row 18 said the P/L figures come "from the
venue's own periods where it offers them". The code read Coinbase's Get
Portfolio Breakdown, which reports each holding's balance, cost basis, average
entry price and unrealized P/L and no period, and commit `6463295b` worked the
six windows out from the stored trade record and prices; one market without a
starting price blanked a whole window. No brief named the call that carries
Coinbase's own figures for those windows. He answered: "These values are to be
pulled directly from the exchange.  There should be no need to evaluate trades
or perform local arithmetic on them to populate the field." He then showed
Coinbase's own portfolio chart offering 1H, 1D, 1W, 1M, YTD and 1Y, and wrote:
"These fields are meant to SUM all active exchanges and not be Coinbase-specific."

## A question to him carries his ground, never the code's

Measured on #1836, 2026-12-02. On 2026-10-30 the referee asked him whether a
bot's cartridge and Manual Fire should "leave alone the dollars another bot's
queued buy-backs and wire credits are waiting on" (#1622 comment 6537151060).
"Queued buy-backs" is the code's term for a Fold Tranche, and it carried the
code's picture of a tranche as money set aside. Section 11 of
`docs/manual/05-novel-concepts.md` gives a tranche no money. He answered "Leave
it alone". That answer was read as approval of a cash hold, the hold was built
on 2026-11-05 for every buy a tick fires, and from 2026-11-30 it refused folds
on 6 bots.

Before a question goes to him:

```
quote the sentence of his that the question's premise rests on
write it in his words and the manual's, never in a code name or a coined term
a premise that is only the code's present behaviour is no premise: do not send it
read a short answer as answering the question asked, never as a wider rule
```

A note's paraphrase is never quoted as his words. The referee's private notes
put "a record" and "a lock" into his mouth, and he answered: "I never called a
Tranche a record or a lock". Quote only an issue comment, an issue body or the
manual.

## A ruling about a concept reaches every site the concept reaches

His ruling of 2026-11-29, "tranches of either type should not be defining
whether a trade occurs" (#1440 comment 7266174230), was applied to the one path
in front of the unit, the fold's size. The cash check that counted tranche
dollars against every buy was never read against it, and #1836's spine and row
14 were marked built.

When he rules on a concept, the unit that applies it lists every site the
concept reaches, by two methods that do not rest on each other, posts the list
on the issue, and changes every site that breaks the ruling. A row is marked
built only after its property is driven at every site on that list.

## The manual page and the current code, and which one wins

Operator, 2026-12-15 (#1836 comment 7745161158): *"Asynchronicities between the
platform's current state and the Manual should be determine by which was updated
most recently and we should also be grounding to current code (analyzing its
state, documenting it, performing work, and then document again to record the
update) while resolving such conflicts should they arise."*

Measured the same day: the Stack Tranche window draws Surplus, Cap room and Wire
Credits columns. Section 11 of `docs/manual/05-novel-concepts.md` feeds wire
credits to Fold Tranches and distributes Extractor Tranche profits across Stack
Tranches. The window was built without that page.

Every unit that works on an area of the platform takes five steps:

```
1  read     the manual page for the area, and the current code for it
2  record   what each states, in the step-zero comment, code as `path, in symbol`
3  decide   where the two disagree, the one changed most recently wins:
            git blame --date=iso on the page's sentence, against
            git log -1 --format=%cI -L :<symbol>:<path> on the code
4  work     build against the reading step 3 chose
5  record   update the page so it states what the code now does
```

A brief names the manual page for its area. A unit that finds no page for its
area says so in step 2, with the search that found none. A sentence of his that
loses to newer code stays on the page, and the line under it beginning Now:
states the code; a sentence of his newer than the code is the specification the
code is built to.

## The grounding order

Operator, 2027-01-01: *"Issue -> Manual -> Code should be the grounding sequence."*

```
1  the issue     its body, its rows and every directive comment
2  the manual    the page the issue's body cites for the area
3  the code      only what the issue and the manual name, and whether a cited symbol still exists
```

Measured the same day on #571: asked whether Indices and Futures / Perps hold sector groups,
the referee searched `src/trading/ata_asset_maps.py` first. Row 35 and directive comments
8162732484 and 8163049924 already named each sector's groups, and
`docs/manual/06-trading-tab.md`, section "The asset class group", named every place a Stocks
group reaches. He answered: "Ground to the Issue.  All of this is documented." See Skill: ocir,
row C182.

## Falsification

This skill is wrong if a unit needs a rule that exists in no skill, no issue and
no manual page. Then the rule is missing from canon, and writing it into a skill
is the work — not writing it into a brief.
