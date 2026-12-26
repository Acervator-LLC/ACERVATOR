# ACERVATOR HOP9 — orientation

Reference. This page carries current state and an index, for a session that has
lost its context or is starting on a new machine. Not a history.

Written 2026-11-21 against `84ab232e`. **Every claim here names one command that
checks it. Run the command; do not trust the sentence.**

```bash
python -m tools.hop_check
```

Exit 1 means rewrite what moved; the threshold is 15 commits. **Rewrite what
moved. Never append.** HOP9 is the current handoff. HOP2 to HOP8 are archives and
none of them binds.

---

## HOW THE LAST SESSION ENDED

The session that wrote this was still running. The 23 pull requests since
`a5e44099` are #1800 to #1822: fifteen on #1633, four on #1789, and one each on
#1622, #53, #1660 and #319. Five of the six issues are open. #1633 closed on
2026-11-23, as not planned.

```bash
git log --oneline --first-parent a5e44099..84ab232e   # the 23 pull requests
gh pr view 1822 --json state --jq .state              # MERGED, and the same for the other 22
gh issue view 1633 --json state,stateReason           # CLOSED, NOT_PLANNED
gh api repos/Acervator-LLC/ACERVATOR/issues/comments/7110762631 --jq .body   # the closure
gh issue view 1789 --comments                         # his chart rulings and the units that built them
gh release list                                       # what is published
gh pr list --state open                               # what is still landing
```

- **#1633 closed on 2026-11-23, as not planned.** His words:
  "Okay, that is fine.  We are done with 1633.  It is not showing enough promise to continue."
  Then:
  "Science must be allowed to win even if you do not like the results."
  The last measurement is comment 7094741655, and the closure is comment
  7110762631. Nothing under the restarted design was built, and no work on it
  resumes. `docs/reference/16-sigil-project.md` states the closure. The 334
  comments purged on 2026-11-21 stay in the gitignored folder
  `artifacts/referee/1633_archive/`.
- **#1813** declares `__all__` as a plain list in the Console and Status Qt tabs
  (#1660 row 5), and **#1814** makes the Activity Log surface obey the comment
  rule (#319).
- **The VWAP charts (#1789).** #1802 draws each Scrum-Fold cycle on five-minute
  candles and removes the weekly charts. #1804 makes the live-evidence market
  chart show the 33 bases its text names. #1805 puts each base's charts on one
  page and takes its pairs from order times and a 5% MOTD. #1807 pairs
  neighbouring runs only and draws no line between a pair. The PDF and both
  presentations carry each change, and the issue body states the charts as built.
- **#1801** saves a dragged or connected wire on the React Bot Swarm page
  (#1622). **#1803** fits an indicator cell's mouse-over text and the no-keys text
  to twenty words (#53). **#1800** lists the newest OCIR row under both prompt
  router sections that carry it.

### Standing state

- **The write hook's sigil feedback is off and removed.** The write hook,
  `dev_harness/hooks/archetype_gate.py`, runs no coding sigil, before a write or
  after it. His ruling of 2026-11-23:
  "Coding Sigils should not be active at all since they were supposed to be part of a separate archetype version that was being tested and not yet deployed."
  The nine stay under `dev_harness/sigils/` as the record of that version.
- **The sigils hold rules of their own.** CODE.SECURE holds SECURE001 (#1779) and
  CODE.LOOP holds LOOP001 to LOOP004 (#1782), each in its module's OWN_RULES.
- **A sigil run by hand gives one flag**, defined in `dev_harness/sigils/core.py,
  in FLAGS`. HOLD prints only for application source (`src`, `desktop` and
  `main.py`), FIX for a fault anywhere else, OPTIMIZE for a named optimization
  rule.
- **The hook that runs is the copy in the Claude Code user folder.** After a
  merge that changes `dev_harness/hooks/archetype_gate.py`, copy it there and
  compare `git hash-object` with the merge's blob.
- **No sigil page carries a figure measured on src/** (#1770): those figures live
  in the data sets under the gitignored artifacts/sigil_runs/.
- **Every iteration has a record first:** W5H and OCIR, gated by the Truth
  Archetype with `--item`, posted, then acted on. The rule is part 6 of Skill:
  canonized-workflow (#1742). Each experiment task also carries its own W5H
  file.
- **A control is measured on its failure modes, not on a sweep** of src/: inputs
  that show each known failure mode, a corrected twin and a near-miss twin each,
  and a seeded random draw stratified by folder where src/ is used. Every input
  cites the failure it is grounded in. The rule is in Skill: `two-sided-control`
  (#1765, #1771).
- **A worktree lacks what git ignores** (Skill: ocir, row C155): run the Truth
  Archetype's T008 from the main tree, and copy CODE.SECURE's rule packs into a
  worktree with their sha256 checked.
- **Skill: ocir holds rows C156 to C160.** Watch a log by polling its line count
  with `wc -l`, never with `tail -f` (C156). Give no two PowerShell variables in
  one command names that differ only by case (C157). Search for a folder by its
  path form, the name plus its separator, with the run's own folder path as the
  control (C158). A filter on a report's verdict word accepts every word each
  producer prints (C159). A tool that picks its files through git never reads a
  gitignored input, so run its listing on the input alone first (C160).
- **Running units are watched on a clock.** A loop runs the watcher every 300
  seconds, or sooner or later when a run's time is measured, and wakes the
  referee only on a flag: STALE, SPIRAL, LONG_WAIT, NO_ADVANCE, RUNAWAY or RAM.
  The watcher sits in the session scratchpad until #1764 commits it, and #1764
  waits on him (comment 6986794671).
- **CODE.SECURE needs its two held packs** in the gitignored folder
  `dev_harness/sigils/semgrep_rule_packs/`; both trees hold them. A new clone
  fetches them with the two commands on `docs/reference/16-sigil-project/code-secure.md`,
  and until then the sigil refuses and names the missing file.

### The releases and both trees

```
releases     gh release list      # three builds, 0529, 1408 and 1107
             0.2.0-20261121.0529.g997d995fd035, from 997d995f, Latest
             0.2.0-20261120.1408.gefb4a844c30d, from efb4a844
             0.2.0-20261120.1107.gd2ebd3849477, from d2ebd384
main         997d995f, a merge of current at 9d07671a, #1813
             git describe --tags origin/main     # build-0.2.0-20261121.0529.g997d995fd035
             #1814 after it changes comments only, and #1816 changes only the write hook
             and the manual, which no spec collects, so no build follows either
             python -m tools.comment_audit prove <the file at 9d07671a> src/gui/main_tabs/status_log_surface.py   # IDENTICAL
             git diff --stat 997d995f 1d137dee -- src desktop main.py tools Acervator_win.spec   # status_log_surface.py only
both trees   both on current at 1d137dee
             dist/ in each holds three pairs, 1107, 1408 and 0529, built from 997d995f
he runs      1107, the dist folder of each running Acervator process
             Get-CimInstance Win32_Process -Filter "Name LIKE 'Acervator%'"   # ExecutablePath
             1107 holds #1801 and none of #1802 to #1814; 0529 holds every pull request to #1813
             git merge-base --is-ancestor afaa030c d2ebd384     # exit 0
             git merge-base --is-ancestor 51a8a77f d2ebd384     # exit 1
```

- **Held for him:** the Dependabot pull requests #1738, #1739 and #1747 pass
  ci-gate (`gh pr checks <n>`), and #1739 or #1747 closes alert 82, minimatch,
  which reads open. The unruled rows of the Decisions tables on #1643, #1622 and
  #1789. A reading script the #1801 unit started at 10:35 still runs; the unit
  was refused permission to stop it, so it waits on his word and no one else
  stops it. Find it by its command line, which names the scratch file
  `react_swarm_saves_wires_readings.py`.
  #1764: committing the watcher as a new file under tools/ needs his word,
  because `dev_harness/hooks/block_detour.py` admits a new file there only when
  its COMMISSIONED set names it. A proposed rule: the dispatch hook's build
  pattern reads a word inside quoted data, such as a dictionary key, as a build
  verb. Do not raise them as a round.

---

## FIRST FIVE MINUTES

Load every skill first, by name, and count them against the listing. A subset
picked by judgement is the narrow reading.

```bash
ls dev_harness/skills                           # 34 when written
git fetch origin
git log --oneline -1 origin/current
python -m tools.hop_check
gh issue list --state open --limit 200          # gh pages at 30 without --limit
gh pr list --state open
```

**Prove the harness discriminates, once per session.** Read the exit code
directly, never through a pipe.

```bash
python -m dev_harness.harness.coding_archetype harness_fixtures/coding_archetype/known_good.py   # exit 0
python -m dev_harness.harness.coding_archetype harness_fixtures/coding_archetype/known_bad.py    # exit 1
python -m dev_harness.harness.docs_archetype   harness_fixtures/docs_archetype/known_good.md     # exit 0
python -m dev_harness.harness.docs_archetype   harness_fixtures/docs_archetype/known_bad.md      # exit 1
```

A fresh worktree has no `node_modules`. Run `npm install --no-audit --no-fund` at
its root before any markdown or JavaScript verdict: `jscpd` and `eslint` live
there, and a missing tool reads `passed=False` with zero findings. Read
`tool_availability` on every run.

---

## PROVE YOU ARE ORIENTED

```bash
python -m tools.queue_state                      # exit 0
python -m tools.conversion_state                 # exit 0
python -m tools.comment_audit count src          # exit 0
python -m tools.check_added_comments             # exit 0, per branch
python -m dev_harness.sigils.coding_house --root .   # exit 0, the rule house has no fault
```

Four rulings, answered from `dev_harness/skills/`, before any work:

1. Who may author code, and what your own role is.
2. You get `passed=False` and believe the verdict wrong. What do you do.
3. When may you edit or delete a check.
4. Where does a defect you found outside your item go.

---

## WHAT ACERVATOR IS, AND WHO DECIDES

An accumulation trading platform: the Scrum sells the excess above a bot's dollar
target and the Fold buys it back lower, so each completed cycle ends holding more
units. It trades real money. `CLAUDE.md` and `README.md` carry the rest.

The operator decides product and specification; the session decides
implementation. Bring him outcomes in plain words, never code questions. His
standing directive: clear the open issue list except the items listed as excluded
under THE QUEUE.

His ruling of 2026-11-13: the session sets the work order across items and rows
unless he prompts otherwise. Live faults on the Trading path go first, then each
issue's own row order, and a report states the order and its ground in one line.
An order he gives wins. His focus on #1633 ended when he closed it on
2026-11-23.

```bash
grep -n "prompt otherwise" ~/.claude/projects/*/memory/feedback_sequencing_is_mine.md
```

---

## HARD SAFETY RULES

- Never open, read, copy or commit anything under `~/.acervator/`: the credentials
  file, the state file, any vault. Never write under `~/.acervator/` or
  `~/.acervator_logs/`.
- Never start, stop or attach to the running application, never launch anything
  under `dist/`, never run `main.py` as the application.
- Never place, price, preview, amend or cancel an exchange order, never
  authenticate to a venue, never construct a bot against his real state.
- **The repository is public.** Never quote a live bot id, a balance, a fill or an
  asset name in any file, commit or comment. The committed manual uses labels in
  place of asset names; his venue exports name him and stay out of every tracked
  file.
- Never edit the tree he launches from; every unit takes `git worktree add`.
- No `noqa`, `nosec` or `type: ignore` to clear a finding.
- pytest runs serially, never `-n auto`. No heredocs and no `python -`: write the
  file, run `python <path>`, and commit with `git commit -F <path>`.
- No absolute or user-specific path in anything committed.
- Never edit `harness_fixtures/`. In `dev_harness/` a session may only ADD a
  hardening rule; weakening one goes to him first.
- Respect the RAM guard: a hook refuses heavy runs above 70% RAM while he trades,
  and a unit stops its own run at 70%.

---

## THE HARNESS

```bash
python -m dev_harness.harness.coding_archetype <path>    # all code
python -m dev_harness.harness.ta_archetype <path>        # any arithmetic
python -m dev_harness.harness.gui_archetype <path>       # Qt and JavaScript screens
python -m dev_harness.harness.docs_archetype <path>      # markdown
python -m dev_harness.harness.truth_archetype <path> --item <n>   # a report or a claim
```

One path per call; the archetype scans only its first argument. Report `passed`,
never a delta. Run the Truth Archetype before any public post: rule `T008` refuses a
machine path or an asset name read from the gitignored export.

Rule `T010` refuses a statistics word, a count with no data named in it or the
sentence before, and a replay's count not called a replay.

**The merge gate** is the `ci-gate` status in GitHub CI plus `passed=True` from
the owning archetype on every changed file. The referee's scripts below watch
the checks and merge the tested head.
**Never name the local gate in a brief, never retry it, never wait on it.** Two
of its lanes collect no test by his decision, and a hook refuses a brief that
names it.

**The referee's scripts sit in `tools/referee/`**, one per step, each run by hand
from the main tree. The shell scripts find the tree through git, and two
variables name the folders outside it.

```bash
ls tools/referee                                             # 15 scripts
export ACERVATOR_REFEREE_DIR=<scratch folder>                # build logs, the job watcher and its list
export ACERVATOR_DESKTOP_TREE=<Desktop tree>                 # the second tree each build reaches
bash tools/referee/WATCH_loop.sh                             # while units work: the job watcher's flags
bash tools/referee/review_pr_text.sh <n>                     # merge: body words, docstring and comment caps
# review_pr_text.sh runs docstring_cap_check.py, docstring_growth.py, module_docstring_words.py
# and added_comment_word_counts.py from its own folder
bash tools/referee/ci_watch_pr.sh <n>                        # merge: waits for ci-gate
# merge: one manual section, read in the old and the new PDF
python tools/referee/pdf_section_two_sided.py <repo> <page> <start> <end> <old ref> <new ref> <old pdf> <new pdf>
bash tools/referee/merge_retry.sh <n> <tested head>          # merge: squash merge pinned to the tested head
bash tools/referee/dispatch_windows_build_retry.sh <branch>  # Windows build check: starts windows-build.yml
bash tools/referee/ci_watch_pr_windows.sh <n> <run>          # Windows build check: waits for the run and ci-gate
bash tools/referee/build_main_commit_run.sh <commit>         # main-branch sync: builds the commit in both trees
bash tools/referee/release_watch_commit.sh <commit>          # release watch: waits for release.yml
python tools/referee/append_bytes.py <body file> <addition>  # issue body edit: appends to a body ending in a newline
python tools/referee/skill_pairs_compare.py .                # skill copy: compares each skill pair
```

**No step follows the gate.** A review workflow runs only when he asks for one. A
brief names no stand-in exchange, no drive, no sweep and no scratch test. Its
proof is the owning archetype, its known-good and known-bad pair, `ci-gate`, and a
named tool on the real program. Where those miss a fault class, the deliverable
is a proposed rule for him.

Briefs go to units through the Agent tool, where hooks refuse a brief that skips
the six questions (who, what, where, when, why, how), a reading shown to fail, the
`ci-gate` gate, a skill block of real skills, or the no-deletion clause on manual
work. `Workflow` meets the same checks through `gate_workflow_script.py`, and after a
context boundary `block_unloaded_skills.py` holds work until every skill loads. The
hooks that run sit in the Claude Code user folder; `dev_harness/hooks/` holds their
copies and `dev_harness/hooks/settings_hooks.json` their wiring. A merge that
changes `dev_harness/hooks/` reaches nothing until the referee copies the files
there; compare each with `git hash-object` against the merge commit.

---

## THE QUEUE

```bash
gh issue list --state open --limit 200          # 39 open when written
```

| To clear | Excluded, and why |
|---|---|
| #53, #63, #319, #407, #412, #433, #665, #881, #993, #1125, #1136, #1486, #1622, #1643, #1656, #1657, #1659, #1660, #1695, #1785, #1789 | build-outs #23, #34, #55, #128, #147, #156, #300, #571; living #1440; stock window parked, #220, #571, #1120; Proof of Accumulation paused, #147, #594; his decisions, #937, #980, #1025, #1540, #1764 |

Read the body before dispatching, and grep the symbols a row names in the same
call: a row's status can be stale, and a scan that calls a row built has been
wrong far more often than right.

---

## ACTIVE ITEMS AND RESUME POINTS

- **#34, the Status Tab's living issue.** Row 23 is built:
  `python -m tools.butterfly_charts` draws one butterfly chart per module and
  per script under [docs/manual/18-program-structure.md](docs/manual/18-program-structure.md),
  from pydeps for the Python and a name reading for the scripts. Rows 25 to 41
  hold what that audit found and row 23 did not carry: 14 import-cycle groups, the
  trading folder's imports of the GUI folder, and the GUI imports of
  `src/core/desktop_bridge.py`, which only an archetype unit may move. Row 44
  is built: the Watchdog, the process sink and the window's thread violation
  log take their folder from `src/core/log_paths.py, in resolve_log_root`.
  Row 22 is next, then row 24 (`gh issue view 34`, the Status column).

- **#117, the Simulator Tab's living issue.** Row 43 is built: comment
  7269346154 measures each decision a Back Test walk takes against the code
  Live runs, with the count where the two differ. Rows 44 to 52 are unbuilt
  and read that comment first (`gh issue view 117`, the Status column).
  Row 54 keeps the Stone Tablets current: `src/trading/stone_tablets/catch_up.py,
  in catch_up` runs after each boot, and `note_closed_candles` appends each
  closed pool candle. `python -m src.trading.stone_tablets.fetcher catch-up`
  brings the tracked `stone_tablets` folder to the newest closed candle.
  `python -m tools.build_product_manual --fetch-candles` brings only the tracked
  tablets of the bases the manual's charts read, through
  `tools/build_product_manual.py, in catch_up_charted`.

- **#1622, the wire rows, on his rulings of 2026-11-19** (comments 7028680362 to
  7029270222). #1787, #1788, #1791 and #1798 are built. The body's spine still
  describes a wire's share through the Scrum Fold Ratio and the growth cap's room,
  which #1788 and #1791 removed, so read the comments from 7028680362 for the
  wire model. Next, in this order:

```
the arriving-credit limit   a credit fills a tranche only up to full compounding growth at its
                            minimum entry price; today it spreads evenly, with no limit
                            src/trading/scrumming/wire_routing.py, in WireRoutingMixin.apply_wire_income
                            comments 7028937235 and 7029003659
the Extractor's stack share the arrival spread across the parent's stack tranches, unbuilt
                            src/trading/scrumming_bot.py, in ScrummingBot.apply_extractor_tranche_return
                            comment 7029071374
row 29, the outflow cap     with no cap inputs, Paper and the Simulator cap each wire at 100%
                            divided by the wire count, and Live leaves each at 100%
                            src/paper/paper_wire.py, in PaperWireManager.distribute_sale_profit
                            src/simulator/sim_wire.py, in SimWireManager.distribute_sale_profit
                            src/trading/scrumming/wire_routing.py, in WireRoutingMixin._route_scrum_proceeds_via_wires
```

  The body's other unbuilt rows, in row order: 14, 18, 21, 22, 24 to 27, 30, 31,
  33, 35, 36, 38 and 39. Rows 28, 32, 34 and 37 wait on his answers in the
  Decisions table, and row 20 is partial (`gh issue view 1622`, the Status
  column).

- **#1656 and #1695: every row is built** and is in the build he runs. His logs
  show each row's lines; read them, read only, once he says so in this session:

```
#1695 rows 1 and 3   no Max Cartridge fold, fold rebuy or hedge top-up line names CCXTQueueFullError
#1695 row 2          a buy the venue cannot pay for writes "order not sent", the free balance and the cost
#1656 row 1          a breaker trip inside a send
#1656 row 2          a send with no answer keeps its id until the order comes back
#1656 row 3          FIRST BUY READ CLEARED
#1656 row 4          FIRST BUY MADE or FIRST BUY OWED
#1656 row 5          VENUE COMPARE CLEAR or its refusal
#1656 row 6          SETTINGS OPENED and SETTINGS CLOSED
#1656 row 7          BOT COMMAND, and LIVE PAGE COMMAND on a React build
#1656 row 8          VENUE KEPT, VENUE REMOVED, VENUE KEPT AT CLOSE or VENUE DROPPED AT CLOSE
#1656 row 9          ORDER LOST, LOST ORDER UNMATCHED, LOST ORDER ENDED and LOST ORDER ANSWERED
                     gh issue view 1695 and gh issue view 1656, the Status column
                     git merge-base --is-ancestor efd0e18a 9db41524      # exit 0, #1656 in 2042
                     git merge-base --is-ancestor a1429717 9db41524      # exit 0, #1695 in 2042
```

- **#1789, the VWAP charts, waits on his review** of the pages and both
  presentations. Each base's page draws no cycle panel. It counts the base's
  market cycles from three alternating touches of its five-minute band and
  states the count beside its pair counts. Each pair's gain sits on a stem split
  into captured and preserved, and each Scrum and Fold is an 18 point down or up
  triangle on the window chart
  (`tools/build_product_manual.py, in market_cycle_count` and `_draw_orders`). The body's Decisions row holds the one reading only he can
  settle: his bound on the pair count against the MOTD pairing.
- **#53, the mouse-over texts.** #1803 is in 1408, and he runs 1107. Once he runs
  1408 and says so, count the console log's twenty-word refusals, read only, over
  a window as long as the one in comment 7050551568.
- **#1785, a venue that answers slowly. Row 1 is built.** One call's 25 s starts
  when the worker starts it, a read waits up to `READ_TURN_WAIT_SEC` for its turn,
  and a stuck call's worker is replaced at that limit: every call behind it moves to
  the fresh worker, the first line first, and an order still goes only inside its own
  25 s (`src/exchange/ccxt_connector.py, in CCXTConnector._replace_stuck_worker`). Row 8
  is built: the shared price read asks Coinbase, Binance and Bitfinex for the
  markets the slots hold, each in the form its own ticker page documents, every
  other exchange for every market, and every market once 15 minutes have passed,
  for the 24 hour volumes
  (`src/exchange/ccxt_connector.py, in CCXTConnector._named_ticker_params`). Row 10
  is built: the pairs scout asks each exchange that takes names for the pairs its
  rows asked for, in a free place, and rests after each reading
  (`src/exchange/market_pairs_scout.py, in MarketPairsScout._read`). Row 9 is built: a
  window tick cancels no venue read, and each kind has one on its way and one waiting
  (`src/gui/read_slot.py, in ReadSlot.ask`). Row 4 is
  built: no order starts on a price or a rate older than `price_age_limit_s`, counted
  from the venue's answer, and Self-Destruct and the expiry close alone go at any age
  (`src/trading/bot_container.py, in BotContainer.order_refusal`). Its control is the
  Price Age Limit row of Settings, Trading, 10 to 60 seconds, in force at Save
  (`src/core/price_age.py, in limit_range_s`). Rows 3 and 7 are
  built, row 7 in its price, balance and candle parts: each exchange has its own
  refresher, whose rest follows the seconds its reads held the worker and doubles
  behind a throttled or lost answer (`src/exchange/data_pool.py, in SharedReads.rest_s`),
  and a bot waits for that read, 60 s at most (`in SharedReads.awaited`). Row 7's
  phantom part is built: a phantom, the detonation check and an Extractor pair read
  candles through their bot's own read and the shared store
  (`src/trading/bot_container.py, in BotContainer._get_ohlcv`). Row 2
  is built: an order, a cancel and each read of an order's step go ahead of every
  other read on the worker, and the limit of eight counts the other reads alone
  (`src/exchange/ccxt_connector.py, in SyncCall.to_venue`). Row 11
  is built: a start, a restart and the launch start ask the venue off the
  window's thread, the connect on the venue's worker inside `CONNECT_LIMIT_SEC`
  and the account read through the shared pool, and the start goes on in the
  window when the answer lands (`src/gui/main_window.py, in
  MainWindow._run_venue_start`). Settings' Test, Add and browser sign-in and the
  pre-flight check ask through `src/gui/venue_wait.py, in VenueWait`, inside
  `VENUE_ASK_LIMIT_SEC`. Row 5
  is built: once the venue answers at its normal speed, the line drains, each good
  answer takes back one step of the shared reads' backoff, and every bot's stored
  price and balance are new at the next shared reads, with no restart
  (`src/exchange/data_pool.py, in SharedReads.note_good`). Row 6 is built: the API
  load pill reads each call the venue's worker ran in the last 60 s, a call still
  running included, names the answer time, and says "waits" while the shared reads
  rest longer than 5 s (`src/exchange/ccxt_connector.py, in CCXTConnector.worker_runs`).
  Row 12 is built: every venue call kind has its six answers and its need in the
  ledger comment 7244711836, and the shared account read rides inside a 5-second
  block's price read only for a cause: a balance with no answer, an order of ours
  that ended a balance, or the block that opens the fastest TA-IVP rate on the venue
  (`src/exchange/data_pool.py, in MarketDataPool.account_due_at`). The call account is in
  `docs/manual/06-trading-tab.md`, in its section on the calls behind the API load pill.
  A bot's fill walk runs each hour, and its open-order read keeps 300 s
  (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.FILL_WALK_REFRESH_SEC`).
  The kinds with no log line are counted in comment 7245544566.
  Rows 76 and 77 are built for open orders: open-order reads that wait at the
  same moment share one call, one naming no market on each venue whose
  documentation says it answers every market, and one a market elsewhere
  (`src/exchange/base.py, in SharedCall.ask`). The step-zero answers are comment
  7293005554. Rows 80 and 81 carry fills and orders by id.
  Row 80 is built for fills: the YTD windows of every running bot on one venue
  are read in one round an hour, and the History read asks once for a venue's
  markets, on each venue whose documentation says one fills call answers every
  market (`src/trading/scrumming/reconciliation.py, in walk_ytd_together`). The
  step-zero answers are comment 7358609192. A History read whose answer holds
  500 fills reads the spans before and after that answer
  (`src/exchange/history_helpers.py, in _span_read`). On eleven venues a paged
  fills read and a bot's fill history walk each venue's documented spans
  (`src/exchange/ccxt_connector.py, in WINDOWED_FILLS`). After a run's first walk,
  each hourly walk asks only for fills inside the 7-day settle lag
  (`src/trading/scrumming/reconciliation.py, in ytd_walk_cause`).
  Rows 82 and 83 are built: every venue call writes one API log line naming what it
  feeds and why it is asked now (`src/exchange/api_logger.py, in why_now`); a read is
  asked again only after a refusal a later attempt can clear
  (`src/exchange/ccxt_connector.py, in answer_can_change`); a buy short of free cash
  waits without a read (`src/trading/scrumming/execution.py, in
  ExecutionEngineMixin._buy_exceeds_free_cash`); and every bot on a venue checks on
  one 5-second fleet clock, its full check at its Read Rate outside the band zone and
  at each block inside it (`src/exchange/fleet_clock.py, in block_runs_full`).
  Row 86 is built: every order a bot sends, on every venue, writes each step of
  its path with the order's venue id to `orders.log` in the trade log folder, and
  each refusal names its cause on the Fire mouse-over, in Trading Gate Activity,
  the bot log and the gate log
  (`src/trading/bot_container.py, in BotContainer.order_step`). Each read of the
  venue's open orders sets the bot's open-order counts from the venue's list
  (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._take_listing`).
  A broker's own documented refusal, and an order a broker connector stops before
  its order request, read REFUSED with the cause the same way, and the send is not
  held as lost (`src/exchange/base.py, in answer_error`).
  Row 87 is built: each bot keeps every fill it books until a balance reading
  counts it, for up to 300 s, and every read of its coin applies the fills of the
  bot, and of the other bots on the coin at that venue, that the reading does not
  count yet (`src/trading/scrumming/reconciliation.py, in
  ReconciliationEngineMixin._held_units`). The holdings audit holds a reading an
  open order's fill explains before the order read books it, and one that differs
  while a fill is under 300 s old (`src/trading/scrumming/reconciliation.py, in
  ReconciliationEngineMixin._adoption_hold`). The step-zero answers are comment
  7597265930. Where other bots hold the coin at that venue, the audit and the
  start-up read compare the book with this bot's share of the balance, and a send
  another bot has no answer for yet stays for that bot to book
  (`src/trading/scrumming/reconciliation.py, in
  ReconciliationEngineMixin._venue_share`); that part's step-zero answers are
  comment 7601952494.
  Rows 91 to 94 are built: a bot sends a cancel only on a read where price
  stands outside the BB Tolerance zone on the order's side, and an order a read
  found in its zone is cancelled at the first read outside it
  (`src/trading/scrumming_bot.py, in ScrummingBot._cancel_at_venue`). A read
  weighs the bot's own open sales against the Target apart from the Stack
  Tranches that hold no venue order (`src/trading/scrumming_bot.py, in
  ScrummingBot._sales_to_cancel`). A Fire press the bot already reads as
  sending nothing is refused at the press, and every refused press writes a
  REFUSED trade line (`src/trading/bot_container.py, in BotManager.force_fire`).
  With #1836 row 41, a Fold Tranche counts as paid only where the fill's own
  price reaches its rebuy price (`src/trading/scrumming/fold_tranches.py, in
  FoldTrancheAccountingMixin._fill_reaches`). The step-zero answers are comment
  8003196698.
  Row 97 is built: one market record holds every market each stored venue
  offers, filed by venue and by the sector the venue's own record names. It is
  read at start-up, after the fleet starts, every 24 hours and when a venue is
  added; a ccxt venue on its public list with no key, each call queued behind
  every order where the window holds the venue's connector, and Robinhood and a
  broker through the signed-in connector alone (`src/exchange/market_record.py,
  in VenueRead`). +Bot lists each sector's markets from it in both builds
  (`src/gui/main_tabs/bot_wizard_surface.py, in recorded_market_rows`). The
  step-zero answers are comment 8010191404. A paged product list is walked
  until the venue names no next page, each product once by its own id; a
  Coinbase read walks again while a walk finds a new product, asks by id for
  each recorded product no walk returned, and replaces the venue's part only
  when every call answered (`src/exchange/product_pages.py, in read_list`). A
  symbol a stock and a crypto pair share holds a row for each, and every reader
  of a market's rules names the bot's sector
  (`src/exchange/market_rules_store.py, in recorded_rules`). The step-zero
  answers are comment 8022043830.
  Row 89's gap group 1 is built: each paper bot reads its own venue's prices and
  candles, Robinhood and the brokers through the window's signed-in connectors
  (`src/exchange/public_market.py, in public_market`).
  Row 89's gap group 4 is built: one record holds each venue's documented candle
  sizes, Coinbase's nine with 4h among them, the words Alpaca, IBKR and Webull
  take, and an empty record for E*TRADE, Schwab and tastytrade
  (`src/exchange/timeframes.py, in VENUE_CANDLE_WORDS`). The ccxt Coinbase
  instance sends FOUR_HOUR for 4h, and a size outside the record is refused
  before any request (`src/stocks/broker_exchange.py, in
  BrokerExchange.get_ohlcv`). Where the record is empty, every size box offers
  none and both builds draw the line saying the bot reads none
  (`src/exchange/timeframes.py, in read_timeframes`). The step-zero answers are
  comment 7793251457.
  Row 89's gap groups 6 and 12 are built: each broker answers its position
  figures from its own positions route, and a figure the route does not publish
  reads None (`src/stocks/broker_exchange.py, in
  BrokerExchange.get_spot_positions`); the refresh takes each figure the venue
  reports and the bot's own fills for the rest. The platform's client order id
  rides in each broker's documented field, and Alpaca reads an order back under
  it (`src/stocks/alpaca_connector.py, in AlpacaConnector.get_order_by_client_id`).
  Alpaca reads a crypto pair's quote, latest trade and candles on its crypto
  data routes, a bot's price is the latest trade, and a crypto bot's units read
  under its coin's dollar pair with no slash (`src/stocks/alpaca_connector.py,
  in latest_path`, `in bars_path` and `in position_symbol`). The step-zero
  answers are comments 7798214404 and 7802480207.
  Row 89's Robinhood candles are built: each Robinhood market keeps the
  midpoint of its best bid and ask from the last price read in each UTC minute,
  one file per market, and every Robinhood bot's chart, vote, paper read and Sim
  tablet read the 1m to 1d candles built from it, never a Coinbase candle
  (`src/exchange/price_minutes.py, in PriceMinutes`). The record sends no
  request of its own, keeps its newest 432,000 minutes, and names each gap in
  the log. The step-zero answers are comment 7799605327.
  Row 89's gap group 11 is built: the API tester lists the 23 venues +Exchange
  offers (`src/gui/main_tabs/api_tester_tab_surface.py, in offered_exchanges`),
  its Raw HTTP Probe asks each venue's one test address
  (`src/exchange/ccxt_connector.py, in PREFLIGHT_URLS`) and a venue with none
  says so, its status check reads the one venue-layer table
  (`src/exchange/ccxt_connector.py, in STATUS_PAGE_URLS`), and a connect that
  gets no answer names the tested venue's own host
  (`src/exchange/ccxt_connector.py, in CCXTConnector._format_exchange_error`).
  No window in either build opens the tester. The step-zero answers are comment
  7795431691.
  Row 89's gap group 8 is built: every venue message reads that venue's own
  record. A failed connect names the venue's own host, or says none is recorded
  (`src/exchange/ccxt_connector.py, in host_check`). A rejected key and the
  Settings and setup prompts name the parts the venue's records ask for
  (`src/exchange/ccxt_connector.py, in credential_parts`), and the API Key and
  API Secret words follow the same records in both builds
  (`src/exchange/ccxt_connector.py, in credential_hints`). The Manual Fire
  dispatched box names the bot's own venue
  (`src/gui/main_tabs/fold_tranches_tab_surface.py, in fire_dispatched_text`).
  OKX connects at the host its page names
  (`src/exchange/ccxt_connector.py, in VENUE_HOSTNAMES`), and Binance's status
  check reads its documented system-status call. The step-zero answers are
  comment 7798137769.
  Row 89's gap group 9 is built: where nothing names a venue, the platform
  answers no venue. The venue page names none and asks the fleet for no bot
  (`src/gui/main_tabs/exchange_tab_surface.py, in requested_venue`). The bot
  wizard's checks say that no venue is named, read no venue's rules, and Finish
  refuses (`src/gui/main_tabs/bot_wizard_surface.py, in unnamed_venue_reason`).
  The live bot window opens with no venue picked, and START refuses until one is
  picked (`src/gui/main_tabs/live_bot_window_surface.py, in
  SELECT_EXCHANGE_TEXT`). No window in either build opens it. The step-zero
  answers are comment 7802797142.
  Row 89's gap groups 5 and 13 are built: the shared price read names the
  fleet's markets on Binance and Bitfinex as well as Coinbase, each in its own
  page's form (`src/exchange/ccxt_connector.py, in NAMED_TICKERS`), and the
  quote step, session, clearing venue and view-only mark are read under each
  venue's own key, absent where a venue publishes none
  (`src/exchange/ccxt_connector.py, in MARKET_RECORD_KEYS`). The connector's
  attach_backend method, which nothing called, is removed. The step-zero
  answers are comment 7805211224.
  Row 89's gap group 14 is built: each chart reads only its bot's own venue at
  the size picked, through the shared pool its bots read, a broker's through its
  BrokerExchange, and where no candle is drawn the chart names the venue and
  the cause; no CoinGecko read and no cached set of another size stands in
  (`src/exchange/chart_data.py, in ChartDataFetcher.fetch`). A size change
  clears the last size's candles in both builds. IBKR asks each bar with a
  period from its history page's Step Size table and reads each bar's moment
  (`src/stocks/ibkr_connector.py, in history_period`). Both builds draw one
  Read Rate line (`src/exchange/timeframes.py, in read_rate_notice`). The
  step-zero answers are comment 7806544290.
  Row 89's gap group 3 is built: the Market Inspector's Exchange box names the
  one venue every scan, Refresh, contract list, push and adopt takes
  (`src/gui/main_tabs/market_inspector_surface.py, in venue_choices`). Each read
  goes through that venue's signed-in connector or its keyless public reads
  (`src/exchange/public_market.py, in venue_reader`), Kraken's contracts read
  its second API (`src/exchange/public_market.py, in CONTRACT_CCXT_IDS`), a
  rate refusal holds Scan Now and Scan All and says so
  (`src/trading/ata_asset_maps.py, in scan_now_pace`), and a push or adopt
  naming no venue is refused (`src/trading/ata_spm.py, in candidate_venue`).
  Every Bot Wizard opens on the venue it was asked for
  (`src/gui/main_tabs/bot_wizard_surface.py, in asked_venue_first`), which
  closes gap group 15. The step-zero answers are comment 7800238381.
  Row 89's other gap groups wait, as comment 7791973272 lists them.
  The body's Status column names each row still unbuilt or partial
  (`gh issue view 1785`).
  His rule for every row is in comment 7141240463. How the fleet behaves on his
  link waits on his next run.
- **#1657, public text that breaks the writing rules.** Read the body before
  dispatch.
- **#1643, what the manual rewrites found.** Next, in order: row 66, the breaker
  window he ruled for; his ruling in Decision 2, a hard trip cancels the bot's
  resting orders; row 106, a cartridge obeys the Position Ceiling and Max Target
  Growth. Then the remaining unbuilt rows.
- **#412, the manual.** Rows 12, 13, 190, 191, 192 and 194 are built: every page
  in the part table keeps his sentences word for word, one cited "Now:" line
  under a sentence the code moved past, and one current entry per subject, with
  no overtaken note, dated heading, pasted chat quote or repeated passage. The PDF
  prints the front matter and six numbered parts from the Parts table of
  `docs/manual/README.md`, which `tools/build_product_manual.py, in read_parts`
  reads, and the Sigil Project pages sit under `docs/reference/`.
  `tools/build_product_manual.py, in contents_misses` reads every contents page
  and reports a heading with no row, and
  `tools/build_product_manual.py, in verify_contents_map` fails a contents row
  that opens with a date or names a code file. Row 195 is partial: the refusal
  text the tab pages hold stays on those pages. Next: row 193, the acervator
  skill's manual table, then rows 183 to 189. Row 16 carries his correction: one
  slide per asset, in `tools/build_product_manual.py, in write_evidence_deck`.
  The PDF builder is `tools/build_product_manual.py`; pass the gitignored export
  folder with `--evidence-dir` and the History store's folder with
  `--history-dir`. Rows 200, 201 and 202 are built: the VWAP charts read the
  store, the export fills only what the store lacks, each appendix page holds its
  chart and caption, and each market slide carries a chart drawn at the slide
  frame, which `tools/build_product_manual.py, in deck_frame_faults` reads before
  a deck is written. The TA report slides are drawn from
  `docs/manual/20-ta-report.md` at every build. Row 203 is built: under each
  base's chart, on its slide in both decks and on its appendix page, one HODL
  statement sets HODL's units against the bot's
  (`tools/build_product_manual.py, in hodl_comparison`). HODL starts from the
  base's first buy, fee included, and puts in each Target Balance change the gate
  logs read, an undated one as a range, with an Extractor Tranche return left out
  and each later buy at the bot's own buy fee rate,
  `tools/build_product_manual.py, in hodl_money_in`. Row 204, the
  portfolio chart with the price lines, is next. The manual's last page is the
  Innovation Score,
  `docs/manual/19-innovation-score.md`, the last Contents row of Part 6: a
  numbered table of 39 features, three criteria read from it, and the earlier
  scores as a progress table.
  - Row 19: the builder makes each evidence chart outside pyplot and clears it
    once written, in `tools/build_product_manual.py, in _save`, so a full build
    peaks at 1,158 MB against 3,968 MB before.
- **#433, novel concepts.** Concept 1, hunger and satiety, is built with a per-bot
  switch, off by default. Concepts 2 to 4 are unbuilt. Paper and the Simulator run
  none of the favours and no hunger: a gap against his one-trading-logic rule,
  recorded on the issue.
- **#665, the settings audit.** Row 461: a Save that leaves the theme and the
  accent alone restyles no widget, and the venue tabs watch their own tables and
  window, not every event in the application. A Save that changes the theme
  paints each window, not the application, so Qt restyles each widget twice
  instead of once per ancestor
  (`src/gui/theme_engine.py, in ThemeManager.apply_to_windows`), and a window
  built later with no parent takes the theme at its first polish
  (`src/gui/theme_watch.py, in ThemeWatch`). Rows 64, 65, 66, 68 and 463 are
  built: every box on Settings > SMS sends the notices it names, and its
  Delivery row sends each message at once or one batch at the end of each
  chart-length interval (`src/core/sms_engine.py, in SMSEngine.send`). Row 464
  is built: the Daily Summary, the TA consensus flip and Spread Detected each
  have a sender and their own box, off until ticked
  (`src/core/notifications.py, in EVENT_MESSAGE_KIND`). The other open rows
  follow the body's Build order; verify each against the current tree before
  any fix.
- **#1823, SPENDABLE reads the exchange's cash.** SPENDABLE now adds the cash each
  exchange's own balance answer reports, available plus held, in dollars and dollar coins,
  from the shared balance cache, and its mouse-over names each exchange's figure
  (`src/trading/container/aggregation.py, in exchange_cash`). He reads it against
  each exchange's own Cash screen after the next build.
- **#1836, every buy opens its Stack ladder, and each tranche shows its
  Projected Accumulation. Rows 1 to 5, 9 to 13, 18, 19, 27, 28, 32, 34 to 36 and 38 to 40 are done, and so is row 33's growth clause.** On a Stack Mode bot every
  filled buy ladders the units it bought, the first buy, a hedge, a Manual Fire
  and a cartridge buy among them, whether the venue reports the fill at once or at
  a later read, and a buy that opens none writes one bot log line naming why,
  FOLD STACK NOT OPENED
  (`src/trading/scrumming_bot.py, in ScrummingBot._spawn_stack_from_fold`). A
  hedge buy the venue holds open writes HEDGE PLACED, and while the bot has an
  open buy order the hedge sends none
  (`src/trading/scrumming_bot.py, in ScrummingBot._tick_hedge_replenish`). Row 3
  read his two bots against rows 1 and 2. Each Fold Tranche row shows Projected
  Accumulation where Original cost stood, and each Stack Tranche row shows it
  after Age, in both builds of the Live, Paper and Simulator windows
  (`src/gui/main_tabs/fold_tranches_tab_surface.py, in fold_projected_accumulation`).
  The Stack Tranche window draws its tranches in the Fold Tranche window's
  table, with no Surplus, Cap room or Wire Credits column
  (`src/gui/main_tabs/stack_tranches_tab_surface.py, in stack_table`).
  Only a buy opens Stack Tranches: a scrum sells the units above the Target as
  one sale and opens none
  (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_execute_scrum`).
  No automatic sale takes a bot below its Target. One rule sizes every automatic
  sale: the units above the Target less the units in the open sales the bot
  sent. The order door refuses a sale past it
  (`src/trading/scrumming_bot.py, in ScrummingBot._trade_room_units`). Once the
  first tick has counted the held units, each read cancels a Stack Tranche, or an
  open scrum, distribution or Manual Fire sale of the bot, whose fill would cross
  the Target, lowest price first, so a restart keeps every pending Stack Tranche
  (`src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`). Once, at
  that first tick, each bot matches each Stack Tranche a restart cancelled between
  23:25:10 and 23:30:00 UTC on 16 December 2026 to its cancel line in the
  diagnostics log, by units, price and reason, and reads pending again each one
  that passes that same Target check; the bot's saved state records the run under
  restart_restore_done
  (`src/trading/scrumming/restart_restore.py, in restore_restart_cancels`). Detonation,
  Self Destruct and the expiry close pass the door, and each leaves out the units
  in those open sales. A Manual Fire sale takes the same units, and the door
  refuses one that would cross the Target
  (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._manual_sale_plan`).
  A filled rung takes its units off the lots in the booking that lowers the
  holdings, highest buy price first, so no buy is refused for a gap between them
  (`src/trading/scrumming_bot.py, in ScrummingBot._take_filled_units_off_lots`).
  A Stack Tranche keeps no open order of its own in either visibility: the sale is
  the scrum the gates and the Target Delta call for, a limit order on the venue's
  book in Order Book visibility. The held-order read that the tick, the drift
  check, the start-up read and the boot handshake all run first cancels each
  Stack Tranche order sent before that, and the Stack Tranche keeps its unfilled
  units (`src/trading/scrumming_bot.py, in ScrummingBot._sales_to_cancel`).
  Row 16 is done as well. A fold from the tick pays the unmarked Fold Tranches its
  price reaches, a Manual Fire buy pays those and the marked ones, a scrum spends
  the pending Stack Tranches at or under its price, and only the Surplus of the
  Fold Tranches below the venue VWAP grows the Target, under Max Target Growth %
  (`src/trading/scrumming/sizing.py, in surplus_share_below_vwap`). A Manual Fire
  buy adds to the Target Delta the growth that Surplus books.
  Row 35 is done as well. The VWAP is the venue's Avg Entry, read in each run
  (`src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin.venue_vwap`).
  Wire Credits land only on Fold Tranches below it, and a share above it flows
  down to the highest one below. With none below, they wait in the bucket
  (`src/trading/scrumming/sizing.py, in wire_landing_shares`). Paper and the
  Simulator read their own fills' VWAP, and their tables read it from the record.
  Row 36 is done as well. On a market that trades only whole units, a sale's
  Fold Tranche that cannot buy back its units and one more whole unit is a
  Standing Tranche (`src/trading/scrumming/sizing.py, in short_of_whole_unit`).
  A fold that pays it sends its share of the Surplus to Standing Profits, a
  bucket beside Wire Credits, and grows no Target. Once Standing Profits buys one
  whole unit at a Standing Tranche's Min rebuy $, that unit's dollars move onto
  it, lowest first, and it is a normal Fold Tranche
  (`src/trading/scrumming/fold_tranches.py, in FoldTrancheAccountingMixin._fund_standing_tranches`).
  A Standing Tranche takes no Wire Credit and joins no merge, and the save holds
  Standing Profits and each mark. Each Stack Tranche a buy opens there holds
  whole units at the higher of its ladder price and the lowest price that sells
  them, and takes no compounding
  (`src/trading/scrumming/sizing.py, in whole_unit_rungs`). The Fold-Tranche
  Cycle Health box shows Standing Profits in both builds of Live, Paper and the
  Simulator.
  Row 14 is done as well. A Fold Tranche a fold leaves partially filled persists.
  The dollars of a chunk a sale sells at or past the MOTD + BBEx transit go back
  to the originating Fold Tranche, their profit counted as its cycle profit, and
  the sale's other dollars queue its own Fold Tranche
  (`src/trading/scrumming/sizing.py, in route_filled_parts`). So a Fold Tranche
  grows past its sale's dollars only by Wire Credits, by its chunk's profit, or,
  as a Standing Tranche, by the one whole unit Standing Profits funds,
  and Max Growth Per Cycle (Max Target Growth %) caps the Surplus after that
  profit; that is row 33's growth clause. A Stack Tranche a sale leaves unfilled persists, and the next buy
  that would open one opens none and grows it by that cycle's profit instead,
  except on a market that trades only whole units
  (`src/trading/scrumming_bot.py, in ScrummingBot._grow_unfilled_stack`). An
  unfilled Stack Tranche grows in its own size in either visibility.
  Rows 17 to 21 are done as well. Each Fold and Stack Tranche row shows its
  Surplus, Re-zero $, Cap room and Wire Credits beside Projected Accumulation,
  and the shown figures check by hand
  (`src/gui/main_tabs/fold_tranches_tab_surface.py, in held_projection`).
  Re-zero $ reads the distance the bot re-zeros at
  (`src/gui/main_tabs/fold_tranches_tab_surface.py, in rezero_distance_pct`). The
  Fold-Tranche Cycle Health box shows Wire Credits stored over distributed, and
  every screen that shows the parked credit reads one function
  (`src/gui/main_tabs/fold_tranches_tab_surface.py, in parked_wire_usd`). Every
  field sits centred, and both builds open the window wide enough for a whole
  tranche row
  (`src/gui/main_tabs/bot_live_settings_surface.py, in page_open_width_px`).
  Rows 22 and 23 are done as well. Every buy a Scrumming Bot sends spends the
  cash the venue reports free, less the orders sent and not yet answered and the
  sale cash the venue has not settled; no Fold Tranche's dollars or wire credits,
  of this bot or another, count against it, and the fold chain holds no tranche
  gate (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._buy_exceeds_free_cash`).
  The Simulator and Paper fold the Target Delta the same way
  (`src/simulator/back_test.py, in apply_fold`). Rows 24 to 26 hold the census
  of every other tranche site, posted on the issue.
  Row 28 is done as well. The Fold-Tranche Cycle Health box shows the Fold, Stack
  and Total Tranche Budgets, the Wire Credits, Standing Profits and the Fold Tranche Budget against Spendable, in
  both builds of Live, Paper and the Simulator, and every screen and log reads
  one function (`src/trading/tranche_budget.py, in bot_tranche_budget`). The
  Clear fold tranches confirmation counts only the Fold Tranches the Clear
  removes (`src/gui/main_tabs/fold_tranches_tab_surface.py, in clear_fold_figures`).
  Rows 32 and 34 are done as well. At each fleet read of an account, the fleet's
  oldest Fold Tranches are removed until the Fold Tranche Budget fits Spendable to
  the cent, each removal counted as discarded and named in its bot's log
  (`src/trading/container/aggregation.py, in FleetAggregationMixin.fit_fold_budget`).
  A bot with an open buy order on the venue keeps its Fold Tranches out of the fit
  until the buy books (`src/trading/bot_container.py, in BotContainer.holds_resting_buy`).
  Paper fits after each bot's check and holds while Paper Spendable reads below
  zero; a Simulator walk fits after each fill. FOLD TRANCHES and the readout's
  check read the Fold Tranche Budget against Spendable through the check the fit
  reads, a dash while a Fold Tranche's dollars cannot be read
  (`src/trading/tranche_budget.py, in fold_check`), and TOTAL TRANCHE BUDGET is
  shown and never red. A bot whose settings name no Stack Mode starts
  with it on (`src/trading/container/config.py, in bot_config_kwargs`).
  Row 39 is done as well: each tranche row's dollars and each budget come from
  one function per side (`src/trading/tranche_budget.py, in stack_tranche_usd`),
  the Stack Tranche window shows a dollar column, TOTAL TRANCHE BUDGET adds the two
  shown figures to the cent, and a tranche whose dollars cannot be read is left
  out of the sums and named in the hovers and the system log.
  Next, rows 6 to 8 with the Settings control of row 8, as the body orders them.
- **#1837, the Trade Calculator. Rows 1 to 8 are built.** Each trade log line
  names its venue order and the event ids of the tranches the fill spent and
  opened, and a fold that ran the growth step carries its figures under
  `target_growth` (`src/core/emit_contracts.py, in SettledFill`). A double-click
  on a History row, in both builds, opens the Trade Calculator. It lays out each
  step of the fill through the engine's own functions beside the recorded
  figure, then the opposing order and the pair's accumulation and profit
  (`src/trading/trade_calculator.py, in calculation_steps`). The pairing rule
  lives in `src/trading/order_pairing.py`, and the manual builder imports it.
  Rows 10 and 11 are built: one stored trade record, one file per market, takes
  every venue read and every verified fill (`src/exchange/history_store.py, in
  HistoryStore`). Opening History reads it and asks no venue, and the scan for
  the span each market lacks runs at the end of each fleet start
  (`src/gui/main_window.py, in MainWindow._scan_history_after_sequence`).
  History, the header, the bot list and the Status tab count one trade per venue
  order with one function, show the fills after a slash where more, and name the
  orders no bot made (`src/exchange/history_store.py, in trade_counts`). He
  checks the figures against his venue statement after the build.
  Row 13 is built: History opens on the day the platform was first launched on
  that computer, which the first launch writes to the state folder
  (`src/exchange/history_start.py, in record_first_launch`), and the trade
  counts start on the same day. A From set before the stored record reads the
  venue once (`src/gui/history_tab.py, in HistoryTab._apply_filters`).
  Row 12 is built: History names a bot only where it booked the order or trades
  its symbol on the order's own exchange. The Bot column, Export CSV, the Gates
  and Voting cells and the Trade Calculator read that one rule
  (`src/exchange/history_helpers.py, in resolve_bot_id_for_row`).
  Next, row 9: his retained record read through the window, which the body
  records he agreed to on 2026-11-26.
- **#1843, the currency rate strip. Rows 1 and 2 are built.** The shared rate
  feed is built again only when no read is on its way and the reads asked since
  the last answer have had none for one refresh
  (`src/exchange/currency_rate_monitor.py, in CurrencyRateMonitor.has_stopped`).
  A carried reading sets `held`, the strip names the venue alone in both builds,
  and a Target cell marks a held figure (`in _carry_rates`). He reads the strip
  after the next build.
- **#1440, the trade engine. Rows 7 to 12 are built on PR 1848.** Inside BB
  Tolerance of the band the Target Delta points to, the vote sets when the bot
  trades, never whether: it waits on a deeper read and re-zeroes the Target
  Delta on a slipping one (`src/trading/vote_boost.py, in zone_timing`). The
  phantom lock, the higher-timeframe defer and the safety holds still hold
  (`src/trading/gate_chain.py, in ZONE_RELEASED_GATES`). A visit with no fill
  takes its late turn on the first read after price leaves the zone
  (`src/trading/vote_boost.py, in zone_visit`). Cartridge, BB Proximity and
  Landing Strip Boost raise the bar for waiting, each a Settings box
  (`src/gui/boost_box.py, in boost_box`). Read Rate offers the venue's sizes
  below the TA Timeframe (`src/exchange/timeframes.py, in read_timeframes`).
  Row 10's gate scan is built: every phantom's gates and the Market Inspector's
  scan read the zone, the ramp and the in-zone timing through the bot's own
  functions, each chain on its own side of the Target Delta
  (`src/trading/ata_gate_scan.py, in side_zone`). No code reads Detect
  Threshold, Fire Threshold or BB Midline Gate. Row 11 is not this unit. Rows 2
  to 6 stay readings over the retained gate record. Row 14 is built: the panel's
  title reads TA-IVP, and a Timing row beside it shows the zone
  state the bot's last read acted on (`src/trading/vote_boost.py, in zone_state`).
  The Live tick, a new bot's first buy read, the Paper tick and the Simulator
  walk each store that state, and
  the panel draws it for the selected bot alone
  (`src/gui/main_tabs/indicator_panel_surface.py, in timing_payload`). Row 15
  is built: the header holds three parts, the title, the Timing row and the Bot
  selector with its arrows, in every panel of both builds; each Timing message
  has short words for the row and full words for its tooltip
  (`src/gui/widgets/header_parts.py, in HeaderParts`). The title and the
  Timing row stand as far left as makes the gap after the title's words equal
  the gap before the privacy dot
  (`src/gui/main_tabs/indicator_panel_surface.py, in header_spans`). Row 17 is built: each
  Bot selector entry is its bot's pair alone, and a pair's later bots read
  "#2", "#3" in the order the bot list holds them
  (`src/gui/main_tabs/indicator_panel_surface.py, in selector_labels`).
  A React page stacks the three parts in one column only before the window
  hands it the header's anchors; with them, each part sits at its span
  (`src/gui/web/indicator_panel.js, in HeaderRow`).
  Row 16 is built: an armed fold buys the whole Target Delta past the
  Scrumming Interval, whatever Fold Tranches are queued, and they stay queued
  (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._tick_fold_target_delta`);
  an armed scrum sells the Target Delta and activated Stack Tranches stay
  queued; an armed fold that sends no order writes a gate row naming why
  (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._record_fold_hold`);
  and the zone timing reads the TA-IVP as an early reversal radar
  (`src/trading/vote_boost.py, in radar_signals`). Row 18 is built: inside the
  zone, the first read where price sits at or past the live band on the Target
  Delta's side re-zeroes the whole Target Delta in one trade, a fold at the
  lower band and a scrum at the upper band, whatever the vote reads
  (`src/trading/band_touch.py, in touch_read`). A band edge that moved since the
  last read past 4.58 times its normal pace holds the fire, every other hold
  stays, and BB Bullseye Check is retired
  (`src/trading/container/config.py, in _DEPRECATED_KWARGS`). Row 19 is built: the
  title draws at 15 pixels, larger than the header's other text, and each Bot
  selector entry sits centred in its field, in the closed selector and in the
  open list, in both builds
  (`src/gui/main_tabs/indicator_panel_surface.py, in SELECTOR_TEXT_ALIGNMENT`).
  The React selector draws no browser arrow, as the Qt one draws none, and the
  React Sim pane stops at 347 pixels, where its flip button and the title fit.
  Row 20 is built: the Timing row names the phase in the strategy's terms, MOTD
  + BBEx, Zone Approach or Zone Travel, with that phase's one bar and its
  percent, read from the bot's last read, its standing tranche and its distance
  settings (`src/trading/zone_phase.py, in bot_zone_phase`). Row 65 is built:
  +Fleet carries a Hedging box under Target Balance, checked at each open, and
  each bot a batch makes takes the Target Balance as its Hedge Balance, with
  hedging on while the box is checked and off while it is clear
  (`src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel.bot_config`).
  Row 79 is built: with hedging on, each buy a bot books below its average
  entry price takes its dollars off the hedge budget, each sale puts its
  dollars back up to the Hedge Balance, and a spent budget holds the bot's own
  folds and hedge buys
  (`src/trading/scrumming_bot.py, in ScrummingBot._book_hedge_budget`). The
  average entry price is the unit-weighted buy price of the bot's own lots,
  read when a trade books and saved with the bot
  (`src/trading/scrumming/sizing.py, in average_entry_price`).
  Rows 66 and 67 are built: the vote reads 300 candles of the TA timeframe, the
  newest 100 for every voter but the Z-Score, each
  interval with no trade filled at the close before it, and the newest price
  closes the forming candle (`src/trading/band_touch.py, in vote_candles`). A
  failed fetch, a short answer and a market under 30 intervals each write their
  own line (`src/trading/candle_feed.py, in FeedRead.line`), and a failed fetch
  waits before its next read; while every market on a venue fails, one read tests
  it each 30 s and its first answer ends every wait
  (`src/exchange/data_pool.py, in MarketDataPool._candle_wait`). Row 68 is built:
  each voter, Net, Comp and Conf figure draws in its own bar's colour
  (`src/gui/main_tabs/indicator_panel_surface.py, in indicator_cell_colors`).
  Row 69 is built: every header text draws in the selector arrows' colour. The
  Timing row shows the phase's name, one bar across the width its part leaves,
  and the percent the bar fills
  (`src/gui/main_tabs/indicator_panel_surface.py, in timing_share`).
  Row 70 is built: the Conf cell draws a painted bar across its whole width
  over its figure, filling the percent the figure prints, in the figure's
  colour, in both builds, and a row with no vote draws no bar
  (`src/gui/main_tabs/indicator_panel_surface.py, in conf_cell`).
  Row 71 is built: in the Qt build the header lays out and draws again only
  when its words, its size or its text size change, so a refresh that changes
  nothing leaves the main thread idle
  (`src/gui/widgets/header_parts.py, in WrappedComboBox.set_text_px`).
  Row 72 is built: on Live, Paper and Sim, in both builds, the panel's right
  edge meets the Market Sector square's right edge. The Bot selector and its
  two 14-pixel arrows fill the square's width at the Privacy Mode button's 27
  pixels tall, the privacy dot sits just left of the square, the Timing row
  keeps its size, and the title draws at 15 pixels, centred in its part
  (`src/gui/main_tabs/indicator_panel_surface.py, in header_spans`). The
  selector's words draw on one line at 10 pixels, or 9 where the pair needs it
  (`src/gui/main_tabs/indicator_panel_surface.py, in selector_text_px`), and
  the Privacy Mode button sits centred in the tab row's height
  (`src/gui/main_tab_book.py, in PrivacySlot._fit`).
  Row 74 is built: each voter bar and the Net and Comp pillars start from a
  centre line at the middle of their space, in both builds, on Live, Paper and
  Sim (`src/gui/main_tabs/indicator_panel_surface.py, in fill_edges_px`). Each
  mini-table holds only the timeframe rows it shows, one or two, so under a bot
  with one timeframe the bar graph takes the room of a second row and the line
  sits higher
  (`src/gui/main_tabs/indicator_panel_surface.py, in table_height_px`). The
  dotted lines mark the top edge of each fifth of the colour scale
  (`src/gui/main_tabs/indicator_panel_surface.py, in BARS_GRID_FRACTIONS`).
  Row 77 is built: a Manual Fire press sends one order that fills at once.
  Where a venue takes no market order, or a whole-unit market buy names a cash
  amount, the press goes as an immediate-or-cancel limit order priced off the
  venue's book (`src/trading/bot_container.py, in BotContainer._book_taker_price`).
  Every press keeps what became of it, QUEUED, SENT, FILLED, HELD or REFUSED,
  with why. The Fire mouse-over opens with it and the Detail window shows the
  whole line, in both builds
  (`src/trading/container/press_outcome.py, in PressOutcome`).
  Row 84 is built: a sale counts the units of every open sale the bot sent, and a
  buy those of every open buy it sent, at any price. Each goes out for the units
  they leave (`src/trading/scrumming_bot.py, in ScrummingBot._buy_room_units`).
  Where they leave none, the refusal names the farthest of them in the bot log,
  in Trading Gate Activity and on the Fire mouse-over
  (`src/trading/gate_vocabulary.py, in open_order_hold`). A press whose whole
  Target Delta an open order of ours covers asks to cancel that order, and Yes
  cancels it before the press goes out
  (`src/trading/bot_container.py, in BotContainer.order_holding_press`). An open
  order the bot did not send still refuses the trade, and the refusal names it
  (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._open_order_refusal`).
  Row 85 is built: before each automatic sale and buy, each Fire press that
  sells or buys and each Fire on a queued tranche, the slippage check judges
  the book spread against the tolerance of the bot's own class, the class its
  gate record names
  (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._judged_book_spread`).
  Crypto tolerates 4%, stocks 2% and any other class 2%, and no list of names
  decides a class (`src/trading/scrumming/sizing.py, in class_tolerance`).
  Each refusal names the class and the tolerance the check used. A saved bot
  whose config names no class takes its venue's class when the app restores
  it: stocks where the venue's broker route serves stocks and none of its
  routes serves crypto, else crypto
  (`src/exchange/api_access.py, in venue_class`).
  Row 87 is built: inside the zone, two or more successive candles that close
  inside it or reach the band, each with a smaller open-close body the move's
  way than the one before it, raise the bar for waiting by 500% at the second
  close and 500% more at each close after it, on both bands
  (`src/trading/band_touch.py, in successive_closes`). Max Cartridge, BB
  Proximity and the Landing Strip keep raising the bar past their go levels,
  and the gate log's zone-timing line prints the vote the zone timing compared
  (`src/trading/vote_boost.py, in timing_fields`).
  Row 88 is built: the Z-Score reads the published length of 144 closes,
  remembers the turns of its smoothed score past the published threshold of
  1.5, up to the published depth of 25, over the published smoothing of 20
  scores (`src/trading/indicators/zscore.py, in _ReversalLevels`), and votes on
  the close against the zone prices those turns project
  (`src/trading/indicators/zscore.py, in ZScoreIndicator.compute`). Each read
  asks the venue for 300 candles in one request; the Z-Score reads all 300 and
  every other voter the newest 100 (`src/trading/candle_feed.py, in READ_CANDLES`).
  Row 89 is built: each chart, one venue, market and timeframe, keeps its
  newest 25 turns a side from read to read, each once by its candle's time
  (`src/trading/indicators/zscore.py, in ChartTurns`). Every Live read of one
  chart and the Charts tab read one memory, a bot's save holds its market's
  turns (`src/trading/scrumming/state_io.py, in StateSerializerMixin.export_scrumming_state`),
  Paper keeps them for its run and the Simulator builds them from its tape.
  Row 91 is built: the memory keeps the time of the newest candle a read judged,
  and a save keeps it. After a stop, the first read asks the venue for the
  candles no read judged, 300 at a time and newest first. The asks end once the
  candles read hold 25 turns a side, and the Z-Score takes their turns
  (`src/trading/candle_feed.py, in StopRead`). Live bots, phantoms, Extractors
  and Paper bots read the same way. Where the venue serves fewer candles than
  the stop missed, one log line names the candles left unread
  (`src/trading/candle_feed.py, in STOP_UNREAD_FORMAT`). Row 94 is built:
  Validation replays each bot's own scrum and fold chains at every candle close
  with a holding. The holding opens worth the bot's Target Balance. Its last
  recorded trade sets the pivot the Minimum Opposing Trade Distance reads. Each
  fill re-zeroes it, so the interval and the opposing distance run in it
  (`src/simulator/holding_replay.py, in replay_bot`). The same module runs a
  window from the command line, with a stood-down pass, the TA report's
  seven changes and row 99's two holds (`src/simulator/holding_replay.py, in main`).
  Row 95 is built: ADX trend suppression and the Efficiency Ratio regime stand
  in both chains at the same levels, and both release rules pass them on a fold
  as on a scrum (`src/trading/gate_chain.py, in build_scrumming_fold_chain`).
  Band pace stays on the fold side by his ruling. `--twins` replays the chains
  with and without the fold twins (`src/simulator/holding_replay.py, in TWIN_CHANGES`).
  Row 96 is built: Volume, Stochastic RSI and Vortex read both sides of the
  market by their published methods. Volume scores the buying climax and the
  weak decline as the twins of the capitulation and the weak rally
  (`src/trading/indicators/volume.py, in VolumeAnalysis.compute`). Stochastic
  RSI votes at Chande and Kroll's 20 and 80, with 50 the centerline
  (`src/trading/indicators/stochastic_rsi.py, in OVERSOLD_K`). Vortex reads
  the side VI+ stands on at a gap of any size, and either line at 1.30 caps
  its vote (`src/trading/indicators/vortex.py, in VortexIndicator.compute`).
  Row 97 is verified: the spring, W-bottom and M-top detectors, which nothing
  called, were replayed in their published forms, the spring with Wyckoff's
  upthrust and the W-bottom with the M-top, each releasing its own side of the
  chain. Neither pair left a bot holding other units in either window, so the
  three modules moved to `unreached/trading/indicators/` and the indicator
  package and the TA engine import them no more (`unreached/README.md`). The
  Keltner band position voter Part 6 printed was never built.
  Row 99 is verified, by the replay module's reading of the records. The bots'
  records at real fills, 26 November to 17 December, show three or more trend
  indicators pointing against 398 of 409 automatic Scrums. The same records,
  read by the replay module, show it at 445 of 468 Folds
  (`src/simulator/holding_replay.py, in trade_readings`). A Scrum sells into
  a rise and a Fold buys into a fall, so these indicators point the other way
  at nearly every trade. Replays of the bots' own gate code over the recorded
  five-minute candles held Scrums and Folds on those indicators, or on a
  15-minute trend. Neither replayed hold gave a gain, so neither reaches a gate
  chain (`src/simulator/holding_replay.py, in ReadingHold`). The console logs of 23
  and 24 December show each of the 45 bots starting with its Phantom Bot off.
  The higher-timeframe defer therefore holds nothing, and row 107 waits on
  his decision.
  Row 101 is built: a tie a published formula states reads on the decimals
  the venue quoted, at every price scale. ADX gives a tied up and down move to
  neither side, the Money Flow Index credits neither flow on an unchanged
  typical price, the close location reads 0 at the exact midpoint, and
  Supertrend works its bands out without rounding
  (`src/trading/indicators/exact_quotes.py, in quote_sign`).
  Row 102 is built: each command button's mouse-over names the bots its SHIFT
  form takes, in the Live, Paper and Simulator tabs. The forms and the words
  read one table per fleet (`src/trading/container/config.py, in LIVE_FLEET_STATES`),
  and one function writes every tab's words
  (`src/gui/main_tabs/exchange_tab_surface.py, in command_tooltips`).
  Row 103 is built: the Start All window states the waits of the fleet sequence
  a press runs, from the values that sequence reads, and that no bot starts
  twice. Each window holds its own run, and its Cancel stops that run alone
  (`src/gui/main_tabs/start_all_progress_surface.py, in SequenceRun`). The bot
  manager's own start-all routine, which nothing called, waits in quarantine
  (`quarantine/src/trading/bot_manager_start_all.py, in BotManagerStartAll`).
  Row 104 is built: each side reads its own position boost and its own floor.
  The sale's boost reads the upper band and the bullish votes, and the buy's
  reads their reflection, the lower band and the bearish votes. A bullish or
  neutral vote clears the sale's floor for a sale, and a bearish or neutral
  vote the buy's floor for a buy (`src/trading/vote_floor.py, in side_floors`).
  Rows 105 and 106 are built: every risk alert is a warning, and no risk rule
  pauses or stops a bot (`src/trading/risk_manager.py, in ACTION_TAKEN`). Each
  rule keeps one record for each subject it reads, so a breach raises one alert
  and one log line when it starts, writes one log line when it clears, and
  raises nothing while it stands
  (`src/trading/risk_manager.py, in RiskManager.evaluate`). A drawdown rule's
  alert goes out as a Drawdown Warning, and every other rule's as a Risk
  Warning with its own box on Settings > SMS, off until he ticks it
  (`src/core/notifications.py, in risk_alert_event`).
- **#23, the second build variant. Row 63 is built:** every bar the platform
  draws fills its value's share of its range and takes its colour from one red,
  orange, yellow and green gradient, through one function and one list
  (`src/gui/bar_gradient.py, in bar_reading`, `in BARS`). A bar whose value
  carries a direction reads the signed share, so a strong bearish vote is red
  and no vote is yellow. The Timing bar fills, colours and prints one whole
  percent, and the status bar's API figure reaches red at the share where new
  phantom sets are refused.
  Row 64's bars are built: the gradient is now the one colour scale of five
  equal fifths, red, orange, yellow, green and blue, each pure only at the
  middle of its fifth and blending into the next between those middles, and a
  bar whose value is exactly 0 draws white, so no vote is white and a strong
  bullish vote is blue (`src/gui/bar_gradient.py, in GRADIENT_STOPS`). The
  status colours outside the bars are row 64's next part.
  Row 66 is built. Each Extractor bot table draws its Scrumming table's heading,
  row selection and cell style on Live, Paper and Sim in both builds. Its heading
  sorts as the Scrumming heading does
  (`src/gui/main_tabs/extractor_bot_table_surface.py, in SORT_KIND_BY_COL`).
- **#1854, every build number reads in UTC. Rows 1 and 2 are built.** A build
  number's date and time are its commit's committer time in UTC, so one commit
  gives one number on every machine and a higher number is a newer build, in
  both trees, in `dist` and in Releases (`src/_version.py, in utc_moment`).
  Commit 67c22c94 reads 20261128.0330 where it read 20261127.1930. A build made
  before the change keeps the number it was given.
- **#1486, every figure a fill moves, at the fill. Rows 11 to 14 are built.**
  The Ammo cell is Current Position Value less the Target, from the bot's held
  units, in both builds
  (`src/gui/main_tabs/table_cells_surface.py, in TableCellsModel.ammo_cell`), so
  a balance reading reaches it only through the holdings audit and the start-up
  read. A fill moves those units on every fill path, a sale's included
  (`src/trading/scrumming/execution.py, in ExecutionEngineMixin._book_sale`). A
  sale's one exchange read follows its booking
  (`in ExecutionEngineMixin._read_venue_after_sale`). A Stack Mode buy writes
  Trades and its other figures before its rungs go out, and is announced once
  after them (`in ExecutionEngineMixin._book_then_ladder`). An order the
  exchange accepts and leaves resting moves its side's open-order count at that
  answer, and a fill or a held-order read that finds it closed moves it back
  (`src/trading/bot_container.py, in BotContainer._note_open_order`). The
  browser Status tab draws its rows once a walk has landed
  (`src/gui/react_bot_live_settings.py, in tab_payload`). Every row of the body
  is built.
- **#1861, a new bot's first buy. Rows 1, 2 and 4 are built.** Inside BB
  Tolerance of the lower band the first buy waits only while zone timing reads
  price going deeper, and buys its Target Delta otherwise, through the zone read
  the tick uses (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._zone_read`).
  At or past the live lower band it buys whatever the vote reads
  (`src/trading/scrumming/tick_phases.py, in TickPhaseMixin._first_buy_read`).
  Inside the zone the first entry asks no three agreeing indicators of its own,
  by his #1440 ruling. Its wallet check counts the trading fee, and the holds
  that protect the venue or the data stay (`in TickPhaseMixin._tick_initial_entry`).
  Row 3 is built: while a hold stands, the Symbol cell's mouse-over and the
  Detail window's hold line name it in the words one table keeps
  (`src/trading/gate_vocabulary.py, in FIRST_BUY_HOLD_WORDS`), and an open
  Detail window reads it again each bot tick
  (`src/gui/bot_live_settings.py, in BotLiveSettingsDialog._reread_hold`).
- **#1859, + New Fleet. Rows 1 to 5 and 8 are built.** A Preset holds a value for
  every one of a bot's 58 settings and the sector its bots trade in, and the store saves
  and reads it by name in its own file under the state root
  (`src/trading/bot_presets.py, in PresetStore`). Ekthelius's Prototyping
  Baseline is counted again from the loaded bots at each read, each setting at
  the value most of them hold. A saved bot whose config
  or mode has the wrong type now skips that bot alone at restore. A record that
  is not a mapping skips that bot alone too, and the restore's count reads its
  lots and tranches as none
  (`src/trading/bot_container.py, in saved_record_sizes`). While such a record
  stays in the fleet file, the sibling dollar sum reads none.
  "+Fleet" sits right of "+Bot" in its size, sheet and sector colour in both
  builds, and opens the fleet menu: Base Currency, Target Balance, Preset, the
  "Show targeted assets" box and the asset matrix, which leaves out each asset a
  fleet bot trades while the box is off
  (`src/gui/main_tabs/fleet_menu_surface.py, in FleetMenuModel`). Create runs
  each checked market through the wizard's checks, one market read of the venue
  and `_create_from_config`, names each refusal in the menu, and saves the fleet
  once (`src/gui/fleet_creation.py, in FleetBatch`). Rows 6 and 7 are not built.
- **#1865, the Live tab's tab bar and launch layout. All eleven rows are built.** No
  Proof of Accumulation code is in the tree. The bar draws PoA and Quint between
  Swarm and History, and no click, key or drag opens either one
  (`src/gui/main_tabs/main_window_surface.py, in INACTIVE_TABS`). The Live bars
  open on the reference picture's pane sizes
  (`src/gui/main_tabs/trading_tab_surface.py, in LIVE_TOP_SPLITTER_SIZES_PX`), and
  the eleven tabs share the width up to the vertical bar in both builds
  (`src/gui/main_tabs/main_window_surface.py, in tab_widths`). Each venue row reads
  the news feed, "+Exchange" and "+Bot", in the sector's colour
  (`src/gui/main_tabs/exchange_tab_surface.py, in add_button_style`); the feed holds
  two lines (`src/gui/crypto_news_ticker.py, in fitted_lines`), and Privacy Mode sits
  under the Market Sector buttons while Live is shown
  (`src/gui/main_tabs/privacy_slot.py, in PrivacySlotMixin`). The bot list columns,
  the five bot buttons and the add buttons line up with the main tabs' edges in both
  builds: one column a tab with Ammo across two, two columns a bot button, and
  "+Exchange", "+Bot" and "+Fleet" in one width under the last two tabs, "+Fleet"
  under "+Exchange" (`src/gui/main_tabs/exchange_tab_surface.py, in venue_layout`).
  The add buttons' two rows split the news line's and the data pool line's rows,
  so neither row grows. The bot list fills its row, with Fire and Detail under
  "+Exchange" and "+Bot"
  (`src/gui/main_tabs/exchange_tab_surface.py, in filling_rights`). Each
  figure in both lists shrinks its text, to 9 pixels at the least, to stay whole
  in its cell (`src/gui/main_tabs/bot_status_table_surface.py, in fitted_font_px`).
  Row 53 is built: every bot list caption draws on one line in both builds, the
  Trades column reads Trades / Fills and the Current Position Value column
  reads Value (`src/gui/main_tabs/bot_status_table_surface.py, in
  COLUMN_LABELS`). Row 55 is built: the Fire and Detail buttons fill their cells
  in both builds, so each button's border draws its column's lines
  (`src/gui/widgets/bot_status_table.py, in GridLineButtonDelegate`). Each exchange tab takes the place and the height of the main tab above it, and
  the last place holds the TA-IVP's arrows while more exchange tabs exist than fit
  (`src/gui/main_tabs/trading_tab_surface.py, in exchange_row`). The first list
  column starts against the main tab book's frame line, and both React lists draw
  their last column's right rule. Row 52 is built: the log pane reads Trading Gate
  Activity on the Live, Sim and Paper tabs in both builds, in its title, its empty
  text, its tooltip and each message that names it
  (`src/gui/main_tabs/trading_tab_surface.py, in ACTIVITY_LABEL_TEXT`), and a React
  tab keeps every log line sent while its page loads
  (`src/gui/main_tabs/status_log_surface.py, in waiting_models`). Do not work on PoA
  or the Quint Wallet beyond the two tabs.
- **#1866, the header row's panels. Rows 1 and 2 are built.** The row is two
  equal halves, so the gap between the panels sits at the window's centre: the
  money strip, then one grey panel of six segments and the class group square
  (`src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`). Both
  panels share seven rows of equal height, each caption on the row above its
  figure, and one privacy dot per segment on the seventh
  (`src/gui/main_tabs/header_strip_surface.py, in panel_rows`). The dot under
  Scrummed, Folded and Accumulated masks all three
  (`src/core/privacy_mask_registry.py, in MASK_GROUPS`). Rows 3 and 4 are
  built: the Trades segment holds Trades / Fills Per Day, Total Trades / Fills
  and Trading Timer under one dot (`src/gui/main_tabs/header_strip_surface.py, in
  timer_cell`), from the fleet figures
  (`src/trading/container/aggregation.py, in local_day_start_s`). Rows 5 and 6
  are built: ZONE counts the running Scrumming bots
  (`src/trading/container/aggregation.py, in FleetAggregationMixin._zone_reading`),
  and CYCLES counts each bot's market cycles
  (`src/trading/market_cycles.py, in cycle_spans`); the third caption reads
  CYCLE TIME, and the grey panel never draws narrower than its captions need
  in the face it draws them in (`src/gui/main_tabs/header_strip_surface.py, in
  counter_text_floor_w`). Rows
  7 and 8 are built: the AMMO column shows BUYERS in red and SELLERS in green,
  which add up to the AMMO total
  (`src/gui/main_tabs/header_strip_surface.py, in ammo_sides`), and an inactive
  QUINT field with no balance and no dot sits right of it. With Paper or Sim in
  front both read a dash, because the strip
  gets no fleet rows there (`src/gui/main_window.py, in MainWindow._fleet_rows`).
  Rows 14, 16, 18, 20, 21 and 28 are built: the money strip reads SPENDABLE,
  LOCKED and MATURE in one column under one dot, then AMMO, QUINT, FOLD
  TRANCHES with STACK TRANCHES and TOTAL TRANCHE BUDGET under one dot, then the
  two coin totals and the local total under one dot, and P/L across the last
  two columns, seven columns of equal width where no caption needs more
  (`src/gui/main_tabs/header_strip_surface.py, in kpi_widths`). The local total
  starts at the Local Currency on the Settings User page, and each press steps
  through the fiat currencies the portfolio scans find
  (`src/gui/main_tabs/header_strip_surface.py, in local_cycle`). P/L 1 HOUR,
  1 DAY, 1 WEEK, 1 MONTH, 1 YEAR and YTD read the change in each exchange's own
  total value, saved once a minute and added across exchanges, and each reads a
  dash until the saved record covers its start
  (`src/trading/pnl_periods.py, in window_sum`). EXCH
  draws as EXCHANGES in the grey panel's fifth segment, over BOTS and ERRORS
  under one dot, and the sixth segment is empty
  (`src/gui/main_tabs/header_strip_surface.py, in COUNTER_SEGMENTS`). Only the
  ERRORS line opens the Error Log, and the narrowest window is 1400 pixels
  under the machine's own font.
  Row 25 is built, and it overtakes rows 10 and 24: a cycle is three points
  of a zig-zag of the bot's 5-minute candles that touch its Bollinger Bands,
  touches in a row on one band making one point, counted from the first
  candle after the bot was created (`src/trading/market_cycles.py, in
  CycleReader.read_bot`). CYCLE TIME shows the selected bot's mean cycle
  length, or the active class's mean with no bot selected
  (`src/gui/main_tabs/header_strip_surface.py, in cycle_time_s`). Each
  cycle that completes in a run and holds no fill writes one MISSED CYCLE line
  on the Trading Gate Activity (`src/trading/market_cycles.py, in
  write_missed`), each market the fleet trades gains a Stone Tablet
  (`src/trading/stone_tablets/catch_up.py, in TabletKeeper.hold_markets`),
  and the History scan counts no cycles. Rows 9, 11 and 19 are built: each running
  Scrumming bot counts by the Timing row's phase of its newest read, TRADE NOW
  on the read on which the venue answers its order to re-zero, and a bot in
  Zone Travel stays in WAITING until price leaves the zone or falls back
  inside its MOTD + BBEx price (`src/trading/zone_phase.py, in
  next_zone_count`). The read after an order to re-zero starts in OUTSIDE, a
  bot that is not running holds no count, and Paper ticks and Sim steps keep
  the same count from their fills (`src/trading/zone_phase.py, in
  fill_sent_side`). The header, the Fire button's solid glow in both builds
  and the Timing row read that one count
  (`src/gui/main_tabs/bot_status_table_surface.py, in armed_fire`), and each
  count's mouse-over lists its bots by phase
  (`src/gui/main_tabs/header_strip_surface.py, in zone_listing`). On Paper
  and Sim the Timing row redraws with the bot rows after each tick or walk
  step (`src/gui/simulator/sim_trading_tab.py, in
  SimTradingTab._redraw_stats`). Row 22 is
  built: AMMO TOTAL sits on top of the AMMO column, over BUYERS and SELLERS,
  each caption level with SCRUMMED, FOLDED and ACCUMULATED. It shows BUYERS
  plus SELLERS and draws green or red by the side that holds more bots, and
  plain text on a tie (`src/gui/main_tabs/header_strip_surface.py, in
  ammo_column`). With Paper or Sim in front it reads a dash, as BUYERS and
  SELLERS do. The
  window reads the bot the TA-IVP holds and every bot list highlights, and
  after a bot is created each venue's bot list takes its row and highlights
  it (`src/gui/main_window.py, in MainWindow._seed_panel_for`). Row 23 is
  built: TRADES / FILLS PER DAY and TOTAL TRADES / FILLS read the stored trade
  record, each market once, so a restart keeps both, and while a market has had
  no whole read since launch the figure ends in + (`src/exchange/history_store.py,
  in HistoryStore.market_orders`). Row 26 is built: every caption over a trades
  and fills figure reads Trades / Fills from one name
  (`src/exchange/history_store.py, in TRADES_FILLS_WORDS`): the header, the bot
  list, the Status tab and the Swarm card, whose trades line shrinks to stay on
  the card (`src/gui/main_tabs/bot_node_surface.py, in fitted_fact_pt`). The
  Trades segment widens to the right, BOTS and ERRORS shift right, and a short
  panel gives room back from its rightmost segment first
  (`src/gui/main_tabs/header_strip_surface.py, in segment_needs`). Row 27 is
  built: a bot's first judgement after launch writes one MISSED CYCLES line
  naming the count, each later missed cycle writes its own line, and
  diagnostics.log keeps every MISSED CYCLE line
  (`src/trading/market_cycles.py, in CycleReader.read_bot`). Row 30 is built:
  the money panel's corners take the theme's `radius_md`, the corner the grey
  panel's frame rule draws, in both builds and every theme
  (`src/gui/main_tabs/header_strip_surface.py, in panel_corner_style`). Row 15
  is built: a press on any grey panel line but ERRORS opens one Exchanges
  window in both builds. Each exchange row adds its bots' rows. Each bot row
  opens to its executed orders from the stored trade record. The window draws
  from the figures the panel draws, at the same refresh
  (`src/gui/main_tabs/venue_tree.py, in VenueTreeMixin._show_venue_tree`).
- **#1857, a bot whose market closes sleeps. Row 1 is built.** One place
  answers, for each session, whether a market is open and when it next opens
  and closes (`src/trading/scrumming/sizing.py, in session_open`). The NYSE
  holidays to 2028 and every early close live in `src/stocks/market_hours.py`,
  and a dated contract's window comes off its record
  (`src/exchange/ccxt_connector.py, in market_session_window`). Rows 2 to 5 are
  not built, so no bot sleeps yet.
- **#1894, the Swarm tab. Rows 1 to 3 and 5 are built.** Each wire records who made it, the
  operator or Dynamic ReWire, and keeps it through a save, a restart and a fleet
  import (`src/trading/smart_wire.py, in WireMakers`). The live, Paper and
  Simulator wire managers refuse a Dynamic ReWire change or removal of an
  operator wire, and every press of the operator makes an operator wire. A
  Dynamic ReWire group sits under the Rate field in both builds, saved in the
  settings file (`src/trading/dynamic_rewire.py, in RewireSettings`). While it is
  on, a pass runs at once and then once per time frame: it ranks each wallet's
  running bots by realised profit and wires the first to the last at the transfer
  rate, or the reverse (`src/trading/dynamic_rewire.py, in DynamicRewire.run_pass`).
  Each sale sends every wire its percent of the sale's Profit: the money left
  after the dollars that re-zero the sold units at the plain MOTD, buy fee
  included (`src/trading/scrumming/sizing.py, in sale_profit_usd`). A wire books
  whole cents and carries the rest through a save and a restart, and each carry
  and each booking writes a line to the Trading Gate Activity
  (`src/trading/smart_wire.py, in wire_booking`).
  Row 4, the Inspector methodology, is not built.
- **#1911, the harness and gates. Row 44 is built.** The macOS build check
  reads the built window one level at a time, so its fleet import finishes in
  both variants (`.github/workflows/macos-build.yml`, in the step "Press the
  fleet import in each bundle and read what it wrote"). Each read prints its
  element count and its seconds. A Qt read takes minutes, because the Qt build
  holds one core near 100% from launch:

  ```
  gh run view 46594245196 --log | grep -E "READ |ACT "   # each read, both variants
  gh run view 46589079050 --log | grep "CPU qt"          # the Qt build's core use
  gh issue view 1911                                     # every row's status
  ```

  Row 45 is built. A Windows build installs what its requirements lack, and
  installs a newer release only while no other Python program runs from the same
  install (`tools/build_launcher.py, in install_requirements`). A packing log
  line that names an unresolved library stops the build, and its folder takes
  the suffix `-refused` (`tools/build_launcher.py, in pack`):

  ```
  python -m tools.build_launcher --help                  # the install and pack steps
  ```
- **#571, Stocks Mode. Row 26 is built.** On a market that trades only whole
  units, a Scrum or a Fold waits until the Target Delta reaches one unit's price,
  the Single Unit Tolerance, or the Scrumming Interval where that is wider. It
  trades the whole units the Target Delta holds, so the value never passes the
  Target (`src/trading/scrumming/sizing.py, in single_unit_tolerance_usd`). The
  bot wizard's Whole-Unit Market notes show it in both builds. Real-money trading
  on a market still waits on row 10 for that market (`gh issue view 571`).
  Row 28 is partial. Its crypto sector is built and driven on all 20 venues. Each
  crypto venue's request carries its own client id, order type and
  immediate-or-cancel form from one record (`src/exchange/ccxt_connector.py, in
  VENUE_ORDER_FORMS`). A market's own order types decide its market order
  (`src/exchange/ccxt_connector.py, in market_order_types`). Interactive Brokers
  finds a crypto contract's id before its record (`src/stocks/ibkr_connector.py,
  in IbkrConnector.list_assets`). The Crypto sector does not offer tastytrade.
  Its stocks sector reaches its documented call on Alpaca, tastytrade, IBKR,
  Coinbase, Binance, Bitget, Kraken, KuCoin spot and OKX, and E*TRADE's and
  Webull's prices step by 17 CFR 242.612. Each exchange's stock token rules live
  in its order form (`src/exchange/ccxt_connector.py, in StockOrderForm`). OKX
  US refuses a stock order, naming its terms. Schwab, Gate.io, Crypto.com and
  Robinhood are not established. Every MEXC and KuCoin contract order, in any
  sector, is refused, naming why (`src/exchange/ccxt_connector.py, in
  order_refusal`). In the four derivative sectors, every reading of a market's
  smallest order counts the contract size (`src/trading/scrumming/sizing.py, in
  smallest_amount_units`). A contract that steps in parts of one contract while
  its smallest order costs more than the excess has no built variant, and each
  order on it is refused with the reason (`src/trading/scrumming/sizing.py, in
  contract_fits_no_variant`). When you pick a market, the bot wizard reads its
  price once and its Bot Variant row names the variant, or that reason, in both
  builds (`src/gui/main_tabs/bot_wizard_surface.py, in variant_line`). Every
  smallest order meets the excess in dollars: a quote that is not a dollar turns
  at its dollar pair's rate, and a market whose priced order has no rate is
  refused with that reason (`src/trading/scrumming/sizing.py, in quote_rate`).
  The derivative sectors' other findings follow the body's Build order.
- **#55, the Charts tab. Rows 7 and 13 are built.** Each trade the History holds
  marks the chart with its hermetic character, its ink a twentieth of the price
  pane tall and never clipped. One function draws every mark, in both builds,
  the readout and the Simulator's chart (`src/gui/native_chart.py, in
  paint_mark`). No line on the chart dots or dashes, no mark carries a written
  tag, and the bot's tags sit in the price scale (`src/gui/native_chart.py, in
  ChartPainter._draw_scale_tags`). The other open rows follow the body's Build
  order (`gh issue view 55`).
- **#980, the splash and sound. Row 15 is built.** The launch screen draws the
  title page's Latin phrase where the credits stood, and fades it to the English
  translation. Both builds draw it, and neither draws a name
  (`src/gui/main_tabs/splash_screen_surface.py, in phrase_line`). The Qt splash
  replays the whole paint list and reads its clock from the same module
  (`main.py, in SplashScreen.paintEvent`). Row 5 waits on decision 2, and row 9
  is next (`gh issue view 980`).
- **#2040, the manual in plain language. Rows 4, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 22, 25, 26 and 28 are built.**
  Twenty pages read in short, plain sentences. Two are the tab index page,
  [docs/manual/08-tabs.md](docs/manual/08-tabs.md), and the Subsystem Detail page,
  [docs/manual/08-tabs/README.md](docs/manual/08-tabs/README.md). Four more are the Charts page,
  [docs/manual/08-tabs/asset-charts.md](docs/manual/08-tabs/asset-charts.md),
  the Bot Swarm page,
  [docs/manual/08-tabs/bot-swarm.md](docs/manual/08-tabs/bot-swarm.md), the
  Console page,
  [docs/manual/08-tabs/console.md](docs/manual/08-tabs/console.md), and the
  History page,
  [docs/manual/08-tabs/history.md](docs/manual/08-tabs/history.md).
  The others are the Market Inspector page,
  [docs/manual/08-tabs/market-inspector.md](docs/manual/08-tabs/market-inspector.md),
  the Paper Trader page,
  [docs/manual/08-tabs/paper-trader.md](docs/manual/08-tabs/paper-trader.md), the
  portfolio panels page,
  [docs/manual/08-tabs/portfolio-panels.md](docs/manual/08-tabs/portfolio-panels.md),
  and the Simulator page,
  [docs/manual/08-tabs/simulator.md](docs/manual/08-tabs/simulator.md).
  The last four are the Settings page,
  [docs/manual/08-tabs/settings.md](docs/manual/08-tabs/settings.md), the Status page,
  [docs/manual/08-tabs/system-status.md](docs/manual/08-tabs/system-status.md),
  the trade record page,
  [docs/manual/10-live-trade-history.md](docs/manual/10-live-trade-history.md),
  and the Trading page,
  [docs/manual/06-trading-tab.md](docs/manual/06-trading-tab.md). Two reference
  pages join them. One is the decision records and glossary page,
  [docs/manual/12-adr-index-and-glossary.md](docs/manual/12-adr-index-and-glossary.md),
  whose entries name each word in his term. The other is the innovation score page,
  [docs/manual/19-innovation-score.md](docs/manual/19-innovation-score.md). The
  Notifications and Alerts page,
  [docs/manual/08-tabs/alerts.md](docs/manual/08-tabs/alerts.md), names each event,
  the channels it reaches and what raises it. The Proof of Accumulation page,
  [docs/manual/08-tabs/proof-of-accumulation.md](docs/manual/08-tabs/proof-of-accumulation.md),
  states the design as his design, and says that neither of its two tabs opens. The
  promotion pipeline page,
  [docs/manual/08-tabs/promotion-pipeline.md](docs/manual/08-tabs/promotion-pipeline.md),
  draws the five hand-offs the code makes between its four steps. Each says what
  the operator sees and does. The Executive Summary page,
  [docs/manual/03-executive-summary.md](docs/manual/03-executive-summary.md),
  keeps his text with its proofreading corrections, and two Now: lines say what
  the code does today. After each paragraph and Now: line, a line that starts
  with "Code:" names the module and symbol behind it. Each table keeps its paths
  in a last column named Code, and no path sits inside a sentence. Each settings
  row on the Simulator page names its range and default. His sentences
  on a page take proofreading corrections only, each listed before and after on
  the issue. The other 9 rows take the same shape, one part to a unit
  (`gh issue view 2040`).
- **#407, the Inspector tab. Rows 20 to 25 are built.** Neither build
  draws the "Include active markets" switch, and the Opposing Trades zone keeps
  every pair the scan holds
  (`src/gui/market_inspector.py, in MarketInspectorTab._render_signals`). The
  logo command asks for the application's lock before it reads anything
  (`src/trading/logo_library.py, in held_refusal`). Nothing called the proposal
  reader or the asset maps' organisation address reader, and both left the
  code. Both builds read the proposals again every ten minutes through one
  timer function
  (`src/gui/main_tabs/market_inspector_topologies_surface.py, in start_auto_refresh`),
  and both ask one Dismiss question, No by default
  (`src/gui/main_tabs/market_inspector_topologies_surface.py, in dismiss_confirmed`).
  The other open rows follow the body's Build order
  (`gh issue view 407`).
- The rest of the queue: read each body.

---

## HIS RULINGS THAT BIND THE CODE

```
three agreeing indicators   every favour, hunger, the plain floor, a landing strip,
                            the first entry and detonation
                            src/trading/ta_engine.py, in three_agree and three_indicator_floor
the opposing distance       never under two fees, on the venue's reported fee when higher
                            src/trading/otd_math.py, in distance_settings
the distribution sale       keeps the distance from the buy price of the fold that bought it
                            src/trading/scrumming/distribution.py
a buy-back's growth         its gain after both fees, never below zero, on every buy-back path
                            src/trading/scrumming/sizing.py, in gain_after_fees_usd, #1786
a wire's surplus            what a sale leaves past the dollars that re-zero its units at the
                            Minimum Opposing Trade Distance, buy fee included; the buy-back
                            distance carries no wire term
                            src/trading/scrumming/sizing.py, in sale_surplus_usd,
                            #1622 comments 7028937235 and 7029165701
wire shares                 each wire takes its share of the surplus; a bot's set never passes
                            100% and no share sits below zero
                            src/trading/smart_wire.py, in wire_set_refusal, #1622 comment 7044828212
the Scrum Fold Ratio        retired; a sale's tranche keeps every unit it sold
                            src/trading/container/config.py, in _DEPRECATED_KWARGS,
                            #1622 comment 7029270222
wire credits                surplus, never a hedge fund; spent only inside a fold tranche,
                            capped at the maximum growth per cycle; a remainder returns
                            to the pool, src/trading/scrumming/wire_routing.py
an arriving credit          waits in its bucket until a tranche spawns and never spawns one,
                            on fold and stack tranches alike, #1622 comment 7029003659
the Extractor's return      reaches its parent through their association, never a Smart Wire
                            src/trading/container/registry.py, in find_parent_bot_for_base_currency,
                            #1622 comment 7029071374
shared cash                 a cartridge leaves other bots' reserved dollars alone,
                            #1622 row 5
hunger                      off by default, a per-bot switch and pace
                            src/trading/container/config.py, in BotConfig
a breaker                   trips only on a move inside a short window set in Settings,
                            #1643 row 66, unbuilt
a hard trip                 cancels the bot's resting orders, and after Reset the bot
                            places what it still needs, #1643 Decision 2, unbuilt
a cartridge fold            obeys the Position Ceiling and Max Target Growth,
                            #1643 Decision 9 and row 106, unbuilt
an outside program          new code may run one on a path a caller passes in; ruff S603
                            and S607 read low, the grade bandit gives B603 and B607
                            dev_harness/harness/coding_archetype.py, in RUFF_SEVERITY_OVERRIDES
the manual                  his sentences verbatim; one cited "Now:" line; no dated reading
issue comments              every claim about the code cites "path, in symbol"
VWAP pairs                  from order times and the MOTD only, never tranche data; a pair joins
                            a run of one side to the run straight after it, at 5% for every base
                            tools/build_product_manual.py, in motd_pairs,
                            #1789 comments 7053861463, 7055925541 and 7056674850
VWAP pages                  one page per base holds all its charts, and no line joins a pair,
                            #1789 comments 7054040450 and 7056959204
a coding rule               runs only where the input's file type, constructs and imports
                            select it; the house says "can run" for its count
                            dev_harness/sigils/coding_partition.py, in selection
```

---

## OPEN DEFECTS

Repaired in the build he runs; each waits on his logs to show it:

```
a Max Cartridge fold, fold rebuy or hedge top-up refused on a full call queue
    src/exchange/ccxt_connector.py, in SyncCall.to_venue; #1695 rows 1 and 3, #1785 row 2
a buy sent for quote the venue does not hold
    src/exchange/ccxt_connector.py, in CCXTConnector._refuse_unheld_quote; #1695 row 2
a lost order booked twice when the venue answers after an audit took its units in
    src/trading/scrumming/reconciliation.py, in ReconciliationEngineMixin._return_audit_adoption; #1656 row 9
a wallet read older than the last fill
    src/trading/bot_container.py, in BotContainer._invalidate_symbol_balances; #1622 row 10
a refused send held as lost, so a same-size withdrawal books a sale that never happened
    src/exchange/ccxt_connector.py, in order_stayed_home; #1622 row 19
```

Open on `current`:

- A Gemini lost order that filled is still not booked; #1622 row 20 is partial
  (`gh issue view 1622`, row 20's Status).
- The React Bot Swarm page's layer buttons do nothing when pressed
  (`src/gui/web/bot_visualizer.js`, in `LayerHeader`); recorded on #23.
- The Extractor does not read the three-indicator line, and takes it in its
  release work: `grep -c three_agree src/trading/extractor_bot.py` reads 0.
- The New User Procedure's step 15 picture still shows the retired Scrum Fold
  Ratio row, as its page states. The picture's last commit, 542a615f, comes before
  #1791:

```bash
git log -1 --format=%h -- docs/new-user-procedure/figures/step-15-what-a-cycle-keeps.png   # 542a615f
```

---

## DISCIPLINES LEARNED EXPENSIVELY

- `gh issue list` returns 30 rows unless given `--limit`.
- `python BUILD.py` ends on a prompt; a non-interactive run raises `EOFError` after
  writing every build. Read `dist/`, never the exit code.
- A local React build carries Electron only when that tree's `desktop/` holds it:
  run `npm ci --no-audit --no-fund` there, then, from the root,
  `node desktop/node_modules/electron/install.js`.
  The React window is web pages inside Qt, so a published React build opens
  without Electron. Never report the size gap as a fault.
- Nothing run may reach outside its process. `webbrowser.open` and
  `winsound.PlaySound` escape a redirected home and refused sockets.
- A manual brief carries the no-deletion clause, and names unit-written readings,
  never his text, as what may go.
- One branch update at a time, and at most three open unit branches.
- The session transcript grows all session; it passed 695 MB on 2026-11-14. Code
  that reads it reads from the end, through `dev_harness/hooks/transcript_tail.py`.
- A RAM rise outside a unit's own process tree is named before the unit runs
  again: record the largest processes on the machine, with their parents and
  command lines, at every reading.
- An absolute scratchpad path in a brief is refused as grounding outside the
  repository; name the scratch folder only.
- A read of his state file or his logs needs his own words in this session. A
  read on inferred permission is refused, and a refused read is never handed to a
  unit.

---

## MOVING TO A NEW MACHINE

The repository carries the code, the harness, the skills under `dev_harness/skills/`
and this file. These live outside it and move by hand:

```
Claude Code user folder        hooks/, skills/, settings.json (wires the hooks)
                               projects/<project folder>/memory/ (the session memory;
                               the project folder name follows the repository path,
                               so copy the memory into the new name)
his runtime folders            ~/.acervator/ and ~/.acervator_logs/ (he copies them;
                               a session never reads the state or the credentials)
his venue exports              artifacts/evidence-input/ inside each tree (gitignored)
his product documentation      the folder holding his evidence presentation and
                               newest exports
GitHub                         gh auth login, and the git identity
```

Then, in each tree he launches from:

```bash
pip install -e .                                  # Python 3.14; groups in pyproject.toml
npm install --no-audit --no-fund                  # analyzers at the root
(cd desktop && npm ci --no-audit --no-fund) && node desktop/node_modules/electron/install.js
python BUILD.py                                   # read dist/ afterwards
python -m tools.hop_check                         # exit 0 before any work
```

---

## CITED AS ABSENT

- `dev_harness/sigils/semgrep_rule_packs/` is gitignored, because the two packs carry the registry's licence. A new clone holds no such folder until the two fetch commands on `docs/reference/16-sigil-project/code-secure.md` run.
- `artifacts/referee/1633_archive/` is gitignored and sits in the main tree only. It holds the 334 comments purged from #1633 on 2026-11-21 and the body's 68 earlier revisions. #1633 closed on 2026-11-23, and the folder stays as its record.
