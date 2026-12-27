# Truth Archetype T011 — known bad

Ground truth: run with `--item 1911`, `TruthArchetype` MUST report T011 at high
on each citation below, and the CLI MUST return 1. Each citation is written in
the form the rule reads, and each one is wrong.

A real symbol cited in the wrong file: `dev_harness/harness/docs_archetype.py, in build_tree_index`.

A symbol no file defines: `dev_harness/harness/truth_archetype.py, in resolve_every_claim`.

A dotted method its class lacks: `dev_harness/harness/truth_archetype.py, in TruthArchetype.verify_citation`.

A path that does not exist: `dev_harness/harness/claim_resolver.py, in resolve_claim`.

A screen script name the script never holds: `src/gui/web/alerts_tab.js, in acervatorFabricatedAction`.

A heading the page does not carry: `docs/reference/11-hop-protocol-and-rules-registry.md, in The fabricated registry`.

A workflow job the workflow does not carry: `.github/workflows/ci.yml, in fabricated_job`.

A path span, then a symbol its file does not define: `dev_harness/harness/report.py`, in `TruthArchetype`.
