# Workflow v1 — maker-checker, hash-derived status, pull queue

Source: شورا consult 2026-12-18 (Duck Opus, ML.ai Opus, two owner-forwarded
repo audits). Converged diagnosis: status/rules/memory lived in agent prose;
473 of 1,534 commits were fix/reseal/rehash; gates yielded 5 confirmed
catches; the judged agent typed its own seals/attestations.

## The three mechanisms (v1, additive — nothing deleted yet)

1. **Maker-checker.** The making agent never writes ready/seal/status.
   `./run check <packet>` is read-only over the packet, binds sha256 of
   every input it judged, and refuses to write its report inside the
   packet. The checker is total: malformed packet/catalogue input
   yields FAIL checks, never a crash. Required artifacts
   (narration/shotlist/claim-ledger/packaging/pool) must exist.
2. **Recomputed status.** `./run status` recomputes the checks on the
   packet files on disk, beside the catalogue's platform facts
   (video_id/publish_at) and packet artifact hashes. Checker reports
   are a cache/audit trail only — the newest report's freshness
   (FRESH/STALE) is shown, but a forged or stale report can never
   make status PASS. Typed stage/status fields inside packets are
   never read as truth. Status reported to the owner is this output,
   pasted — a status sentence without it is a defect.
3. **Pull queue, WIP = 2.** `./run next` pulls both slots together:
   Finishing (in-production episode until the recomputed checker
   passes) and, in parallel, Preparing (queue head pitch/script);
   queue empty after PASS pulls Shorts from the last approved
   master. A blocked Finishing slot therefore never idles the
   agent — Preparing work is already pulled. Waiting is a state of
   a card, never of the agent.

## Rules as tests

A rule exists only as a check with a planted-violation fixture (red) and
a clean case (green) in `workflow/tests/test_workflow.py`, wired in CI
(`.github/workflows/workflow-v1.yml`). First checks, from proven catches:
required_artifacts, claims_sourced (locatable source + verified/
corrected status), no_internal_id_leak (E22 "(C04)" on screen),
endcard_queue_head (exactly one, last shot, queue head only — never
in-production/published; E11 class), quotes_verbatim,
narration_runtime, shotlist_contiguous (end = start + duration). Budget: new check only for a
defect class that actually escaped; zero catches in 60 days = delete
candidate. Subjective taste stays on the owner's watch list, not in code.

## Freeze / migration

Existing seal, ledger and gate machinery is untouched by v1 and keeps
running. Deleting agent-typed records, collapsing stages, and retiring
advisory checks are separate later decisions, taken only after v1 proves
itself on a full episode (E23) with escaped-defects = 0. Metrics:
episodes/week, lead time, owner-caught escapes, first-pass checker rate,
tooling share of commits (target < 20%).
