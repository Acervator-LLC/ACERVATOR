# Version Tracking

Reference. Where the running version number comes from, what each part of it
says, and the gate a release passes before any surface carries a new one.

## Recent updates

`CHANGELOG.md` at the repository root is the update record. It follows Keep a
Changelog and groups entries under six headings. It currently carries an
unreleased heading with no entry beneath it, so outside that file the commit
history is the only record of what changed.

The instruction that file gives its own writers, and the one heading it carries:

```
Group entries under `Added`, `Changed`, `Deprecated`, `Removed`, `Fixed` or
`Security`.

## [Unreleased]
```

## Where the number comes from

One resolver answers the version, and no file in the tree writes it down. The
package initialiser calls the resolver once at import and binds the answer.

### The tag-pattern sentence, overtaken

OVERTAKEN, quoted whole:

> "It runs `git describe` against a tag pattern that admits only a tag beginning
> with a v and a digit, then turns that output into the reported string."

```python
TAG_GLOB = "v[0-9]*"                        # src/_version.py
```

**Overtaken.** That whole sentence, and the correction under it, stay here:

> "It runs `git describe` against a tag pattern that admits only a tag beginning
> with a v and a digit, then turns that output into the reported string."

> True today: the match is one exact tag name, not a pattern. `src/_version.py`
> builds `RELEASE_TAG` as a v in front of the release number, and `describe`
> hands that one name to git as the only eligible tag. A machine missing that tag
> gets no version from a nearer one.

The resolver reads no tag at all. It reads the two facts that belong to the
commit itself — the date the commit records and the commit's own id — and a tag,
a branch and the history above HEAD change neither of them.

```python
MOMENT_FORMAT = "%Y%m%d.%H%M"               # src/_version.py
COMMIT_DIGITS = 12
def utc_moment(seconds: str) -> str: ...
def read_stamp(root: str | Path) -> str: ...
def format_stamp(text: str) -> str: ...
def resolve_version(root: str | Path | None = None) -> str: ...

__version__ = resolve_version()             # src/__init__.py
```

Two git calls answer those facts, and both live in `src/_version.py`.

```python
def commit_stamp(root: str | Path) -> str: ...    # src/_version.py
def tree_is_dirty(root: str | Path) -> bool: ...
```

### The three resolver checks, overtaken

OVERTAKEN, quoted whole:

> "Three checks hold that shape in place. The first fails the moment the package
> initialiser gains a written-in number. The second drives a tree whose nearest
> tag is a local backup name and asserts the resolver skips it. The third drives
> the same tree without the tag pattern and asserts the backup tag does come
> back. That last one is the control on the second: without it, a green could
> mean nothing more than a tree carrying no backup tag."

```python
def test_src_init_holds_no_version_literal() -> None: ...       # test_version_resolution
def test_a_backup_tag_never_becomes_the_version(tmp_path) -> None: ...
def test_the_unguarded_form_would_adopt_a_backup_tag(tmp_path) -> None: ...
```

True today: no check holds the shape. The file named above is not in the tree,
and the repository tracks one Python module under `tests/`, its own conftest.

**Overtaken.** That correction stays whole here:

> The code still carries the guard. `src/_version.py`, in `read_stamp`, hands git
> no tag name, so a local backup tag is never eligible.

No tag guard is needed now. `src/_version.py`, in `read_stamp`, asks git for
HEAD's own date and id, and no tag of any name can be chosen or missed. The
package initialiser holds no written-in number and reads the resolver instead.

**Overtaken.** These two sentences stay whole here:

> One resolver answers the version, and no file in the tree writes it down. It runs
> `git describe` against a tag pattern that admits only a tag beginning with a v
> and a digit, then turns that output into the reported string.

And that correction stays whole here:

> The resolver declares the release number. The git call no longer decides it. That
> call matches the one tag the declared release names, and it adds the build count
> and the commit after a `+`.

The resolver declares the release number. The git calls no longer decide it.
They read HEAD alone, and they add the commit's date and the commit's id after
a `+`.

```python
RELEASE                                     # src/_version.py, the declared release
UNRESOLVED_LOCAL = "unknown"
UNKNOWN_VERSION = f"{RELEASE}+{UNRESOLVED_LOCAL}"
```

And that correction stays whole here:

> One commit reports one release number in every state. When the git call cannot
> derive a build count, the version says so and never takes one from an older tag.

One commit reports one version on every machine. A tag, a branch, a clone's
depth and a clone's object count are all absent from the answer.

| what the machine holds | what the version carries |
| --- | --- |
| HEAD and any tags | the release, the commit's date and the commit's id |
| HEAD and no tags | the release, the commit's date and the commit's id |
| HEAD at depth one | the release, the commit's date and the commit's id |
| no git history | the release and the absent word |

## What the string says

**Overtaken.** That passage stays whole here:

> The formatter returns a bare release number for one state only: a clean tree
> sitting exactly on a version tag. Distance past the tag, a modified working tree,
> and an unreachable version tag each append a PEP 440 local segment after a `+`.

The formatter always appends a PEP 440 local segment after a `+`, and the
segment names the tree. Two terms when git answers — the date the commit
records and the first `COMMIT_DIGITS` of the commit's id — one more term when
the working tree differs from that commit, and one word when git answers
nothing.

```python
def format_stamp(text: str) -> str: ...         # src/_version.py
```

```
0.2.0+20261009.2122.g45daf9564bec          the commit, clean
0.2.0+20261009.2122.g45daf9564bec.dirty    the commit, with uncommitted edits
0.2.0+unknown                              no git answer
```

The date and time are the commit's committer time in UTC. git gives that time
as seconds since 1970, and `utc_moment` turns the seconds into the text, so
neither the zone the commit records nor the zone of the machine that reads it
reaches the number. The number therefore sorts by committer time: commit
3d9ab8c4, made at 22:05 +0000 on 27 November 2026, reads 20261127.2205, and
commit 67c22c94, made later at 19:30 -0800 the same day, reads 20261128.0330.
The folder name, the window title and the release name all carry that same
text. The id is cut to a fixed width, because git's
own abbreviation grows with a clone's object count and would otherwise give one
commit two widths.

```python
def commit_stamp(root: str | Path) -> str:      # src/_version.py
    return git_output(root, "log", "-1", "--format=%ct %H")

def utc_moment(seconds: str) -> str:            # src/_version.py
    ...
    moment = datetime.fromtimestamp(int(seconds), tz=timezone.utc)
    ...
    return moment.strftime(MOMENT_FORMAT)
```

### The formatter check, overtaken

OVERTAKEN, quoted whole:

> "One check asserts every other shape carries that `+`."

```python
def test_only_an_exact_clean_tag_reports_a_release_number(described: str) -> None: ...  # test_version_resolution
```

True today: no check asserts it. The file named above is not in the tree. No
state returns a bare release number any more, and that correction stays whole
here:

> The formatter itself carries the rule: it returns the bare release number only
> when its local list comes out empty, and the list stays empty only at distance
> zero on a clean tree.

**Overtaken.** These sentences, and the correction under them, stay here:

> Two things follow. The number on a working checkout is rarely a release
> number, and the distance term inside it counts commits, not features. And the
> version tag the operator's own tree describes from is local to that machine:
> `git ls-remote --tags` lists an older version tag alone, so a fresh clone
> resolves a lower release number from the same commit.

> The server carries both version tags. The newer one is an annotated tag, so the
> listing prints it twice, once for the tag object and once for the commit it
> points at. A fresh clone reports the release number the tree declares, and the
> release number no longer moves when a tag is absent.

There is no distance term. A distance from a tag counts the commits a tag
cannot reach, and that count is equal for many commits, so it names none of
them. Two commits measured on 2026-10-09 both counted 2294 from the release
tag: the head of the working branch, and the commit the newest published
release was built from. The number the operator read was the same on both, and
the code in them was not.

```
45daf956   2294 commits from the release tag, on the working branch
4853d342   2294 commits from the release tag, on the published branch
```

Tags no longer reach the version at all, so which tags a clone holds, and
whether the remote carries them, changes nothing.

## The six readers

Six modules read the resolved version, and none of them restates it.

- `src/__init__.py` — calls the resolver once at import and binds the answer.
- `main.py` reads the cached `src.__version__` for its startup log line, the
  application version and the splash paint, and falls back to the resolver and
  the baked reader when it checks a bundle against the source tree beside it.
- `tools/spec_common.py` bakes it into a build.
- `tools/build_release_zip.py` reads it for the release archive.
- `tools/capture_live_baseline.py` stamps a captured baseline with it.
- `unreached/core/version_sweep.py` takes it as the canonical value and reports any
  literal that shadows it.

**Overtaken.** That first sentence stays whole here:

> Six modules read the resolved version, and none of them restates it.

Twelve modules read it. Eleven already did, and the stocks About box is the
twelfth.

```
main.py                                         src/__init__.py
unreached/core/version_sweep.py                       src/gui/main_window.py
src/gui/main_tabs/main_window_surface.py        src/simulator/parity_report.py
src/gui/main_tabs/splash_screen_surface.py      src/trading/live_monitor.py
src/gui/main_tabs/stock_main_window_surface.py  tools/build_release_zip.py
tools/capture_live_baseline.py                  tools/spec_common.py
```

**Overtaken again.** Both lines above that name the sweep stay whole:

> `unreached/core/version_sweep.py` takes it as the canonical value and reports any
> literal that shadows it.

The sweep now lives at `unreached/core/version_sweep.py`. Eleven of the twelve
readers are reached by the running program. The sweep is the twelfth and has no
importer and no caller, so a literal shadowing the version is reported to nobody
unless a person runs `python -m unreached.core.version_sweep` by hand.

### What the About box tells the operator

Help holds About on the crypto window and on the stock window. The box names
the build the operator is running. It reads the same answer the title bar
carries, so the two cannot name different builds on one screen.

`src/gui/main_tabs/main_window_surface.py` — the crypto box

```python
ABOUT_TEXT_FORMAT = (
    "Acervator v{version}\n\n"
    "A multi-exchange crypto auto-trading platform.\n"
    ...
)


def about_text() -> str:
    return ABOUT_TEXT_FORMAT.format(
        version=running_version(), indicator_count=len(DEFAULT_WEIGHTS)
    )
```

The stock window and its surface read one declaration. The surface fills the
text, and the window draws what it is handed, so the heading moves in one edit.

`src/gui/main_tabs/stock_main_window_surface.py` — the stocks box

```python
def about_box() -> dict:
    """The box the Help menu shows."""
    return {"title": ABOUT_TITLE, "text": about_text()}
```

`unreached/gui/stock_main_window.py` — the window draws what the surface hands it

```python
def _show_about(self):
    box = about_box()
    QMessageBox.about(self, box["title"], box["text"])
```

Neither box carries a typed number. A release that moves carries both boxes
with it, and no source edit follows a release.

## What a frozen bundle carries

A bundle ships no repository, so the git call finds nothing, returns an empty
string, and the resolver falls through to the baked file. Two spec helpers
resolve the version at build time and write it into a build subdirectory under a
fixed file name. The second returns the pair that places that file inside the
bundle, where the baked reader reads it back.

```python
BAKED_FILENAME = "_baked_version.txt"                   # src/_version.py
def read_baked_version(root: str | Path) -> str: ...

BAKE_SUBDIR = os.path.join("build", "version")          # tools/spec_common.py
def read_acervator_version(project_root: str) -> str: ...
def bake_version_datas(project_root: str) -> list[tuple[str, str]]: ...
```

The frozen check makes a bundle prefer the baked value even when a repository
sits around it, so a bundle unpacked inside a checkout reports its own build
number rather than the enclosing tree's.

```python
def is_frozen() -> bool: ...        # src/_version.py
```

### The two frozen-bundle checks, overtaken

OVERTAKEN, quoted whole:

> "Two tests drive it: one with a repository around the bundle, one with git
> taken away."

```python
def test_a_frozen_bundle_prefers_the_baked_value_over_a_repository() -> None: ...   # test_version_resolution
def test_a_baked_tree_keeps_its_version_after_git_is_removed() -> None: ...
```

True today: no check drives it. The file named above is not in the tree. That
sentence stays whole here:

> The resolver still reads the baked file first inside a bundle, and `describe`
> returns an empty string for any directory holding no `.git`, so an unpacked
> bundle cannot adopt the enclosing tree's number.

`read_stamp` is the function that now returns that empty string, and the rest of
the sentence holds.

### What each variant ships

`datas_candidates` names every source folder a build copies into the bundle.
Four folders go into every variant. The Electron shell files go into a React
build alone.

| source folder | place in the bundle | qt | react |
| --- | --- | --- | --- |
| `src` | `src` | yes | yes |
| `resources` | `resources` | yes | yes |
| `data/historical` | `data/historical` | yes | yes |
| `desktop/renderer` | `desktop/renderer` | yes | yes |
| `desktop/main.js`, `desktop/preload.js`, `desktop/package.json` | `desktop` | no | yes |
| `desktop/node_modules/electron/dist` | `desktop/node_modules/electron/dist` | no | yes |

The renderer folder holds the page host that every React panel reads. The
Status tab is a React panel under both builds, so both bundles carry that
folder.

```python
SHELL_RENDERER = "renderer"                     # tools/spec_common.py
def renderer_candidate(project_root: str) -> tuple[str, str]: ...
def shell_candidates(project_root: str) -> list[tuple[str, str]]: ...
def datas_candidates(project_root: str, variant: str) -> list[tuple[str, str]]: ...
```

`build_graceful_datas` prints and skips a source folder that is not on disk. A
clone that never installed the shell therefore builds with no Electron runtime.

### No compiled Python folders reach a bundle

Python leaves a `__pycache__` folder beside every package it has imported. A
build copies the whole `src` folder into the bundle, so those folders were
copied with it. Measured on this tree, the source folder holds 19 of them and
166 compiled files.

`tools/spec_common.py, in files_outside_cache_dirs` expands a source folder one
file at a time and leaves out every compiled folder and every loose compiled
file. `build_graceful_datas` calls it for each source folder that is a folder,
so the list the spec hands the packager names no compiled file.

```python
CACHE_DIRNAME = "__pycache__"                   # tools/spec_common.py
COMPILED_SUFFIXES: tuple[str, ...] = (".pyc", ".pyo")
def files_outside_cache_dirs(src_path: str, dest_path: str) -> list[tuple[str, str]]: ...
```

| what a build copies | before | after |
| --- | --- | --- |
| files in a React build | 1,304 | 1,138 |
| files in a Qt build | 1,228 | 1,062 |
| compiled folders in the bundle | 19 | 0 |
| compiled files in the bundle | 166 | 0 |

Every other file is unchanged. The two file lists were compared whole, and the
new one holds exactly the old one less its compiled files.

### Reachability decides which source modules a bundle carries

A build used to force every module under the source folder into the bundle,
reached or not. It now forces in only the modules the entry point can import,
and leaves the source file of every other module out of the copied list.

A module counts as reachable when three readings join. The first is the import
walk from the entry point, following every import statement, at module level and
inside a function. The second adds each parent package of anything that walk
found. The third adds every module under a prefix the program joins a name onto
before asking Python for the module by that name, because no import statement
names those.

```python
ENTRY_SCRIPT = "main.py"                        # tools/spec_common.py
DYNAMIC_IMPORT_PREFIXES: tuple[str, ...] = (
    "src.gui.main_tabs.", "src.gui.paper.", "src.gui.simulator.",
)
def reachable_src_modules(project_root: str) -> frozenset[str]: ...
def reachable_only(module_names: list[str], project_root: str) -> list[str]: ...
def unreachable_src_files(project_root: str) -> frozenset[str]: ...
def files_outside_cache_dirs(
    src_path: str, dest_path: str, left_out: frozenset[str] = frozenset()
) -> list[tuple[str, str]]: ...
```

The folder walker shown in the section above now takes a third argument, and
the signature in this block is the current one. `build_graceful_datas` reads
the paths once and passes them to every folder it expands.

Measured on this tree, the source folder holds 497 modules, 468 of them
reachable and 29 not. Among the 29 are the launcher the entry point refuses to
use, the two React strips no window builds, and the chart module whose only
reader is the manual builder.

| what a build carries | before | after |
| --- | --- | --- |
| files in a React build | 1,138 | 1,109 |
| files in a Qt build | 1,062 | 1,033 |
| source modules forced in | 497 | 468 |

Every other file is unchanged. The two file lists were compared whole, and the
new one holds exactly the old one less those 29 source files, with nothing added.

The reading can miss. A module named from a value read while the program runs, a
module that resolves only because a sibling touched it, and a new by-name import
under a prefix nobody adds here would each read as unreachable. A miss would cost
an import error at the moment the operator opens the screen that needs the
module.

One thing keeps a miss out of the operator's way. The module list is subtracted
from and never replaced, so the packager's own import walk still runs and still
pulls in whatever it reaches. A name dropped here that something imports stays in
the bundle.

### The folder-prefix reading, overtaken

OVERTAKEN, quoted whole:

> "The third adds every module under a prefix the program joins a name onto
> before asking Python for the module by that name, because no import statement
> names those."

The line of the block above that names those prefixes, quoted whole:

```python
DYNAMIC_IMPORT_PREFIXES: tuple[str, ...] = (
    "src.gui.main_tabs.", "src.gui.paper.", "src.gui.simulator.",
)
```

True today: no folder name decides anything. The third reading now reads the
joining call itself and tries the text in that same file against it, so a module
reaches the build when something names it and never because of the folder it
sits in.

```python
DYNAMIC_IMPORT_CALL = "import_module"           # tools/spec_common.py
def _joined_import_prefixes(tree: ast.Module) -> set[str]: ...
def _dynamic_src_names(tree: ast.Module, held: dict[str, str]) -> set[str]: ...
```

Measured on the same tree either side of the change: 469 modules reached, 29
not, and the two sets are identical. The change carries nothing new into a
build and takes nothing out of one. What it ends is a file shipping because of
where it sits: a module placed in one of those three folders that nothing names
read as reached before and reads as unreached now.

The whole rule, the readings, the build log and the 29 names have a page of
their own: [17-what-the-build-includes.md](17-what-the-build-includes.md).

The module figures above this section are also overtaken. The tree held 497
modules when they were taken and holds 498 now, with 469 reached rather than
468. The 29 unreached are the same count and `src.gui.journal_tab` is among
them.

### The packager's own walk, overtaken

OVERTAKEN, quoted whole:

> "One thing keeps a miss out of the operator's way. The module list is
> subtracted from and never replaced, so the packager's own import walk still
> runs and still pulls in whatever it reaches. A name dropped here that
> something imports stays in the bundle."

True today: that holds for a module nothing reaches. A module that only a screen
the window never builds reaches is also named to the packager as a module to
refuse. It leaves the bundle even though an import line in a builder that never
runs still names it.

```python
def excludes_for(project_root: str) -> list[str]: ...   # tools/spec_common.py
```

Ten modules leave this way on this tree. The rule, the three marks it reads and
the ten names are on [17-what-the-build-includes.md](17-what-the-build-includes.md),
under "A screen the window never builds".

### What the bundle's own archive holds

A folder listing of a bundle cannot say which packages it carries. A package
written in pure Python ships inside the executable's own archive and has no
folder on disk, so a directory walk answers zero for a package that ships and
zero for one that does not. The reading comes from the archive's own table of
contents.

```
python -m PyInstaller.utils.cliutils.archive_viewer --list --recursive <the bundle executable>
```

Measured on the two Windows builds either side of the reachability change, and
on both variants of each. Both variants of one build answer the same figures,
because both read one module list.

| what the bundle holds | before | after | removed |
| --- | --- | --- | --- |
| archive entries | 4,033 | 4,003 | 30 |
| archive bytes, uncompressed | 42,416,549 | 42,101,085 | 315,464 |
| source modules in the archive | 497 | 468 | 29 |
| files in the bundle folder | 5,222 | 5,193 | 29 |
| bytes in the 29 source files | 444,627 | 0 | 444,627 |
| bytes in the executable | 42,664,299 | 42,348,835 | 315,464 |

A launch therefore carries 760,091 fewer bytes. The whole bundle folder reads
779,193 bytes smaller, and the extra 19,102 bytes belong to two days of other
commits that sit between the two builds, not to the exclusion.

The thirtieth archive entry is a Python date-and-plist library. Its only reader
in the tree is the USB authentication module, which is one of the 29, so nothing
reaches it any more and it leaves with them.

The archive's source-module set and the tree's reachable set were compared whole
on both variants. They are identical at 468 names each: nothing reachable is
absent, nothing unreachable is present, and none of the 29 survives. So the
exclusion removed nothing a running path reaches.

Two package names read against the same listing show that a zero is a reading
rather than a pattern matching nothing. The exchange library, which the build
declares and the order path needs, answers 430 entries. The plotting library,
which the exclude list names, answers none.

The third reading is the one a folder listing gets wrong. The web client the
live monitor imports reads **no** folder entries and **23** archive entries on
the same bundle, which is why the folder listing is never the reading.

### No mark in the tree says a screen is unfinished

A build cannot hold an unfinished screen back, because nothing in the tree
declares that a screen is unfinished. Measured over the source folder: no
completeness field per screen, and no marker word. The 35 unwritten base-class
methods are a different thing, and `src/core/feature_telemetry.py` reports a
feature nothing has called only after the operator has used the application.

In development.

### The startup cleanup stays inside the program's own code

`main.py` runs a cleanup before anything else starts. It walks the folders
`PROGRAM_CODE_DIRS` names, which is the source folder alone, plus the program
root's own compiled folder. It never walks the program root itself, so a build
folder, a node package folder or a log folder beside the entry point is never
read.

```python
PROGRAM_CODE_DIRS = ("src",)                    # main.py
def _cache_dirs(root, code_dirs): ...
def _sweep_pycache(root, code_dirs): ...
```

Driven over a throwaway folder shaped like the repository root, whose build
folder held two bundles carrying four compiled folders between them, the
cleanup touched five files. All five sit under the source folder or the root's
own compiled folder, and none sits inside the build folder. The same cleanup
with no folder limit touched twelve files, four of them inside the build folder.

The cleanup rebuilds a compiled file that records only a clock reading. Driven
over a copy of the shipped React bundle's own source folder, the first launch
rebuilt 139 files in 1.192 seconds, and every launch after kept them in 0.060
seconds. The same folder with its compiled files left out reads 0.002 seconds on
every launch, which is what a bundle built by the spec above now gives.

### Where the wait before the splash goes

Twenty-five stages run before a splash object exists. Each was timed on the
entry point's own stage order, with the home directory redirected, the screen
drawn offscreen, and every network call to another machine refused.

| the stage | seconds |
| --- | --- |
| the window's construction, thirteen tab steps inside it | 0.929 |
| the window module and the state modules, imported | 0.449 |
| the entry point itself, with the cache sweep inside it | 0.347 |
| the key store | 0.139 |
| the settings, log and bot modules, imported | 0.102 |
| the Qt library, imported | 0.053 |
| the stone tablet index, 406 tablets | 0.030 |
| the other eighteen stages in all | 0.026 |
| total to the splash | 2.077 |

Three warm launches read 2.077, 2.057 and 2.096 seconds, a spread of 0.039
seconds. The first launch in a fresh folder reads 4.611 seconds, because it
compiles the source the cache sweep has nothing stored for. Four stages carry 91
per cent of the wait, and the window is 45 per cent on its own.

The figures belong to the stages they name. A fourth launch with 0.300 seconds
added inside the window's construction read 1.229 seconds for that stage against
0.929, while the import stage beside it stayed inside its own 0.019 second
spread.

Three of the twenty-five stages have to run before a splash pixel can exist: the
application object, the theme, and the splash's own paint module. They take
0.013 seconds between them. The other 2.064 seconds is work a splash does not
need, so the order looks like it could simply be swapped.

It cannot, and the splash's own clock is the reason. The splash paints
everything at a master alpha the moment decides, and that moment starts at zero
and advances only on a 25 millisecond timer.

```python
TIMER_INTERVAL_MS = 25          # src/gui/main_tabs/splash_screen_surface.py
TICK_SECONDS = 0.025
MASTER_RISE_S = 1.0
FULL_ALPHA = 255
def master_alpha(t: Any) -> int: ...
```

Driven through that module, the first frame answers an alpha of **0**, and the
frame at one second answers **255**. Driven on a real timer, a 25 millisecond
timer fires **0** times in one second while no event loop is running, and **31**
times in one second once it is. The loop starts after every stage in the table
above. A splash shown before the window would therefore be a window painting
nothing, for as long as the window takes to build.

Moving the splash earlier is not a change this reading supports. What would
give the operator a pixel sooner is a shorter window construction, which is the
thirteen tab steps the launch already reports one by one.

### Which outside packages a bundle carries

The application uses 21 packages that are not part of Python itself. Eighteen of
them are declared as requirements. Three are named by code that guards its own
absence, and the dependency list records why none of the three is owed.

The import set holds 20 of those packages now, and 17 of the 20 are declared.
`scipy` left it when `pearson_correlation` in `src/trading/pair_selection.py`
took over the correlation test, and no module under `src/` names `scipy` any
more.

A build does not install every declared package. It installs the core set plus
two named groups, so a package declared in any other group never reaches the
bundle. Two further names are installed and then deliberately left out.

```python
CONSUMER_EXTRAS["build"] = ("build", "report")   # tools/deps.py
EXCLUDES = ("tkinter", "matplotlib", "PIL", ...)  # tools/spec_common.py
```

Counts below were read from the published Windows bundle. A package written in
pure Python ships inside one archive rather than as its own folder, so a folder
listing alone cannot answer whether a package shipped. The ccxt row is the proof:
the application imports it in nine places, and it has no folder.

| package | declared | the build installs it | in the bundle |
| --- | --- | --- | --- |
| PySide6 | core | yes | yes |
| ccxt | core | yes | yes, 430 modules, no folder |
| scipy | core | yes | yes, 500 modules |
| statsmodels | core | yes | yes, 163 modules |
| pandas | core | yes | yes, 280 modules |
| numpy | core | yes | yes, 140 modules |
| cryptography | core | yes | yes |
| aiohttp | core | yes | yes |
| keyring | core | yes | yes |
| certifi | core | yes | yes |
| defusedxml | core | yes | yes |
| psutil | core | yes | yes |
| ta | core | yes | yes |
| tomli_w | core | yes | yes |
| reportlab | report group | yes | yes |
| PIL | build group | yes | no, the exclusion list names it |
| matplotlib | charts group | no | no |
| httpx | monitor group | no | no |
| luma, RPLCD, smbus2 | display group | no | no, Raspberry Pi only |
| ST7789, waveshare_epd, tomli | recorded, not required | no | no |

The `scipy` and `statsmodels` rows still read as they do here. `statsmodels` is
the `cointegration` group now, which `CONSUMER_EXTRAS["build"]` installs, and it
is the only requirement either package is installed from: `scipy` is declared
nowhere and arrives because statsmodels requires it. The build requirement set
is 17 lines where it was 18, and the bundle carries the same two packages.

Two rows read as a package the application wants and the bundle does not hold.

The matplotlib row costs the running application nothing. One module imports
matplotlib, and the only module that imports that one is a manual-building tool
that no bundle carries. The bundle holds the chart module and nothing inside the
bundle ever asks for it.

```
tools/design_system.py      imports matplotlib when it loads
  its one importer           tools/build_product_manual.py, not in any bundle
  in the bundle              neither the module nor matplotlib
```

The httpx row is different, and it is live. The AI feedback loop calls out over
the network, and the call imports httpx with nothing to catch a failure. The
monitor group holds that package and a build installs the build and report groups
only, so the shipped application reaches that line with nothing to import.

```python
async def _call(self, msg):          # src/trading/live_monitor.py, in _call
    import httpx
```

`src/gui/design_system.py` is a separate module with 110 importers and no
matplotlib import. Every screen reads that one. The two files have the same name
and are not the same thing.

### The httpx rows, overtaken

OVERTAKEN, quoted whole:

> "A build does not install every declared package. It installs the core set plus
> two named groups, so a package declared in any other group never reaches the
> bundle."

> "The httpx row is different, and it is live. The AI feedback loop calls out over
> the network, and the call imports httpx with nothing to catch a failure. The
> monitor group holds that package and a build installs the build and report groups
> only, so the shipped application reaches that line with nothing to import."

The table cell those sentences describe, quoted whole:

| package | declared | the build installs it | in the bundle |
| --- | --- | --- | --- |
| httpx | monitor group | no | no |

True today: a build installs the core set plus four named groups, and the bundle
carries httpx.

```python
CONSUMER_EXTRAS["build"] = ("build", "report", "monitor", "cointegration")
#                                                     tools/deps.py
```

| package | declared | the build installs it | in the bundle |
| --- | --- | --- | --- |
| httpx | monitor group | yes | yes, 23 modules, no folder |

Read off the archive table of contents of the Windows build: 23 httpx modules,
with 31 for httpcore, 35 for anyio and 11 for h11. The same file reads 0 for
matplotlib, PIL and tkinter, which is the exclusion list working, and 163 for
statsmodels. h11 is the control for the warning above: 11 modules inside the
archive and no folder on disk.

The call also no longer reaches that import with nothing to catch it. `_call`
holds the import in a `try:`, and the `except ImportError` carries a sentence
that names the package.

```python
MONITOR_MISSING_PACKAGE_FORMAT       # src/trading/live_monitor.py
    "The AI Monitor needs {package}, which this install left out"
```

### Which installs run without the AI monitor

The download carries the package. Two other installs do not, and both of those
say so rather than reporting the feature ready.

| install | names the monitor group | the AI monitor runs |
| --- | --- | --- |
| the downloaded build | yes | yes |
| the Raspberry Pi, from source | no | no |
| `pip install -e .` | no | no |
| `pip install -e ".[dev]"` | no, one analyzer requires it | yes, by accident |

Two surfaces draw the absence. The status strip's AI pill reads `AI: NO PACKAGE`
in the caution colour where it would read `AI: READY`, and the Console writes the
sentence as a warning when the monitor is switched on and when the operator saves
Settings.

```python
def monitor_package_absence(package: str = MONITOR_PACKAGE) -> str: ...
#                                        src/trading/live_monitor.py
def _draw_ai_monitor_pill(self, enabled: bool) -> None: ...
def _log_ai_monitor_absence(self) -> None: ...
#                                        src/gui/main_window.py
```

`monitor_package_absence` reads the package with `find_spec` and imports nothing,
so start-up loads no HTTP client and the import inside `_call` stays the only one.

## A version that moves while the suite runs

### The three comparing modules, overtaken

OVERTAKEN, quoted whole:

> "Three test modules compare a freshly resolved version against the cached
> `src.__version__`. That cached value is computed once, when the package is
> first imported. The value it is measured against is computed when the
> assertion runs."

```
test_specs_parity
test_version_resolution
test_build_variants_and_version_reach
```

> "A commit landing between those two moments changes the distance term, and the
> two strings disagree. That failure is a property of a git-derived version
> rather than a defect in the resolver: the derived number moves with every
> commit and the cached copy does not. Committing to the repository while the
> suite is running reproduces it."

True today: none of the three modules is in the tree, so nothing makes that
comparison and the race has no caller. The property of the number has not
changed. There is no distance term, and the two terms that replaced it move the
same way: a new commit carries a new date and a new id. A cached version is
computed at first import and a
freshly resolved one is computed at the moment it is asked for, so any reader
comparing the two across a commit still sees them disagree.

## The release gate

One command is the gate a release passes before any surface carries a new number.
It runs the suite, runs each archetype against its good fixture and requires
`passed` true from every one, and reads the claim ledger for open claims. On
success it prints a ready line and writes a sidecar record at the repository
root. On failure it names the step that failed and exits non-zero.

```
python -m dev_harness.harness.check_release_readiness

[OK] Release-ready (vX.Y.Z, N tests)    printed on success
.release_ready.json                     the sidecar, holding version, tests, timestamp
```

The gate declines to declare a release ready when a check was skipped or when a
green pytest run collected nothing.

### The two gate-refusal checks, overtaken

OVERTAKEN, quoted whole:

> "Two tests pin both: one drives the gate with each skip flag and asserts it
> declines to print the ready line, the other drives a pytest run that collected
> nothing and asserts the gate calls it a failure."

```python
def test_any_skip_flag_refuses_to_declare_ready(...) -> None: ...   # test_check_release_readiness
def test_green_pytest_with_zero_tests_is_a_failure(...) -> None: ...
```

> "The gate module is `dev_harness/harness/check_release_readiness.py`, which is
> the path that test imports. No copy of it lives under `tools/`."

True today: no check pins either refusal. The file named above is not in the
tree. The gate module is still the one the second sentence names, and no copy of
it lives under `tools/`. No module imports it either; the gate wrapper
`tools/gate.py` starts it as its own process.

Both refusals are still in the module's own code. A skipped step and a green run
that collected nothing each leave the ready line unprinted and exit non-zero.

## What the workflow runs on a pull request

Four lanes run on every pull request, and each one judges something the tree
actually holds. One workflow file declares all of them.

```
.github/workflows/ci.yml

changes      diffs the branch and publishes the list of changed files
lint         black and flake8 over src, tests, tools and the root scripts
archetypes   the owning archetype for each changed file
ci-gate      one status saying whether any required lane failed
```

### A lane starts the Electron shell

The two sentences above are overtaken. Quoted whole:

> Four lanes run on every pull request, and each one judges something the tree
> actually holds. One workflow file declares all of them.

One workflow file still declares all of them, and one of them is `shell`. It installs `desktop/` with `npm ci`, starts electron once under
`xvfb-run`, and reads the loaded page back out of the running window. It is
declared in `.github/workflows/ci.yml, in shell`.

```
shell        installs desktop/, starts electron once, reads its page back
```

`ci-gate` lists every lane in its `needs`, and `shell` is one of them. A red
shell therefore leaves the merge blocked. That is why the lane is a job in this
one file rather than a workflow file of its own: a job cannot `need` a job in
another file, so a shell lane outside `ci.yml` reports a verdict that gates
nothing.

The lane reads one changed file at a time, like every other lane. The job's
`if` reads the `desktop` flag that `.github/workflows/ci.yml, in changes`
publishes, and that flag is true only when a changed file is the shell's own or
is `ci.yml` itself.

```
a change touching desktop/          the lane runs
a change touching src/              the lane reports skipped
a change touching docs/             the lane reports skipped
a change touching neither           the lane reports skipped
the lane failing outright           ci-gate FAILS, and the merge is blocked
```

A skipped lane is acceptable to `ci-gate`, which is what keeps a pull request
that never touches the shell from waiting on a lane that never starts.

### Which archetype owns which file

The archetype lane reads each changed file's type and runs the archetype that
owns it. A file of any other type is named in the log and counted as unowned,
because no archetype reads that type.

```
.py                         coding archetype
.js .mjs .cjs .css .html    GUI archetype
.md                         docs archetype
anything else               unowned, and the log names the file
```

### Shell scripts and workflow files reach the coding archetype

The sentence above is overtaken. Quoted whole:

> A file of any other type is named in the log and counted as unowned,
> because no archetype reads that type.

The coding archetype now reads two further types, and both routers send them to
it. Shell scripts go through shellcheck and workflow files go through yamllint.

```
.sh .bash .zsh              coding archetype
.yml .yaml                  coding archetype
```

A type that still has no analyzer keeps the third outcome. The lane names the
file and counts it as unowned, and the hook that runs on every save now says the
same thing rather than staying silent: this file type was not examined, which is
not the same as clean.

### The lane reports prose, and never blocks a merge on it

A finding in a markdown file no longer stops a merge. The docs archetype still
runs on every changed markdown file, and every finding it reports still prints
in the log under that file's own group. What changed is where the verdict goes.
The step counts a markdown verdict as reported rather than judged, so it never
reaches the counter the lane fails on.

The step names every file it read and marks each one judged or reported, so a
green lane never hides a page the lane did not judge.

```
docs_archetype docs/reference/09-updates-and-versioning.md passed=false (exit 1)
reported only, this verdict cannot fail the lane: docs/reference/09-updates-and-versioning.md
coding_archetype src/core/log_paths.py passed=true
judged, a red verdict fails this lane: src/core/log_paths.py
scanned=2 judged=1 reported=1 unowned=0 exempt=0 failed=0
judged: a red verdict blocks the merge. reported: the verdict is printed and blocks nothing.
```

Every other type blocks exactly as before. A red verdict on a Python file, a
shell script, a workflow file, JavaScript, CSS or HTML still fails the lane, and
a failed lane still leaves the merge blocked.

```
.py                         judged, and a red verdict blocks the merge
.sh .bash .zsh              judged, and a red verdict blocks the merge
.yml .yaml                  judged, and a red verdict blocks the merge
.js .mjs .cjs .css .html    judged, and a red verdict blocks the merge
.md                         reported, and no verdict blocks the merge
```

Prose is still read before it reaches the branch. The gate that runs on every
save refuses a markdown write that introduces a high or critical finding the
file does not already carry, so the rule still holds where a unit writes a page.
That gate refuses at save time and never blocked a merge.

```
dev_harness/hooks/archetype_gate.py, in the --pre mode
    a write that adds a high or critical finding is denied
    a write that adds no high or critical finding is allowed
```

### The two build recipes reach the coding archetype

One sentence above is overtaken a second time. Quoted whole:

> A file of any other type is named in the log and counted as unowned,
> because no archetype reads that type.

A build recipe is Python, and the packager runs it to make a build. The coding
archetype reads a recipe as Python and ignores the names the packager binds for
it. Both routers send a recipe to that archetype. The tree holds two recipes,
and they decide what a build ships.

```
Acervator_win.spec          coding archetype, judged, a red verdict blocks the merge
Acervator_mac.spec          coding archetype, judged, a red verdict blocks the merge
```

The gate that runs on every save routes the same type, so a unit editing a
recipe reads a verdict before the branch.

```
dev_harness/hooks/archetype_gate.py, in _pick_archetypes
    .spec    the coding archetype, the module a .py file already gets
```

Measured on this tree: the coding archetype reads each recipe in 4.9 seconds,
against the 180 second limit the gate gives one archetype run.

### What a green result means

Green means every changed file passed the archetype that owns it, and the
formatting and lint lanes passed. It does not mean a Python test suite ran. The
tree holds no Python test.

```
git ls-files tests/                   1 file
git ls-files tests/test_*.py          0 files
```

#### A changed markdown file is the one thing green does not cover

The first sentence above is overtaken for one file type. Before and after, side
by side:

```
before   Green means every changed file passed the archetype that owns it,
         and the formatting and lint lanes passed.

after    Green means every changed file the lane judged passed the archetype
         that owns it, and the formatting and lint lanes passed. A changed markdown file is reported, not judged, so a
         green lane says nothing about whether its prose verdict was clean.
```

Read the step's own summary to tell the two apart. The `reported` count gives
the number of markdown files whose verdict the step printed without judging, and
the step names each one on its own line above the summary.

```
scanned=2 judged=1 reported=1 unowned=0 exempt=0 failed=0
```

#### Green covers the Electron shell when the change touched it

The same first sentence is overtaken a second time. Quoted whole:

> Green means every changed file passed the archetype that owns it, and the
> formatting and lint lanes passed.

Green now carries one more thing. When a change touches `desktop/`, green also
means the shell was installed, started once, and its page loaded. When a change
touches nothing in that folder the shell lane reports skipped, and green says
nothing about the shell.

```
a change touching desktop/     green covers the shell starting
any other change               green says nothing about the shell
```

Read the lane's own result on the run to tell the two apart. A skipped `shell`
lane means the change did not call for it.

### The two pytest lanes, overtaken

The release gate section above says this about the two tests that hold it down:

> Two tests pin both: one drives the gate with
> each skip flag and asserts it declines to print the ready line, the other drives
> a pytest run that collected nothing and asserts the gate calls it a failure.

**Overtaken.** Neither of those two files is in the tree. The workflow used to
carry two pytest lanes that read the same empty suite, so both reported a failure
on every run, for a reason that was never the change underneath them. Both lanes
are gone.

```
pytest -m "not slow and not archetype"    exit 5, nothing collected
pytest -m "slow or archetype"             exit 5, nothing collected
```

### What the branch rules refuse

Two rulesets guard the branches. The first refuses a rewrite or a deletion of
either branch. The second refuses a merge into the working branch until a pull
request exists and the one status reports green.

```
current   a pull request is required before a merge
current   ci-gate must report success, and the branch must be up to date
current   a red ci-gate leaves the merge blocked, and no one may bypass it
current   a force-push is refused, and a deletion is refused
main      a force-push is refused, and a deletion is refused
main      a direct push is allowed, which is how the branch is synced
```

## How dependency updates reach the branch

The dependency service opens a pull request when a package it watches publishes
a new version. The file declares five ecosystems, and every one checks weekly.

```
.github/dependabot.yml

pip             /              pyproject.toml
pip             /requirements  requirements/build-win32-py3.14.txt
npm             /              package.json and package-lock.json
npm             /desktop       desktop/package.json and its lock file
github-actions  /              the action versions in .github/workflows/
```

Each ecosystem declares two groups. The `routine-versions` group carries version
updates and the `security-fixes` group carries security updates. A group
collapses a week's bumps into one pull request, so an ecosystem opens one
routine pull request rather than one for every package.

Each ecosystem also sets `open-pull-requests-limit` to 1, which makes five the
hard ceiling for routine pull requests across the repository. Security updates
are exempt from that limit, so a security fix is never held back by it.

**Overtaken.** The pip entry for `/requirements` is gone, and so is the lock file
it watched. Four ecosystems are declared, not five, and the ceiling on routine
pull requests is four, not five.

```
.github/dependabot.yml

pip             /              pyproject.toml
npm             /              package.json and package-lock.json
npm             /desktop       desktop/package.json and its lock file
github-actions  /              the action versions in .github/workflows/
```

The remaining pip entry opens nothing in practice. It watches `pyproject.toml`,
which declares 50 requirements and pins or caps none of them, so a newer release
already satisfies every line and the entry has nothing to raise against. The
service has made 33 commits in this repository: 17 to the lock, 7 to the npm
files, 7 to the action versions, 2 that changed no file, and 0 to
`pyproject.toml`. Retiring the lock therefore ends routine pip pull requests
altogether. A security advisory against a declared package still reaches the
remaining entry.

### An npm declaration that admits the version an advisory names

A pip requirement is declared as a lower bound, and the page above says what
that costs. The two npm manifests carry the same exposure in a second shape. A
range admits every version above its own floor, and a lock pins one version
exactly, so `npm ci` installs the pinned version and nothing else.

Three declarations admitted a version a published advisory names. Each is now
declared above the advisory's range, read through the resolver's own range test:

```
package        declaration   admits the named version   advisory range
source-map-js  ^1.2.1        yes                        >= 1.0.0, < 1.2.2
source-map-js  ^1.2.2        no
electron       44.9.0        yes                        >= 44.0.0, < 44.9.1
electron       44.9.1        no
undici         ^7.24.4       yes                        >= 7.18.0, < 7.30.1
undici         ^7.30.1       no
```

`package.json` and `desktop/package.json` — the three declarations

```json
  "overrides": { "source-map-js": "^1.2.2" }
  "devDependencies": { "electron": "44.9.1" }
  "overrides": { "undici": "^7.30.1" }
```

Neither `source-map-js` nor `undici` is named in any `devDependencies` list.
Each arrives through a development dependency, so each is declared in an
`overrides` block, which is how the root manifest already holds two other
transitive packages above their own parents' ranges.

#### What the two locks install now

Read out of each lock file, with four neighbouring packages beside them that did
not move:

```
                       before      after
source-map-js          1.2.1       1.2.2
electron               44.9.0      44.9.1
undici                 7.29.1      7.30.1
eslint                 10.13.0     10.13.0
stylelint              17.16.0     17.16.0
html-validate          11.16.4     11.16.4
@types/node            24.13.3     24.13.3
```

`npm ci` at the repository root exits 0 and installs 382 packages, and the
`source-map-js` folder on disk reads 1.2.2. The three analyzers the GUI
archetype shells out to all report available afterwards.

#### One package has no published version to raise to

`sprintf-js` is installed at 1.0.3 and its advisory covers every release up to
and including 1.1.3. The newest release published is 1.1.3, so the advisory
covers the whole published set and there is nothing to install. That entry stays
open and says so, rather than closing because an alert was dismissed. It closes
when a fix is published, or when the dependency that brings it in is replaced.

#### Which lane installs which manifest

Both `npm ci` steps in the workflow run at the repository root. No lane installs
`desktop/`, so a change to the Electron manifest is read by the operator's own
build of the desktop shell and by nothing in the pull-request checks.

#### The shell lane installs the desktop manifest

The paragraph above is overtaken. Quoted whole:

> Both `npm ci` steps in the workflow run at the repository root. No lane
> installs `desktop/`, so a change to the Electron manifest is read by the
> operator's own build of the desktop shell and by nothing in the pull-request
> checks.

There are three `npm ci` steps now. Two still run at the repository root, and
the third runs in `desktop/`, in `.github/workflows/ci.yml, in shell`. A change
to the Electron manifest is installed, the shell is started once, and its page
is read back.

```
npm ci     repository root     contracts lane
npm ci     repository root     archetypes lane
npm ci     desktop/            shell lane
```

The shell lane reads the page through Chromium's own debugging endpoint. It asks
for the document's `readyState`, the `panels` element `desktop/renderer/index.html`
declares, the number of `script[src]` elements, and the type of `window.React`.
An error page carries none of those, so a shell that starts and draws nothing
still fails the lane.

The launch runs with `HOME` on a scratch directory inside the runner's
workspace, so no bot state file and no credential file is reachable. The job
sets `ACERVATOR_BRIDGE_ARGV` to an inert interpreter, so `desktop/main.js`
starts that instead of `main.py` and no venue is contacted.

### What clears the queue

One scheduled workflow clears the queue. It runs at 13 and 43 minutes past every
hour, and it accepts a manual run that only reports.

```
.github/workflows/dependency-queue.yml

select   lists the open service pull requests on current
report   writes every candidate and its verdict to the run summary
merge    merges one pull request that is green and level with current
rebase   asks the service to rebase the branches the merge left behind
```

The workflow has no checkout step. Every step reads and writes through the `gh`
command, so no file from a pull request reaches the runner and no script from a
pull request runs.

### Which pull requests it touches

The step named select in `.github/workflows/dependency-queue.yml` keeps a pull
request only when all four of these hold.

```
the author is a bot, and its login is the dependency service
the head branch names the routine-versions group
ci-gate reports SUCCESS
no other check is failed, cancelled or still running
```

A security pull request is never selected, because its branch names the
`security-fixes` group instead. A human pull request is never selected, because
its author is not the service. A pull request that cannot merge stays open for
the operator, and the workflow never closes one.

### Why the clearing is serial

The `current` ruleset sets `strict_required_status_checks_policy` to true, so a
branch must be level with the branch it targets before it merges. Every merge
pushes every other open branch one commit behind, which means one branch is
level at a time and the queue drains in order.

GitHub's own auto-merge does not update a branch that has fallen behind, so
arming it leaves the queue stalled. The workflow instead reads how many commits
behind each branch is and comments `@dependabot rebase` on the ones that need
it. The service performs the rebase and pushes it, and that push starts
`ci.yml` on the new head commit.

A push made with the workflow's own token would not start `ci.yml`. GitHub
documents that an event triggered by `GITHUB_TOKEN` does not create a new
workflow run. The workflow asks the service to push, rather than pushing the
update itself.

```mermaid
flowchart TD
    A[a package publishes a version] --> B[weekly run opens one grouped pull request]
    B --> C[ci.yml reports ci-gate]
    C --> D{green and level with current}
    D -- yes --> E[the workflow merges it]
    E --> F[every other branch is now one commit behind]
    F --> G[the workflow asks the service to rebase]
    G --> H[the service pushes the rebase]
    H --> C
    D -- no, behind --> G
    D -- no, red --> I[left open for the operator]
```

### What the workflow may do

```
contents: write        writes the merge commit to current
pull-requests: write   reads the queue and calls the merge endpoint
issues: write          posts the rebase comment, which the API files as an
                       issue comment
```

It requests nothing else, and the workflow's top level grants nothing at all.
Turning off the strict rule on the `current` ruleset would remove the
behind problem and the rebase step with it. That switch belongs to the operator.

## How a build is produced

Two files at the repository root are the ones to open, one per variant. A third
builds both. None of them holds any build logic: each hands its variant names to
one shared launcher.

```python
VARIANT = QT                                # Qt_BUILD.py
VARIANT = REACT                             # React_BUILD.py
def parse_variants(argv) -> tuple[str, ...]  # BUILD.py, every variant
def launch(variants: tuple[str, ...]) -> bool    # tools/build_launcher.py
```

The launcher reads the platform it is running on and picks that platform's build
script. Windows gets the PowerShell script, macOS gets the shell script, and any
other platform is refused by name rather than silently doing nothing.

```python
WINDOWS_BUILDER = "build_windows.ps1"       # tools/build_launcher.py
MACOS_BUILDER = "build_mac.sh"
def builder_name() -> str: ...
def build_argv(script: str, variants: tuple[str, ...]) -> list[str]: ...
```

Each build claims a folder name that is not already taken, so nothing in `dist`
is replaced and every earlier build stays runnable beside the new one.

```
dist/Acervator-<version>-<variant>/Acervator-<version>-<variant>.exe   Windows
dist/Acervator-<version>-<variant>.app                                 macOS
dist/Acervator-<version>-<variant>.dmg                                 macOS
```

A build that finishes sets the modification date on both single-variant entry
points, and a build that fails sets nothing. That date is how a file listing
shows whether a build happened.

```python
def stamp_builder_dates(finished_at: float) -> list[str]: ...
```

**Overtaken.** These two sentences stay whole here:

> Two files at the repository root are the ones to open, one per variant. A third
> builds both.

> A build that finishes sets the modification date on both single-variant entry
> points, and a build that fails sets nothing.

Four files at the root are the ones to open, two per platform, and a fifth builds
every variant for the platform it runs on. A finished build sets the date on its
own platform's pair and never on the other, so a Windows date and a macOS date
report different builds.

```python
BUILDER_NAMES = ("Qt_BUILD.py", "React_BUILD.py")   # tools/build_launcher.py
MAC_BUILDER_NAMES = ("Qt_MAC_BUILD.py", "React_MAC_BUILD.py")
def stamp_builder_dates(finished_at, names=BUILDER_NAMES) -> list[str]: ...
```

### What a Windows build installs, and when it stops

A Windows build installs what the requirements in `pyproject.toml` lack. It
installs a newer release only while no other Python program runs from the same
Python install. A program that runs holds the compiled files it loaded, and an
upgrade under it can leave a package half replaced.

```python
def install_requirements(required, upgrade) -> bool   # tools/build_launcher.py
def install_processes() -> list[InstallProcess]       # tools/build_launcher.py
```

While another Python program runs from the install, the build prints that
program, a file it holds, and each upgrade that waits. The build then goes on
with the installed versions. A requirement installed below its declared version
must change. When a running program holds its files, the build stops before any
package changes, and names the program and the file.

```
Another Python program runs from this install:
  pid <id> python.exe holds <a file under site-packages>
These upgrades wait until no other Python program runs:
  <package> <installed version> -> <newer version>
```

The packing step prints every line PyInstaller writes. A line that names a
library PyInstaller could not resolve stops the build with exit 1, and the build
prints each such line. The folder that run made under `dist` takes the suffix
`-refused`, so it never reads as a finished build.

```python
UNRESOLVED_LIBRARY_MARKS = (                   # tools/build_launcher.py
    "Library not found: could not resolve",
    "failed to obtain Qt library info",
)
def pack(spec: str) -> int: ...
```

Before PyInstaller runs, the packing step removes the program files and package
files that earlier builds left in the work folder, `build/Acervator_win`. A file
goes only when two things are true. Its name has the form a Windows build gives
its program and package files. The version in that name is not the version of
this build. Files that carry the version of this build stay. All other files,
folders and links stay. Nothing under `dist` changes.

```python
WORK_DIRNAME = "build"                          # tools/build_launcher.py
PROGRAM_SUFFIX = ".exe"
PACKAGE_SUFFIX = ".pkg"
BUILT_FILE_NAME = _built_name_pattern()
def work_folder(spec: str) -> str: ...
def earlier_build_files(work: str, version: str) -> list[tuple[str, int]]: ...
def remove_earlier_builds(work: str, version: str) -> list[str]: ...
```

The build log names each removed file and their total size on one line.

```
Removed <count> earlier build files, <bytes> bytes, from <work folder>: <file>, <file>
```

### The macOS build runs on a runner, not on the operator's machine

The operator's machine runs Windows, so no macOS build can be produced there. A
workflow builds both macOS variants on a GitHub macOS runner instead.

```yaml
# .github/workflows/macos-build.yml
name: macOS build
runs-on: macos-latest
run: ./build_mac.sh --dmg
```

Two things start it: a push that changes one of the files the macOS build reads,
and the Run workflow button on the repository's Actions tab.

```yaml
on:
  workflow_dispatch:
  push:
    paths:
      - build_mac.sh
      - Acervator_mac.spec
      - tools/build_launcher.py
      - tools/build_variants.py
      - tools/spec_common.py
      - .github/workflows/macos-build.yml
```

**Overtaken.** That sentence stays whole here:

> Two things start it: a push that changes one of the files the macOS build reads,
> and the Run workflow button on the repository's Actions tab.

A third thing starts it, and it is the one the operator uses: a Mac builder at
the repository root, double-clicked. Each one asks for a run on the branch his
copy is on, and joins a run already going on that branch only when that run is
building the commit his copy is on.

```python
VARIANT = QT                                    # Qt_MAC_BUILD.py
VARIANT = REACT                                 # React_MAC_BUILD.py
def launch_macos(variants: tuple[str, ...]) -> bool   # tools/build_launcher.py
def live_macos_run(ref: str, commit: str) -> dict | None
def head_commit() -> str
```

**Overtaken.** That sentence stays whole here:

> Each one asks for a run on the branch his copy is on, or joins a run already
> going on that branch rather than starting a second one, because the workflow
> cancels an earlier run of the same group.

A run building another commit is not joined. Joining one handed back a bundle
naming a tree the operator was not on, which is how a macOS build came to carry
a different number from the Windows build of the same session.

The builder prints both commits before it waits, and names the gap when GitHub
holds a different one. GitHub builds its own copy of the branch, so a commit
that is not pushed cannot be the commit the runner builds.

```
Your copy is on commit: 45daf9564bec
GitHub is building commit: 4853d342a1b0
  THE MAC BUILD IS NOT BUILDING YOUR COPY
```

```python
COMMIT_GAP_NOTICE                               # tools/build_launcher.py
```

The run does not stop at a finished build. It reads the size of every bundle and
every disk image, mounts each disk image and compares the application inside
against the one that was built, then launches each application and reads the
line the program writes to its own log once the main window is on screen.

```python
log_manager.info("Application ready — main window displayed")   # main.py
```

### Which inputs start a platform build

Each platform has a build workflow of its own. The macOS and Windows workflows
each watch nine files, and the Linux workflow watches seven. The Linux build has
no build script and does not go through the launcher, so those two rows name no
Linux file.

| what the file decides | macOS | Windows | Linux |
| --- | --- | --- | --- |
| the build script | `build_mac.sh` | `build_windows.ps1` | none: the workflow runs PyInstaller itself |
| the packaging recipe | `Acervator_mac.spec` | `Acervator_win.spec` | `Acervator_linux.spec` |
| which script runs | `tools/build_launcher.py` | `tools/build_launcher.py` | none: the launcher refuses Linux |
| which variants build | `tools/build_variants.py` | `tools/build_variants.py` | `tools/build_variants.py` |
| what the recipe collects | `tools/spec_common.py` | `tools/spec_common.py` | `tools/spec_common.py` |
| which groups get installed | `tools/deps.py` | `tools/deps.py` | `tools/deps.py` |
| what each group holds | `pyproject.toml` | `pyproject.toml` | `pyproject.toml` |
| which interpreter | `.python-version` | `.python-version` | `.python-version` |
| the workflow itself | `.github/workflows/macos-build.yml` | `.github/workflows/windows-build.yml` | `.github/workflows/linux-build.yml` |

A push that changes one of a platform's watched files builds that platform, on
the branch the push went to, before any merge. A push that changes anything else
builds no platform. A change to the launcher builds macOS and Windows, and not
Linux.

The release names each platform as a call rather than as a job of its own, so one
file holds each platform's build and the release holds none of them. A call
carries no watch list, so a release builds all three platforms whatever those
lists say.

```yaml
# .github/workflows/release.yml
jobs:
  windows:
    uses: ./.github/workflows/windows-build.yml
  macos:
    uses: ./.github/workflows/macos-build.yml
  linux:
    uses: ./.github/workflows/linux-build.yml
```

No watch list names the retired lock file under `requirements/`, and no build
reads it. Each build resolves its own install set from `pyproject.toml` and hands
the answer straight to pip. The two build scripts and the Linux workflow each run
the first line below.

```
python -m tools.deps requirements build     17 requirement lines
pip resolves those to                       62 packages
the retired lock pinned                     48 packages
python -m tools.deps lock                   the generator; .gitignore keeps its output out of the tree
```

### The install line, overtaken

OVERTAKEN, quoted whole:

> "Each build resolves its own install set from `pyproject.toml` and hands the
> answer straight to pip. The two build scripts and the Linux workflow each run
> the first line below."

True today: the macOS build script and the Linux workflow run that line. The
Windows build script runs the install step of the launcher instead. That step
reads the same set and asks pip for a plan before it installs anything.

```
python -m tools.build_launcher install --upgrade    build_windows.ps1, Step 2
tools/build_launcher.py, in install_requirements     reads the set through requirements_for
```

### The macOS watch list, overtaken

OVERTAKEN, quoted whole:

```yaml
on:
  workflow_dispatch:
  push:
    paths:
      - build_mac.sh
      - Acervator_mac.spec
      - tools/build_launcher.py
      - tools/build_variants.py
      - tools/spec_common.py
      - .github/workflows/macos-build.yml
```

True today: nine paths, not six. The three added are the files that decide what a
build installs, and the list lost no path.

```yaml
      - tools/deps.py
      - pyproject.toml
      - .python-version
```

The same reading on Windows went the other way. Windows had no watch list,
because it had no workflow of its own: its build was a job inside the release,
and the release starts on `main` alone. A change to what a build installs got no
Windows build until after it had merged.

```
                             before            today
Windows watch list           none              9 paths
Windows builds on a branch   no                yes
```

### What happens when the disk image step fails

The disk image step can fail on a resource that is busy rather than on anything
wrong with the build. The script writes the same image again instead of ending
the run. Each image is also released as soon as it is written, so the next image
in the run never starts against a volume the previous one left attached.

```
DMG_CREATE_ATTEMPTS   3     # build_mac.sh, attempts per disk image
DMG_RETRY_WAIT_S      10    # the wait between attempts, in seconds
hdiutil detach              # before every attempt, and again after each image
```

Three attempts is the whole allowance. A step that fails all three writes no disk
image, names the image it could not write, and ends the run with a failure. It
never reports success without an image.

```
hdiutil create failed on attempt 3 of 3 for dist/<name>.dmg
ERROR: hdiutil create failed 3 times; dist/<name>.dmg was not written.
```

A release needs both platforms, so a macOS packaging failure holds the whole
release back. The Windows build of the same run is discarded with it, and the
Releases panel keeps the version it already carried.

```yaml
publish: {needs: [windows, macos, linux]}   # .github/workflows/release.yml
```

**Overtaken.** A release needs three platforms, not two, so a macOS packaging
failure discards the Linux build of the same run as well.

### Where the macOS build is downloaded

The finished run page carries an Artifacts section. One entry holds both
applications and both disk images as a single zip file; a second entry holds
what the two launches produced, which is the evidence that each application
started.

```
acervator-macos                  both .app bundles and both .dmg files
acervator-macos-launch-evidence  each launch's own log and screen capture
```

The download is a zip file. Unzipping it gives the two applications and the two
disk images; dragging an application to the Applications folder installs it.

**Overtaken.** That last sentence stays whole here:

> The download is a zip file. Unzipping it gives the two applications and the two
> disk images; dragging an application to the Applications folder installs it.

The run page artefact remains a zip holding both bundles, and it no longer tells
a person where to go. A release carries each disk image as a file of its own, so
a visitor downloads one disk image and never a zip.

```
a run page artefact   one zip holding both bundles and both disk images
a release asset       one disk image, downloaded on its own
```

The operator downloads neither by hand. A Mac builder waits for its run, prints
the elapsed time while it waits, then puts that variant's application and disk
image straight into `dist` at the same level as the Windows folders, with no
folder around them.

```
dist/Acervator-<version>-<variant>.app    what a Mac builder brings back
dist/Acervator-<version>-<variant>.dmg    its disk image, in the same folder
```

On a Mac the disk image is the one to open. A bundle's internal links become
copies inside the zip the run page serves, so the folder arrives without the
permissions a Mac needs while the disk image keeps them. A builder that cannot
reach GitHub prints which of the two reasons stopped it, and starts nothing.

```python
NOT_SIGNED_IN_NOTICE   # tools/build_launcher.py, gh answered exit 4
NO_ANSWER_NOTICE       # every other non-zero answer from gh api
```

### What the first launch looks like

The bundle carries no Apple Developer signature, so macOS refuses the first
double-click. On macOS 15 and later, open System Settings, choose Privacy &
Security, and click Open Anyway. On macOS 14 and earlier, right-click the
application and choose Open. A person does this once per build, and later
launches open normally.

Every Mac build prints both steps, from
`tools/build_launcher.py, in GATEKEEPER_NOTICE`, worded as the release notes
word them:

```
------------------------------------------------------------
  IF macOS REFUSES TO OPEN THE APP:

  The bundle carries no Apple Developer signature, so
  Gatekeeper blocks a double-click the first time.

  On macOS 15 and later:
  1. Open System Settings
  2. Choose Privacy & Security
  3. Click Open Anyway, then confirm

  On macOS 14 and earlier:
  1. Right-click (or Control-click) the .app
  2. Choose Open
  3. Choose Open again in the dialog

  That is once per build. Later launches open normally.
------------------------------------------------------------
```

Signing removes both steps and is not set up. It needs a paid Apple Developer
account, a Developer ID Application certificate, and that certificate held as a
repository secret. The build script already accepts the identity.

```
./build_mac.sh --sign "Developer ID Application: <name> (<team id>)"
```

## Where a person downloads the application

A release carries the built applications outside the repository. A visitor
installs no Python, no dependencies and no builder, and the Releases panel on the
repository front page links it. Git cannot hold the builds: `dist` measured
12,856 MB.

```yaml
name: Release                        # .github/workflows/release.yml
on:
  workflow_dispatch:
  push: {branches: [main]}
jobs:
  windows: {uses: ./.github/workflows/windows-build.yml}
  macos: {uses: ./.github/workflows/macos-build.yml}
  linux: {uses: ./.github/workflows/linux-build.yml}
  publish: {needs: [windows, macos, linux]}
```

The Run workflow button on the Actions tab starts it. One run builds both
platforms, launches every application it built, reads the line each one writes
once its main window is on screen, and attaches four files to one release.

**Overtaken.** A push to `main` starts the same run. One run builds three
platforms, Windows, macOS and Linux, and attaches six files to one release.

### The release a visitor downloads

Four files, one per platform and per variant, each named after the version and
the commit the build resolved.

```
Acervator-<version>-qt-windows.zip      Windows, the Qt interface
Acervator-<version>-react-windows.zip   Windows, the React interface
Acervator-<version>-qt.dmg              macOS, the Qt interface
Acervator-<version>-react.dmg           macOS, the React interface
Acervator-<version>-qt.AppImage         Linux, the Qt interface
Acervator-<version>-react.AppImage      Linux, the React interface
```

**Overtaken.** A release carries six files, not four. The two AppImage rows are
the Linux pair.

The tag carries that same version behind a `build-` prefix.

```
build-<version>                      # a release tag
```

**Overtaken.** These two passages stay whole here:

> The tag carries that same version behind a prefix the version reader's own tag
> glob rejects, so publishing a release cannot move the version the next build
> resolves.

> A runner resolves that version from the tags the remote carries, and the newer
> version tag is not one of them, so a runner build and a local build of one commit
> report different numbers. The commit is the same in both, and every file name
> carries it. Pushing the newer tag would change the number every runner build
> reports, which the release cascade above governs.

And that correction stays whole here:

> The remote carries the newer version tag. A runner build and a local build of one
> commit report the same release number, because the resolver reads the release the
> tree declares and not a tag name. A tag that a runner cannot see now changes the
> build count alone, and the version names that count absent rather than counting
> from an older tag.

No tag reaches the version, so no tag name can be rejected and no tag needs to
be. A runner build and a local build of one commit report the same whole string,
and nothing about either machine's tags, remote or clone depth enters it.

The release names the commit it was built from. A release built from the
default branch and a local build of the working branch are two different
commits, so their strings differ, and the difference is the one fact the
operator needs: he is not running the released code.

The publish step refuses a set whose file names do not all carry one version, and
the Windows step refuses a build folder holding any logo file. Neither guard has
a way to pass a mixed or a logo-carrying release.

```
files to attach: 6          two per platform, or the step fails
qt  logos    0              any other number fails the step
```

### The first launch on a Windows computer

Windows refuses the first run of an unsigned program. Two clicks pass it, once
per download and not again.

```
------------------------------------------------------------
  IF WINDOWS BLOCKS THE EXE:
  1. Click "More info" then "Run anyway"
------------------------------------------------------------
```

That notice is the one the builder prints after a local build, so a downloaded
build and a locally built one show the same step.

```python
SMARTSCREEN_NOTICE                   # tools/build_launcher.py
```

A macOS download carries the same unsigned bundle a run page artefact carries, so
its own first launch is the Gatekeeper step recorded above.

**Overtaken.** On macOS 15 and later, the right-click step no longer opens an
unsigned application. The release notes send a person to System Settings,
Privacy & Security and Open Anyway instead. They also give the Linux steps: mark
the AppImage runnable once per download, then double-click it
(`.github/workflows/release.yml, in the publish job`).
