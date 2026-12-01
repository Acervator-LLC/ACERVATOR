# Acervator Product Manual

Reference. The product manual, extracted from its PDF into markdown. The
transcription is verbatim in every part file: no wording was changed, shortened
or removed, and only whitespace was normalised.

Five part files hold that transcription alone.
[06-trading-tab.md](06-trading-tab.md), [07-indicators.md](07-indicators.md)
and [08-tabs.md](08-tabs.md) transcribe the PDF and add sections of their own.
The PDF carries no body text for the parts the files below belong to, so they
transcribe nothing:
[09-updates-and-versioning.md](../reference/09-updates-and-versioning.md),
[10-live-trade-history.md](10-live-trade-history.md) and
[13-live-evidence.md](../reference/13-live-evidence.md), written from the source
and from measurements over the operator's own venue export; and
[11-hop-protocol-and-rules-registry.md](../reference/11-hop-protocol-and-rules-registry.md)
and [12-adr-index-and-glossary.md](12-adr-index-and-glossary.md), written from
the source alone; and
[14-development-chronicle.md](../reference/14-development-chronicle.md), written from the
git history, the audits in [docs/audits](../audits), the operator's own
pre-git record, and a memory record kept across sessions. The `NN-` prefix of a file is its own name and carries no
meaning; the Part column below is what places a file in the manual.

## Contents

| File | Part | Manual pages | Covers |
| ---- | ---- | ------------ | ------ |
| [01-title.md](01-title.md) | 1 | 1 | Title and the epigraph |
| [02-legal.md](02-legal.md) | 1 | 2 to 4 | Copyright, contact, legal disclaimers, algorithmic-trading risk |
| [03-executive-summary.md](03-executive-summary.md) | 1 | 5 to 7 | Executive summary, origin of the method, support addresses |
| [04-manual-parts.md](04-manual-parts.md) | 1 | 8 to 9 | The manual's own part list and tab list |
| [05-novel-concepts.md](05-novel-concepts.md) | 2 | 10 to 14 | Novel concepts and patent candidate catalogue, entries 1 to 17 |
| [06-trading-tab.md](06-trading-tab.md) | 3 | 14 to 27 | System architecture, then the Trading Tab walkthrough |
| [07-indicators.md](07-indicators.md) | 3 | 27 to 29 | Indicator Voting Panel and the twelve indicators |
| [08-tabs.md](08-tabs.md) | 3 | 29 to 44 | Main Window, Market Inspector and Asset Charts, and the pointers to every other screen's own section under [08-tabs/](08-tabs/README.md) |
| [12-adr-index-and-glossary.md](12-adr-index-and-glossary.md) | 6 | — | Where a decision is recorded, and the glossary anchored to the modules behind it |
| [10-live-trade-history.md](10-live-trade-history.md) | 9 | — | The live fill record, VWAP charts, trade grading, gate coverage |
| [16-sigil-project.md](16-sigil-project.md) | 10 | — | The sigil project, closed on 2026-11-23 with nothing built: the concept, the spine, what a hosted model allows, the measures, the build order with each row's status, and the nine coding sigils outside the design, which the write hook does not run |
| [FIGURES.md](FIGURES.md) | — | 15 to 44 | The figure inventory |

The Part column is the table's second job: it tells the build tool which manual
part a file belongs to. A row whose Part cell is an em dash is not manual text
and is not rendered. An em dash in the Manual pages column means a different
thing, that the PDF is not that file's source. The rows run in the order the PDF
prints them, the first row is the title page, and a new row here folds a further
file into its part.

The reference pages for Parts 4, 5, 7 and 8 live in
[../reference/](../reference/README.md). They hold research, history, process
and evidence. This table has no row for them, and
`tools/build_product_manual.py, in read_manifest` gives the PDF only the pages
that a row lists.

`tools/build_product_manual.py` — `read_manifest` refuses a table and a
directory that disagree

```python
if not path.is_file():
    message = f"{readme.name} lists {link.group(1)}, absent from {docs_dir}"
    raise FileNotFoundError(message)
...
if unlisted:
    message = f"{readme.name} omits {', '.join(unlisted)}"
    raise ValueError(message)
```

Pages 36 to 44 carry a figure and no text, so the PDF gives a part file
nothing to transcribe for them. [08-tabs.md](08-tabs.md) describes each of
those nine figures under a heading of its own, and
[FIGURES.md](FIGURES.md) records where every figure is described.

[07-indicators.md](07-indicators.md) adds the twelve published formulae, the
departures the code takes from them, and the gate logic chain.
[08-tabs.md](08-tabs.md) adds a description of the running code under each
heading. [06-trading-tab.md](06-trading-tab.md) adds one "Now:" line under each
sentence the code has moved past, and a cited reference for every control. All
three keep every transcribed sentence unaltered, apart from the labels that
replace asset names.
[07-indicators.md](07-indicators.md) holds them in the PDF's order.
[08-tabs.md](08-tabs.md) orders its sections by the tab list in
[04-manual-parts.md](04-manual-parts.md), and Main Window opens the part. Each
tab has one section and the subsystem files below are its home, so the nine
Settings pages sit under one Settings heading there. A tab's later updates are
dated subsections under that one heading, in the shape
[08-tabs/README.md](08-tabs/README.md) sets. None of those files transcribe the
PDF.

## Part 3 subsystem detail

Written from the source, not from the PDF. Each file names the module behind a
screen, the symbols inside it, the bridge method that serves its renderer, and
the screen's state.

| File | Covers |
| ---- | ------ |
| [08-tabs/README.md](08-tabs/README.md) | Index of the files below, the live tab set, how a screen reaches its renderer |
| [08-tabs/portfolio-panels.md](08-tabs/portfolio-panels.md) | The header strip: spendable columns, counter cards, privacy dots |
| [08-tabs/simulator.md](08-tabs/simulator.md) | Live's tab forked over Stone Tablets: Validation, Back Test, Portfolio Battery, the gate-latch criterion, the replay layer |
| [08-tabs/paper-trader.md](08-tabs/paper-trader.md) | What the step is, and the two live surfaces that still offer it |
| [08-tabs/proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) | The Proof of Accumulation design and the PoA and Quint tabs |
| [08-tabs/market-inspector.md](08-tabs/market-inspector.md) | Signal table, opposing pairs, topology proposals, adopt |
| [08-tabs/bot-swarm.md](08-tabs/bot-swarm.md) | Nodes, Smart Wires, wire credits, the fold-tranche book |
| [08-tabs/asset-charts.md](08-tabs/asset-charts.md) | One candlestick panel per traded symbol |
| [08-tabs/history.md](08-tabs/history.md) | Venue trade history, grading, gate analysis |
| [08-tabs/console.md](08-tabs/console.md) | Python log tail and the emitter signal stream |
| [08-tabs/system-status.md](08-tabs/system-status.md) | Emitter Network and Watchdog, the two halves that run today |
| [08-tabs/settings.md](08-tabs/settings.md) | Every control on the nine Settings pages, and what each page stores |
| [08-tabs/promotion-pipeline.md](08-tabs/promotion-pipeline.md) | How a strategy earns its way to real money |
| [08-tabs/alerts.md](08-tabs/alerts.md) | Notifications and Alerts: the Event Routing table, which events reach the message channels, and the engine that runs without the screen |

## Part 3 structure maps

Drawn by `python -m tools.butterfly_charts` from the code as it stands, one
chart for each module and each script.
[18-program-structure.md](18-program-structure.md) is the contents page.

| File | Covers |
| ---- | ------ |
| [18-program-structure.md](18-program-structure.md) | The contents page: the command, the tool, the page table and each cycle group as a chart |
| [18-program-structure/src.md](18-program-structure/src.md) | The modules at the top of `src/` |
| [18-program-structure/src-core.md](18-program-structure/src-core.md) | The modules in `src/core/` |
| [18-program-structure/src-exchange.md](18-program-structure/src-exchange.md) | The modules in `src/exchange/` |
| [18-program-structure/src-gui.md](18-program-structure/src-gui.md) | The modules at the top of `src/gui/` |
| [18-program-structure/src-gui-live_settings.md](18-program-structure/src-gui-live_settings.md) | The modules in `src/gui/live_settings/` |
| [18-program-structure/src-gui-main_tabs.md](18-program-structure/src-gui-main_tabs.md) | The modules in `src/gui/main_tabs/` |
| [18-program-structure/src-gui-paper.md](18-program-structure/src-gui-paper.md) | The modules in `src/gui/paper/` |
| [18-program-structure/src-gui-simulator.md](18-program-structure/src-gui-simulator.md) | The modules in `src/gui/simulator/` |
| [18-program-structure/src-gui-visualizer.md](18-program-structure/src-gui-visualizer.md) | The modules in `src/gui/visualizer/` |
| [18-program-structure/src-gui-widgets.md](18-program-structure/src-gui-widgets.md) | The modules in `src/gui/widgets/` |
| [18-program-structure/src-paper.md](18-program-structure/src-paper.md) | The modules in `src/paper/` |
| [18-program-structure/src-simulator.md](18-program-structure/src-simulator.md) | The modules in `src/simulator/` |
| [18-program-structure/src-stocks.md](18-program-structure/src-stocks.md) | The modules in `src/stocks/` |
| [18-program-structure/src-trading.md](18-program-structure/src-trading.md) | The modules at the top of `src/trading/` |
| [18-program-structure/src-trading-container.md](18-program-structure/src-trading-container.md) | The modules in `src/trading/container/` |
| [18-program-structure/src-trading-indicators.md](18-program-structure/src-trading-indicators.md) | The modules in `src/trading/indicators/` |
| [18-program-structure/src-trading-scrumming.md](18-program-structure/src-trading-scrumming.md) | The modules in `src/trading/scrumming/` |
| [18-program-structure/src-trading-stone_tablets.md](18-program-structure/src-trading-stone_tablets.md) | The modules in `src/trading/stone_tablets/` |
| [18-program-structure/scripts.md](18-program-structure/scripts.md) | The scripts in `src/gui/web/` |

## Part 10 sigil pages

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

## Figures

The manual carries 38 embedded images. They are captured output, so they are not
tracked. The extractor writes them to a directory under the repository root that
the ignore file excludes. [FIGURES.md](FIGURES.md) lists every one with its page,
index, file name, byte size, pixel size, and whether its page also carries text.

Where the extractor puts them:

```python
REPO_ROOT = Path(__file__).resolve().parents[1]     # tools/extract_product_manual.py
DEFAULT_FIGURES_DIR = REPO_ROOT / "artifacts" / "manual-figures"
```

That count of 38 covers the images the source PDF embeds. A deep walk of the
PDF's resource tree — every page's `/XObject`, recursing into every `/Form` —
returns the same 38, across 38 distinct objects, with none nested inside a form
and no inline image anywhere. Part 9 adds a second set:
[10-live-trade-history.md](10-live-trade-history.md) embeds 39 VWAP charts built
from the operator's venue export. They live one level down, in a directory of
their own under the same ignore rule, and [FIGURES.md](FIGURES.md) inventories
them beside the first set. Counting both sets, the built PDF embeds 77 images.

`splash-mark.png` under Part 3 belongs to neither set, so the built PDF embeds
78 images.

Now: the built PDF embeds 160 images, one for each image line in the pages it lays out (`tools/build_product_manual.py, in _figure_flowables`).

```
docs/manual/figures/            the 38 manual images and the 39 charts
```

## Extraction record

The source PDF and the operator's exchange CSV exports live outside this
repository and are not committed. `tools/extract_product_manual.py` takes the
PDF path as its `--pdf` parameter and writes both this directory and the figures
directory. It exits non-zero when the part files no longer hold every PDF token
in order.

`write_parts` compares each part file against the blocks the PDF produces. A
file holding a block the PDF does not produce stops the run before anything is
written; the refusal names the file, counts the blocks, and quotes the first
one. `--re-extract` rewrites the transcription and keeps those blocks where they
sit. That is the flag for a corrected PDF.

`PART_FILES` in that tool names the eight files the PDF is the source of. The
files under [08-tabs/](08-tabs/README.md),
[09-updates-and-versioning.md](../reference/09-updates-and-versioning.md),
[10-live-trade-history.md](10-live-trade-history.md),
[11-hop-protocol-and-rules-registry.md](../reference/11-hop-protocol-and-rules-registry.md),
[12-adr-index-and-glossary.md](12-adr-index-and-glossary.md) and
[13-live-evidence.md](../reference/13-live-evidence.md) and
[14-development-chronicle.md](../reference/14-development-chronicle.md) are not
among them and are never written.

- 44 pages, 9,759 whitespace-separated tokens, 38 embedded images.
- Page 24 and pages 36 to 44 extract zero visible characters.
- Every character decoded. Ten non-ASCII code points appear in the text: curly
  single and double quotes, bullet, em dash, en dash, ellipsis, copyright sign,
  and middle dot.

### Whitespace normalisation

The PDF holds justified text, so a line arrives with runs of spaces inside it and
a paragraph arrives broken across visual lines. Two normalisations were applied,
both whitespace only:

1. Inside a line, every run of spaces and tabs collapses to one space, and the
   lines of one paragraph join with one space between them.
2. Two paragraphs that straddle a page break join with one space. Both are in
   [04-manual-parts.md](04-manual-parts.md) and [06-trading-tab.md](06-trading-tab.md):
   the Asset Charts Tab entry that starts on page 8 and finishes on page 9, and
   the Scrumming Bot paragraph that starts on page 15 and finishes on page 16.

Compared token by token against the PDF, the transcription holds 9,759 tokens in
the same order, with no loss. The added sections in
[07-indicators.md](07-indicators.md) and [08-tabs.md](08-tabs.md) sit outside
that count. The five files the PDF is not the source of sit outside it in full.

### Headings

Heading level is markup, not text. Every heading takes its words from the manual,
with one exception: the H1 of [08-tabs.md](08-tabs.md) reads "Subsystem Tabs",
which is the manual's own phrase for those screens on page 14. Where the PDF runs
a bold heading into the paragraph beneath it, as it does for the two investment
notices in [02-legal.md](02-legal.md), the run stays one paragraph.

## Building the PDF

`tools/build_product_manual.py` renders this directory back into a PDF through
reportlab, taking its colours, type sizes and page grid from
`tools/design_system.py`.

```
python -m tools.build_product_manual
```

The build writes the PDF beside the figures, under the same ignore rule. The
shipped copy of that render is tracked one directory up, at
[../Acervator-Product-Manual.pdf](../Acervator-Product-Manual.pdf). Three flags
move the input directory, the figures directory and the output file.

```python
DEFAULT_DOCS_DIR = REPO_ROOT / "docs" / "manual"        # tools/build_product_manual.py
DEFAULT_FIGURES_DIR = REPO_ROOT / "docs" / "manual" / "figures"
DEFAULT_OUTPUT = REPO_ROOT / "artifacts" / "manual" / "Acervator-Product-Manual.pdf"
# artifacts/ is gitignored, so the built PDF is not in the tree

parser.add_argument("--docs-dir", type=Path, default=DEFAULT_DOCS_DIR)
parser.add_argument("--figures-dir", type=Path, default=DEFAULT_FIGURES_DIR)
parser.add_argument("--output", type=Path, default=DEFAULT_OUTPUT)
```

### One manual, and it names no traded asset

Two sentences on this page are overtaken. Each is quoted whole, with the
sentence that replaces it beneath.

> They live one level down, in a directory of their own under the same ignore
> rule, and [FIGURES.md](FIGURES.md) inventories them beside the first set.

All 77 images live together in `docs/manual/figures/`, tracked, and
[FIGURES.md](FIGURES.md) inventories both sets there.

Now: the folder holds 169 images, every one tracked (`tools/build_product_manual.py, in DEFAULT_FIGURES_DIR`).

> The build writes the PDF beside the figures, under the same ignore rule.

The build still writes into the ignored directory, and the tracked copy at
[../Acervator-Product-Manual.pdf](../Acervator-Product-Manual.pdf) is the one
this repository ships.

The shipped PDF names no traded asset. Every chart has its asset name painted
out of the pixels, every page carries a label such as `A01` in place of a
symbol, and the PDF's own text holds no symbol a reader could copy out. A build
that names the assets needs the unobscured charts and the unmasked pages, and
this repository carries neither.

The tool renumbers the parts of [04-manual-parts.md](04-manual-parts.md) from
one and sets its count word to match. It builds a table of contents down to the
second heading level, so every tab is a row with its own page number, and it
re-renders until each row names the page its heading reached. It exits non-zero
when a row names the wrong page, when a listed section is absent from the PDF,
when the part numbers repeat or skip, or when the count word disagrees with the
number of parts. A figure a part file references and `artifacts/manual-figures/`
does not hold stops the build by name.

### Where the builder reads the venue export

Three sentences on this page are overtaken. Each is quoted whole, with what the
code does today beneath it.

> Three flags move the input directory, the figures directory and the output
> file.

Four flags move them. `--evidence-dir` moves the venue input the builder draws
the evidence figures from, and it defaults to `artifacts/evidence-input/` under
the repository root.

```python
parser.add_argument("--evidence-dir", type=Path, default=EVIDENCE_DIR)
```

> Part 9 adds a second set:
> [10-live-trade-history.md](10-live-trade-history.md) embeds 39 VWAP charts built
> from the operator's venue export.

Part 9 embeds 40 VWAP charts. `_write_asset_vwap` in
`tools/build_product_manual.py` draws them from that export, one for each
labelled base and one combined view.

Now: Part 9 embeds 41 VWAP charts, one for each of the 40 labelled bases and the combined view (`tools/build_product_manual.py, in _write_asset_vwap`).

> Every chart has its asset name painted out of the pixels, every page carries a
> label such as `A01` in place of a symbol, and the PDF's own text holds no
> symbol a reader could copy out.

No VWAP chart has anything painted out. The builder writes the label where the
asset name would sit, through `_draw_vwap` and `_draw_combined`.

## Other document producers in this repository

The handoff documents, the archived development chronicle and the
missing-reference guard all name `generate_essay.py`, and it is not in the tree.
A log over every branch, filtered to additions, deletions and renames, returns no
commit that ever added it. The same query for the Japanese producer returns three
commits, so the query does find a file that once existed.

The query and its control:

```
git log --all --diff-filter=ADR --name-only -- generate_essay.py       # no commits, not in the tree
git log --all --diff-filter=ADR --name-only -- generate_essay_ja.py    # three commits
```

| Producer | Output |
| -------- | ------ |
| `generate_essay_ja.py` | The Japanese product manual, as a PDF, through reportlab |
| `generate_essay_localized.py` | The Acervator technical essay in English, Japanese, Spanish, French and German |
| `save_pdf_report` in `unreached/core/version_sweep.py` | A version-sweep report, written to the reports directory outside the repository |
| `write_report` in `src/simulator/parity_report.py` | One trade parity report per Simulator run, a Markdown file and a JSON sidecar, written to the `simulator` directory of the reports directory outside the repository |
| `generate_splash.py` under `deploy/kiosk/splash/` | The AcervatorOS boot splash image |

**Overtaken.** The `save_pdf_report` row stays whole above. That producer is now
`save_pdf_report` in `unreached/core/version_sweep.py`, and it has no importer
and no caller, so it produces a report only when a person runs
`python -m unreached.core.version_sweep --report` by hand. `write_report` in
`src/simulator/parity_report.py` is the only reached writer under the reports
directory, and it writes into the `simulator` subdirectory, so the top level of
that directory has no writer.
