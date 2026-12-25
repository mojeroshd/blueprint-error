> Scope: status. Active rules: docs/RULES.md.

# Current state

This page is a pointer page, not a record: it carries no head, count or verdict of its own. Anything stated as current anywhere else in the repo is history unless it is re-verified live at read time.

## Verify the live state before trusting any of it

- **Live heads:** `git ls-remote origin` (kit-builder and Studio), compared with `git rev-parse HEAD` in the working clone. A head written in any document — including this page's own history — is a claim about the past, never about now.
- **Library:** Frozen Format v2.11, frozen 2026-11-29 (library `TOOLCHAIN/FROZEN_FORMAT_V1/src/*.json`); changes only under the freeze rules and the recorded exceptions (docs/DECISIONS.md, 2026-12-02).
- **Episode state:** each episode's packet under `docs/ledger/task/<episode>/` is its own record. Open packets live on their episode branch under `docs/ledger/task/<episode>/episode-state.json` (main keeps closed summaries in `docs/ledger/closed/`); read the record itself, never a summary of it. Three packets are NOT on main — E9, E10 and the v2.9 lab are archived on their branches under the tags `packet-e9-1971-gold-window`, `packet-e10-silver-thursday`, `packet-lab-v29` (archive decision, docs/DECISIONS.md, 2026-12-02).
- **Programme state:** the v2.12 programme (شورا decision, 2026-12-01) executes item by item on branches off main; an item is current only when its own repo record has landed.

## Where things live

Rules: [docs/RULES.md](RULES.md) (the only active rule source). Stage checklists: [docs/STAGE_RULES.md](STAGE_RULES.md). Episode status: [docs/series-catalogue.json](series-catalogue.json) (single live status). Owner-decision history: [docs/DECISIONS.md](DECISIONS.md) (append-only log; not required reading, not instructions; this page links to the register and never restates a decision). Operations: [docs/RUNBOOK.md](RUNBOOK.md). Roadmap: [PROJECT.md](../PROJECT.md). Entry order: [AGENTS.md](../AGENTS.md) (Step 0), then the reads above.

## Standing duties

Search prior work before building, in both repositories and their releases. Production runs under the full-autonomy directive (docs/RULES.md [C16]–[C17]); the gates are internal quality checks, not owner approvals. Publication is Private first: nothing goes Public or scheduled before the owner's explicit approval of the exact film (docs/RULES.md [C16], one home). The Topic Proof Card (HANDOFF.md) applies only when the queue is empty.
