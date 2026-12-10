# Acervator Product Manual

The manual's pages, one markdown file per part, and the map the build reads.
`python -m tools.build_product_manual` renders the pages the tables below list
into [../Acervator-Product-Manual.pdf](../Acervator-Product-Manual.pdf).

The part files from [01-title.md](01-title.md) to [08-tabs.md](08-tabs.md) carry
the operator's own text, transcribed from his PDF. His sentences stay word for
word. Under a sentence of his that the code has moved past sits one line
beginning Now:, which states what the code does today and cites it. Every other
passage is written from the code. The `NN-` prefix of a file is its own name and
carries no meaning; the Part column places a file in the manual.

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
| [10-live-trade-history.md](10-live-trade-history.md) | 9 | — | The evidence the build draws from the venue export: the charts per base, the pairs and the market cycles |
| [16-sigil-project.md](16-sigil-project.md) | 10 | — | The sigil project, closed with nothing built: the concept, the spine, what a hosted model allows, the measures, the build order with each row's status, and the nine coding sigils outside the design, which the write hook does not run |
| [FIGURES.md](FIGURES.md) | — | 15 to 44 | The figure inventory |

The Part column tells the build tool which manual part a file belongs to. A row
whose Part cell is an em dash is not manual text and is not rendered. An em dash
in the Manual pages column means that the operator's PDF is not that file's
source. The rows run in the order the PDF prints them, the first row is the title
page, and a new row here folds a further file into its part.

The reference pages live in [../reference/](../reference/README.md). They hold
research, history, process and evidence. This table has no row for them, and
`read_manifest` gives the PDF only the pages a row lists.

`tools/build_product_manual.py, in read_manifest`, which refuses a table and a
folder that disagree

```python
if not path.is_file():
    message = f"{readme.name} lists {link.group(1)}, absent from {docs_dir}"
    raise FileNotFoundError(message)
...
if unlisted:
    message = f"{readme.name} omits {', '.join(unlisted)}"
    raise ValueError(message)
```

[07-indicators.md](07-indicators.md) adds the twelve published formulae, the
departures the code takes from them, and the gate logic chain.
[08-tabs.md](08-tabs.md) orders its sections by the tab list in
[04-manual-parts.md](04-manual-parts.md), and Main Window opens the part. Each
tab has one page under [08-tabs/](08-tabs/README.md), and each subject on a page
keeps one current entry that a later change updates in place.

## Part 3 subsystem detail

Written from the code. Each file names the module behind a screen, the symbols
inside it, and the screen's state.

| File | Covers |
| ---- | ------ |
| [08-tabs/README.md](08-tabs/README.md) | Index of the files below, the live tab set, how a screen reaches its renderer |
| [08-tabs/portfolio-panels.md](08-tabs/portfolio-panels.md) | The header strip: spendable columns, counter cards, privacy dots |
| [08-tabs/simulator.md](08-tabs/simulator.md) | Live's tab forked over Stone Tablets: Validation, Back Test, Portfolio Battery, the gate-latch criterion, the replay layer |
| [08-tabs/paper-trader.md](08-tabs/paper-trader.md) | The Paper tab: Live's tab trading a fake budget against the venues' own data |
| [08-tabs/proof-of-accumulation.md](08-tabs/proof-of-accumulation.md) | The Proof of Accumulation design and the PoA and Quint tabs |
| [08-tabs/market-inspector.md](08-tabs/market-inspector.md) | Signal table, opposing pairs, topology proposals, adopt |
| [08-tabs/bot-swarm.md](08-tabs/bot-swarm.md) | Nodes, Smart Wires, wire credits, the fold-tranche book |
| [08-tabs/asset-charts.md](08-tabs/asset-charts.md) | One candlestick chart, stepped between the markets the bots trade and the markets ATA-SMP has called |
| [08-tabs/history.md](08-tabs/history.md) | Venue trade history, grading, gate analysis |
| [08-tabs/console.md](08-tabs/console.md) | Python log tail and the emitter signal stream |
| [08-tabs/system-status.md](08-tabs/system-status.md) | The Status tab's Emitter Network read-out, and the Watchdog that runs beside the application |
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

Every image the pages embed lives in `docs/manual/figures/`, tracked.
[FIGURES.md](FIGURES.md) lists each one, its set, and the page that describes
it. The build lays out one image for each image line in the pages it renders.

`tools/build_product_manual.py, in DEFAULT_FIGURES_DIR`

```python
DEFAULT_FIGURES_DIR = REPO_ROOT / "docs" / "manual" / "figures"
```

## Extraction record

`tools/extract_product_manual.py` transcribes the operator's PDF into the part
files `PART_FILES` names, given the PDF's path as `--pdf`, and writes its images
with `write_figures`. It exits non-zero when the part files no longer hold every
PDF token in order. The PDF and his venue exports live outside this repository.

`write_parts` compares each part file against the blocks the PDF produces. A
file holding a block the PDF does not produce stops the run before anything is
written, and the refusal names the file, counts the blocks, and quotes the first
one. `--re-extract` rewrites the transcription and keeps those blocks where they
sit, for a corrected PDF.

The PDF holds 44 pages, 9,759 whitespace-separated tokens and 38 images. Page 24
and pages 36 to 44 carry a figure and no text.

### Whitespace normalisation

The PDF holds justified text, so a line arrives with runs of spaces inside it and
a paragraph arrives broken across visual lines. Two normalisations apply, both
whitespace only:

1. Inside a line, every run of spaces and tabs collapses to one space, and the
   lines of one paragraph join with one space between them.
2. Two paragraphs that straddle a page break join with one space: the Asset
   Charts Tab entry in [04-manual-parts.md](04-manual-parts.md), from page 8 to
   page 9, and the Scrumming Bot paragraph in
   [06-trading-tab.md](06-trading-tab.md), from page 15 to page 16.

### Headings

Heading level is markup, not text. Every heading takes its words from the manual,
with one exception: the H1 of [08-tabs.md](08-tabs.md) reads "Subsystem Tabs",
the manual's own phrase for those screens on page 14 (`ADDED_HEADINGS`). Where
the PDF runs a bold heading into the paragraph beneath it, as it does for the
two investment notices in [02-legal.md](02-legal.md), the run stays one
paragraph.

## Building the PDF

`tools/build_product_manual.py` renders this folder into a PDF through
reportlab, taking its colours, type sizes and page grid from
`tools/design_system.py`. The build writes into `artifacts/manual/`, which git
ignores, and the copy the operator reads is tracked at
[../Acervator-Product-Manual.pdf](../Acervator-Product-Manual.pdf).

```
python -m tools.build_product_manual
```

The flags move the inputs and the outputs: `--docs-dir`, `--figures-dir` and
`--output` for the pages, the images and the PDF; `--evidence-dir` for the venue
export the evidence figures are drawn from, `artifacts/evidence-input/` by
default; `--deck` and `--operator-deck` for the evidence decks; and `--motd` for
the Minimum Opposing Trade Distance every base's pairs clear. `--measure` prints
the export's reading and `--fetch-candles` fills the candle cache, and neither
builds a PDF.

The build renumbers the parts of [04-manual-parts.md](04-manual-parts.md) from
one and sets its count word to match. It prints a table of contents down to the
second heading level, and it re-renders until each row names the page its
heading reached. It exits non-zero when a part number repeats or skips, when the
count word disagrees with the number of parts, when a listed section is absent
from the PDF, when the printed contents miss a level 1 or 2 heading, print a row
for no heading, or name a wrong page, or when markdown reaches a page as raw
text. A figure a page references and the figures folder does not hold stops the
build by name.

`tools/build_product_manual.py, in contents_misses`, which pairs each printed
row with its heading

```python
for entry in entries:
    stray = at + 1 < len(rows) and not row_shows(rows[at][0], entry.label)
    if stray and row_shows(rows[at + 1][0], entry.label):
        misses.append(f"contents row {rows[at][0]!r} names no heading")
        at += 1
```

The shipped PDF names no traded asset. Every chart and every page carries a
label such as `A01` in place of an asset's name, and the PDF's own text holds no
asset name a reader could copy out.

## Other document producers in this repository

| Producer | Output |
| -------- | ------ |
| `write_report` in `src/simulator/parity_report.py` | One trade parity report per Simulator run, a Markdown file and a JSON sidecar, in the `simulator` folder of the reports directory outside the repository |
| `save_pdf_report` in `unreached/core/version_sweep.py` | A version-sweep report, when a person runs `python -m unreached.core.version_sweep --report`; nothing imports it |
| `deploy/kiosk/splash/generate_splash.py` | The AcervatorOS boot splash image |
