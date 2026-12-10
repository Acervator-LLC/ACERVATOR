# Reference Pages

Reference. These pages hold research, history, process and evidence that
support the product manual. The PDF does not print them.

The PDF prints a page only when the part table in
[../manual/README.md](../manual/README.md) lists it. This folder is outside
`docs/manual/`, so the build never reads a page here.

`tools/build_product_manual.py` — `body_flowables` prints each part, then every
listed page whose Part cell names that part

```python
for part in manual.parts:
    ...
    for row in manual.rows:
        if row.part == part.number:
            out.extend(_file_flowables(row, manual, styles))
```

| Page | His part | Covers | Code |
| ---- | -------- | ------ | ---- |
| [13-live-evidence.md](13-live-evidence.md) | Live and Supporting Evidence | The readers of the year-to-date venue record, the connectors, and what the exchange tests reach | `src/trading/scrumming/reconciliation.py, in sync_ytd_trade_count` |
| [15-venue-compatibility.md](15-venue-compatibility.md) | Live and Supporting Evidence | Every API-reachable venue against the classes it serves, how each one names an order's size, and whether a scrum's excess survives that size rule | `src/trading/bot_container.py, in guarded_place_order` |
| [16-sector-exchange-product-tree.md](16-sector-exchange-product-tree.md) | Live and Supporting Evidence | The three nested levels — the six sectors, the venues each one reaches, and the products a venue serves under it with the size rule each product publishes | `src/gui/main_tabs/asset_class_surface.py, in venues_for_class` |
| [11-hop-protocol-and-rules-registry.md](11-hop-protocol-and-rules-registry.md) | Conceptual Hopscotch: The HOP Protocol, Rules Registry, and SADP v1 and v2 | The handoff file and its drift check, the rules registry, and the two versions of the development protocol | `tools/hop_check.py, in main` |
| [09-updates-and-versioning.md](09-updates-and-versioning.md) | Recent Updates and Version Tracking | Version derivation, the six readers, the baked bundle value, the release gate, how dependency updates reach the branch | `src/_version.py, in resolve_version` |
| [17-what-the-build-includes.md](17-what-the-build-includes.md) | Recent Updates and Version Tracking | The reading that decides which source modules a build carries, what leaves with a module, the outside packages named outright, and what the reading cannot see | `tools/spec_common.py, in reachable_src_modules` |
| [14-development-chronicle.md](14-development-chronicle.md) | The Development Chronicle As Told By Claude | The three records of the work, the corrections that became the instruments, the audits they produced, and what they cost and missed | `dev_harness/harness/rules/story.py, in is_story` |
| [16-sigil-project.md](16-sigil-project.md) | — | The sigil project, closed with nothing built: the concept, the spine, what a hosted model allows, the measures, the build order with each row's status, and the nine coding sigils outside the design, which the write hook does not run | `dev_harness/sigils/core.py, in judge` |

The His part column names the part of his list in
[../manual/04-manual-parts.md](../manual/04-manual-parts.md) that a page
supports. The PDF prints his list as he wrote it on that page, and prints none
of the pages here. The Sigil Project supports no part of his list.

## The Sigil Project pages

Written from each sigil's module and the card its command prints. Each file is
one built sigil: what it reads, its outputs and flags, its command, and its
rules. [16-sigil-project.md](16-sigil-project.md) links every one.

| File | Covers |
| ---- | ------ |
| [16-sigil-project/cite-symbol.md](16-sigil-project/cite-symbol.md) | CITE.SYMBOL@3: whether a cited file defines the cited name |
| [16-sigil-project/code-optimize.md](16-sigil-project/code-optimize.md) | CODE.OPTIMIZE@1: seven ruff rule families that name a faster or simpler form |
| [16-sigil-project/code-type.md](16-sigil-project/code-type.md) | CODE.TYPE@1: mypy and pyright errors |
| [16-sigil-project/code-secure.md](16-sigil-project/code-secure.md) | CODE.SECURE@1: bandit and semgrep findings and 1 rule of its own, each with its CWE id |
| [16-sigil-project/code-reach.md](16-sigil-project/code-reach.md) | CODE.REACH@1: code that nothing reaches, found by vulture |
| [16-sigil-project/code-loop.md](16-sigil-project/code-loop.md) | CODE.LOOP@1: 29 ruff rules and 4 of its own for loops and builders |
| [16-sigil-project/code-import.md](16-sigil-project/code-import.md) | CODE.IMPORT@1: 25 ruff rules for import statements |
| [16-sigil-project/code-collection.md](16-sigil-project/code-collection.md) | CODE.COLLECTION@1: 23 ruff rules for tuples, lists, sets and dictionaries |
| [16-sigil-project/code-flow.md](16-sigil-project/code-flow.md) | CODE.FLOW@1: 33 ruff rules for if, try, with, return, raise, assert, pass and del |
| [16-sigil-project/code-variable.md](16-sigil-project/code-variable.md) | CODE.VARIABLE@1: 38 ruff rules for names, assignments and function arguments |
| [16-sigil-project/code-debug-python.md](16-sigil-project/code-debug-python.md) | CODE.DEBUG.PYTHON@1: the Coding Archetype's canonized testing on one Python file, each finding bound to the Python discipline |
| [16-sigil-project/ta-audit.md](16-sigil-project/ta-audit.md) | TA.AUDIT@1: whether an indicator module defines the name an audit line ranks |
| [16-sigil-project/rule-partition.md](16-sigil-project/rule-partition.md) | Rule run partitioning: which of the Coding Archetype's rules run on one input, and the proof on src/ |
| [16-sigil-project/ocir-cases.md](16-sigil-project/ocir-cases.md) | The OCIR cases: the defects this tree had, restored from git and read by the nine coding sigils |
| [16-sigil-project/ocir-qualify.md](16-sigil-project/ocir-qualify.md) | Which OCIR rows are cases: every catalogue entry with yes or no and its reason |
