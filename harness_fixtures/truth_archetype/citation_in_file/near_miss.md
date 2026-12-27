# Truth Archetype T011 — near misses

Ground truth: run with `--item 1911`, `TruthArchetype` reports no T011 finding
on this page, and the CLI returns 0. Each wrong citation of the known-bad page
sits here inside a code fence, double quotes or a block quote, which keep the
handling they had before T011. A line naming the path that does not exist says
so, which T001 reads as agreement.

```
dev_harness/harness/docs_archetype.py, in build_tree_index
dev_harness/harness/truth_archetype.py, in resolve_every_claim
dev_harness/harness/truth_archetype.py, in TruthArchetype.verify_citation
dev_harness/harness/claim_resolver.py, in resolve_claim      no such file
src/gui/web/alerts_tab.js, in acervatorFabricatedAction
docs/reference/11-hop-protocol-and-rules-registry.md, in The fabricated registry
.github/workflows/ci.yml, in fabricated_job
`dev_harness/harness/report.py`, in `TruthArchetype`
```

A draft wrote "`dev_harness/harness/docs_archetype.py, in build_tree_index`" for the index.

A draft wrote "`dev_harness/harness/truth_archetype.py, in resolve_every_claim`" for the resolver.

A draft wrote “`dev_harness/harness/truth_archetype.py, in TruthArchetype.verify_citation`” for the check.

A draft wrote "`dev_harness/harness/claim_resolver.py, in resolve_claim`", a file that does not exist.

A draft wrote "`src/gui/web/alerts_tab.js, in acervatorFabricatedAction`" for the screen.

A draft wrote "`docs/reference/11-hop-protocol-and-rules-registry.md, in The fabricated registry`" for the page.

A draft wrote "`.github/workflows/ci.yml, in fabricated_job`" for the workflow.

A draft wrote "`dev_harness/harness/report.py`, in `TruthArchetype`" for the report.

> A draft wrote `dev_harness/harness/truth_archetype.py, in resolve_every_claim` in a block quote.
