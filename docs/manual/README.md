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

## Parts

The PDF prints seven parts in the order of this table, and each part holds one
kind of information. The order and the kinds follow
[Diátaxis](https://diataxis.fr/) and clause 8 of
[ISO/IEC/IEEE 26514:2022](https://www.iso.org/standard/77451.html). Part 0 is
the front matter, which prints after the cover and the contents with no part
number.

| Part | Title | Kind |
| ---- | ----- | ---- |
| 0 | Front Matter | none |
| 1 | Overview | explanation |
| 2 | Concepts | explanation |
| 3 | Operating Acervator | how-to |
| 4 | Reference | reference |
| 5 | Troubleshooting and Messages | reference |
| 6 | Appendix | evidence |

`tools/build_product_manual.py, in read_parts` reads the Part and Title cells.
His list of parts in [04-manual-parts.md](04-manual-parts.md) prints as he wrote
it. Its count, seven, must equal the number of rows here, and
`tools/build_product_manual.py, in verify_count_word` stops the build when it
does not.

```python
parts = [
    Part(number=int(row.cells[0]), title=row.cells[1])
    for row in sectioned_rows(readme.read_text(encoding="utf-8"))
    if row.heading == PARTS_HEADING
    and len(row.cells) >= MANIFEST_CELLS
    and row.cells[0].isdigit()
]
```

## Contents

| File | Part | Manual pages | Covers |
| ---- | ---- | ------------ | ------ |
| [01-title.md](01-title.md) | 0 | 1 | Title and the epigraph |
| [02-legal.md](02-legal.md) | 0 | 2 to 4 | Copyright, contact, legal disclaimers, algorithmic-trading risk |
| [04-manual-parts.md](04-manual-parts.md) | 0 | 8 to 9 | The manual's own part list and tab list |
| [03-executive-summary.md](03-executive-summary.md) | 1 | 5 to 7 | Executive summary, origin of the method, support addresses |
| [05-novel-concepts.md](05-novel-concepts.md) | 2 | 10 to 14 | Novel concepts and patent candidate catalogue, entries 1 to 17 |
| [06-trading-tab.md](06-trading-tab.md) | 3 | 14 to 27 | System architecture, then the Trading Tab walkthrough |
| [08-tabs.md](08-tabs.md) | 3 | 29 to 44 | Main Window, Market Inspector and Asset Charts, and the pointers to every other screen's own section under [08-tabs/](08-tabs/README.md) |
| [07-indicators.md](07-indicators.md) | 4 | 27 to 29 | Indicator Voting Panel and the twelve indicators |
| [12-adr-index-and-glossary.md](12-adr-index-and-glossary.md) | 4 | — | Where a decision is recorded, and the glossary anchored to the modules behind it |
| [FIGURES.md](FIGURES.md) | 4 | 15 to 44 | The figure inventory |
| [08-tabs/alerts.md](08-tabs/alerts.md) | 5 | — | Notifications and Alerts: the Event Routing table, which events reach the message channels, and the engine that runs without the screen |
| [10-live-trade-history.md](10-live-trade-history.md) | 6 | — | The evidence the build draws from the History store and the venue export: the charts per base, the pairs and the market cycles |
| [20-ta-report.md](20-ta-report.md) | 6 | — | The TA Report: where the automatic trades filled against the Bollinger bands, what held them, the twelve voters, each asset against HODL, each asset's deepest fall of held value, the cause where a bot holds fewer units than HODL, and the ten Department Leads' reading |
| [19-innovation-score.md](19-innovation-score.md) | 6 | — | The Innovation Score: the numbered feature table, each criterion with its weight and source, and the progress since the first assessment |

The Part column tells the build which part a file belongs to. A row with no
number there takes the part its table's heading names, and a row left with
neither is listed and not rendered. An em dash in the Manual pages column means
that the operator's PDF is not that file's source. Each part prints its rows in
the order the tables list them, the first row is the title page, and a new row
here folds a further file into its part.

The troubleshooting part holds the alerts page. The refusal text each screen
shows stays on the page of that screen.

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

## Part 4 structure maps

Drawn by `python -m tools.butterfly_charts` from the code as it stands, one
chart for each module and each script.
[18-program-structure.md](18-program-structure.md) is the contents page. Each
chart sits under a level 3 heading, below the levels the contents list, so the
manual's contents name each page and no module:
`tools/butterfly_charts.py, in CHART_HEADING`.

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
| [18-program-structure/src-simulator-clone.md](18-program-structure/src-simulator-clone.md) | The modules at the top of `src/simulator/clone/` |
| [18-program-structure/src-simulator-clone-core.md](18-program-structure/src-simulator-clone-core.md) | The modules in `src/simulator/clone/core/` |
| [18-program-structure/src-simulator-clone-exchange.md](18-program-structure/src-simulator-clone-exchange.md) | The modules in `src/simulator/clone/exchange/` |
| [18-program-structure/src-simulator-clone-gui.md](18-program-structure/src-simulator-clone-gui.md) | The modules at the top of `src/simulator/clone/gui/` |
| [18-program-structure/src-simulator-clone-gui-main_tabs.md](18-program-structure/src-simulator-clone-gui-main_tabs.md) | The modules in `src/simulator/clone/gui/main_tabs/` |
| [18-program-structure/src-simulator-clone-stocks.md](18-program-structure/src-simulator-clone-stocks.md) | The modules in `src/simulator/clone/stocks/` |
| [18-program-structure/src-simulator-clone-trading.md](18-program-structure/src-simulator-clone-trading.md) | The modules at the top of `src/simulator/clone/trading/` |
| [18-program-structure/src-simulator-clone-trading-container.md](18-program-structure/src-simulator-clone-trading-container.md) | The modules in `src/simulator/clone/trading/container/` |
| [18-program-structure/src-simulator-clone-trading-indicators.md](18-program-structure/src-simulator-clone-trading-indicators.md) | The modules in `src/simulator/clone/trading/indicators/` |
| [18-program-structure/src-simulator-clone-trading-scrumming.md](18-program-structure/src-simulator-clone-trading-scrumming.md) | The modules in `src/simulator/clone/trading/scrumming/` |
| [18-program-structure/src-simulator-clone-trading-stone_tablets.md](18-program-structure/src-simulator-clone-trading-stone_tablets.md) | The modules in `src/simulator/clone/trading/stone_tablets/` |
| [18-program-structure/src-stocks.md](18-program-structure/src-stocks.md) | The modules in `src/stocks/` |
| [18-program-structure/src-trading.md](18-program-structure/src-trading.md) | The modules at the top of `src/trading/` |
| [18-program-structure/src-trading-container.md](18-program-structure/src-trading-container.md) | The modules in `src/trading/container/` |
| [18-program-structure/src-trading-indicators.md](18-program-structure/src-trading-indicators.md) | The modules in `src/trading/indicators/` |
| [18-program-structure/src-trading-scrumming.md](18-program-structure/src-trading-scrumming.md) | The modules in `src/trading/scrumming/` |
| [18-program-structure/src-trading-stone_tablets.md](18-program-structure/src-trading-stone_tablets.md) | The modules in `src/trading/stone_tablets/` |
| [18-program-structure/scripts.md](18-program-structure/scripts.md) | The scripts in `src/gui/web/` |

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

`--page` renders one markdown page alone to `--page-output`, and builds nothing
else. The TA Report PDF beside the manual PDF is drawn that way.

The build prints the parts of the Parts table, and every part but the front
matter opens on its number and its title. It prints a table of contents down to
the second heading level, and it re-renders until each row names the page its
heading reached. It exits non-zero when a part number repeats or skips, when the
count in his list of parts differs from the rows of the Parts table, when a
listed section is absent from the PDF, when a contents row opens with a date or
names a code file, when the printed contents miss a level 1 or 2 heading, print
a row for no heading, or name a wrong page, or when markdown reaches a page as
raw text. A figure a page references and the figures folder does not hold stops
the build by name.

Each contents row is a link that opens the page it names
(`tools/build_product_manual.py, in TocRow`).

`tools/build_product_manual.py, in contents_misses`, which pairs each printed
row with its heading

```python
for entry in entries:
    stray = at + 1 < len(rows) and not row_shows(rows[at][0], entry.label)
    if stray and row_shows(rows[at + 1][0], entry.label):
        misses.append(f"contents row {rows[at][0]!r} names no heading")
        at += 1
```

`tools/build_product_manual.py, in verify_contents_map`, which fails a contents
row that opens with a date or names a code file

```python
dated = [entry.label for entry in entries if DATED_LABEL.match(entry.label)]
coded = [entry.label for entry in entries if CODE_FILE_LABEL.search(entry.label)]
```

The build draws a Mermaid chart as a butterfly when one box touches every
arrow. The boxes that point to that box stand on its left, and the boxes it
points to stand on its right. If one column on each side makes the chart taller
than its width, each side gets more columns. The build uses the number of
columns that makes the chart shortest inside the page's frame. When two numbers
give the same height, it uses the smaller number. The boxes read from left to
right, one column after the next. In each column they read from top to bottom,
in the order of the chart's lines. The arrows of each column join one vertical
line, and these lines join one line at the level of the middle box.

`tools/build_product_manual.py, in butterfly`, which keeps one column on each
side unless the chart is taller than its width

```python
standing = ButterflyDrawing(form, hub_box, (left, right), columns)
tall = max(_stack_height(left), _stack_height(right), hub_box.height)
if tall <= columns.width:
    return standing
shortest = _shortest_sides(
    sides, (left_gap, right_gap), room - hub_box.width, decisions
)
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
