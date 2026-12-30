# Harness hook registrations

Each hook in `dev_harness/hooks/` runs at the event below, on the matcher that
`dev_harness/hooks/settings_hooks.json` gives it. In that file `__HOOK_DIR__`
stands for `~/.claude/hooks/`, where each hook is copied.

## PreToolUse

- `verify_release_gate.py` on `Write|Edit`
- `archetype_gate.py --pre` on `Write|Edit`
- `block_unanchored_docstring.py` on `Write|Edit`
- `block_heredoc.py` on `Bash|PowerShell|Monitor`
- `block_heavy_run.py` on `Bash|PowerShell|Monitor`
- `check_directive_drift.py` on `Agent`
- `block_uncanonized_workflow.py` on `Agent` — refuses a commissioning brief that
  omits the six questions, a reading shown to fail, the merge gate command, or a
  bare skill line. A brief that is not commissioning exits 0.
- `block_uncited_directive.py` on `Agent|Bash|PowerShell|Monitor`, with a
  30-second timeout — refuses a commissioning brief that leaves out a directive
  comment id of an issue its first paragraph names, or names no existing page
  under `docs/manual/` or `docs/reference/`. It refuses a gh call that edits an
  issue body when the body leaves out a directive comment id of that issue, and
  either call when the comments cannot be read. A brief that is not
  commissioning, and a call that edits no issue body, exit 0 with no lookup. It
  imports `block_uncanonized_workflow.py`, so the two are copied together, and
  `gate_workflow_script.py` runs it over a Workflow script.
- `block_unreachable_done.py` on `Agent`
- `block_off_item.py` on `Agent|SendMessage`
- `block_new_test.py` on `Write|NotebookEdit`
- `block_narrowed_bar.py` on `Agent|SendMessage`
- `block_subsystem_anchor.py` on `Agent|SendMessage`
- `block_custom_test_run.py` on `Bash|PowerShell|Monitor`
- `block_coined_instrument.py` on `Agent|SendMessage|Write|NotebookEdit` —
  `speakable` drops fenced blocks and lines beginning with `>` before matching,
  so a brief that quotes the banned words passes and the same words as a
  proposal still exit 2.
- `block_alt_grounding.py` on `Agent|SendMessage`
- `block_detour.py` on `Agent|SendMessage|Write|NotebookEdit`
- `block_table_search.py` on `Bash|PowerShell|Grep|Glob`
- `block_missing_skills.py` on `Agent`
- `gate_workflow_script.py` on `Workflow`
- `block_delegated_canon.py` on `Workflow` — refuses a `Workflow` script whose
  `agent(...)` call carries a canon run in its arguments, including a name built
  by `+` or by a template slot. A script that authors, one that runs the canon
  itself through `bash(...)`, one that only quotes a canon command, and one that
  names an archetype without instructing a run all exit 0.
- `block_stand_in_brief.py` on `Agent|SendMessage` — refuses a brief that asks
  a unit to drive code against a stand-in venue, exchange, feed or endpoint, and
  refuses a brief that reads an empty end state as a pass; a sentence that
  forbids a stand-in exits 0.
- `block_conversion_table_grounding.py` on `Agent` — refuses a brief that
  grounds a unit to the conversion table; a brief naming its own issue exits 0.
- `block_banned_words.py` on `Agent` — refuses the banned vocabulary in a brief,
  as it does in a reply under `Stop`.
- `block_screen_point_input.py` on `Write|NotebookEdit` — refuses a script file
  that posts input at a screen point or reads the window under a point; a
  window-handle script and the hook's own path exit 0.
- `block_unloaded_skills.py` on
  `Agent|Workflow|Write|Edit|NotebookEdit|Bash|PowerShell|Monitor|SendMessage`

## PostToolUse

- `archetype_gate.py` on `Write|Edit`
- `block_unloaded_skills.py` on `Skill`
- `flag_truncated_listing.py` on `Bash|PowerShell` — refuses nothing. When the
  call's `stdout` holds as many lines as a `head`, `tail` or `Select-Object`
  limit in its command, it adds a note that the listing may be cut and is not a
  count. Driven over 12 payloads, 0 wrong.

## UserPromptSubmit

- `prompt_router.py` on `(any)`

## Stop

- `session_stop_backstop.py` on `*`
- `block_long_reply.py` on `(any)`
- `block_unanchored_claim.py` on `(any)`
- `block_deflection.py` on `(any)` — a deflection exits 2, and the same words
  behind `>` exit 0.
- `block_banned_words.py` on `(any)` — refuses the vocabulary the operator
  banned on 2026-09-07 in a reply.

## SessionStart

- `block_unloaded_skills.py` on `startup|resume|clear|compact`

## Imported, not run

`transcript_tail.py` holds the one reader for a session transcript. No event
runs it. It reads the file from its end, one 64 KiB block at a time, and stops
at the row the caller needs. Four hooks import it:

```
block_long_reply.py         last_reply, rows_from_end
block_unanchored_claim.py   last_reply
block_deflection.py         last_reply
block_banned_words.py       last_reply
```

It is copied to `~/.claude/hooks/` beside them. Without it, each of the four
exits 1 at its import with `ModuleNotFoundError`, and no reply is read.
