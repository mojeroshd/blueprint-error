# Cleanup / simplification defect ledger (2026-12-16)

Whole-repo inventory at main cf8968d6: 932 files (TOOLCHAIN 610, docs 245,
scripts 65, tests 4, .github 2, root 6), 427 .py, 35 MB tree.
Branches: main, episode/e21 (ancestor of main), chore/coderabbit-config
(PR #3 open), audit-plants-259381ee (not ancestor, kept).
Templates: 29 classified = 20 kept (11 used E19-E21, 9 retained unused,
selection-listed) + 1 banned + 8 superseded; validator refuses
banned/superseded at/after ban episode; all 29 in contracts.json.
Checks: 130 registry rows; 6 categories; 92 block release; 99 block
something (lean_contract release_blocking_ids/blocking_today_ids, pinned
by registry tests; docs/RULES.md C03 agrees). 89/96 is historical.
Docs: 17 docs, 3 current / 12 stale / 2 can't tell (doc_drift_check).
Shortcut debt: 0 markers.

| id | item | state |
|---|---|---|
| C1 | 6 zero-reference dead files deleted (visual_parent_v27 broken import, reference_parent_v29, regression_runner, trace_file_reads, 2 v31 probes); external cron scan clean | CLOSED this PR |
| C2 | LAYER_CHECK_IDS mirrored copy in build_yield_ledger | CLOSED this PR (imports still_preflight) |
| C3 | Advisory count 17 vs 18 contradiction | CLOSED this PR (17; flash deleted 2026-12-14) |
| C4 | Stale check numbers/comments (90/97, "six checks") | CLOSED this PR (92/99, six categories) |
| C5 | fetch_goldens.py zero refs | OPEN: sole goldens restore route; wire into docs/runbook, do not delete |
| C6 | 12 stale docs (ADVISOR_HANDOFF, BASELINES, CAPABILITIES, DECISIONS, FRICTION_LOG, LESSONS, PRODUCTION-LINE, RULES, RUNBOOK, STAGE_RULES, growth plan, thumbnail-policy) | OPEN: refresh or archive each |
| C7 | E21 ledger duplicates (c13/c14/c16 snapshot pdf = .bin, 1.6 MB) | OPEN: seal-hash risk, needs packet owner |
| C8 | closed-packets index missing e19; no e20 closed summary | OPEN |
| C9 | NumberCard default in build_shotlist nc() authors static card | OPEN |
| C10 | Banned/superseded names in credit-exempt tuple build_shotlist.py:577 | OPEN: prove validator ban first |
| C11 | audit-plants branch + PR #3 CodeRabbit config | OPEN: PR #3 re-review/merge; plants branch disposition |
| C12 | Branch protection on main | OPEN: owner clicks or PAT Administration permission |
| C13 | Era code / seal layer removal | OPEN: after E18 publishes (2026-12-17), family by family |
| C14 | kit-builder private at quota reset | OPEN: watcher 2027-01-08 |
| C15 | Day-30 check review | OPEN: 2027-01-09 |

Independent audit prompt: read-only, fetch this file + main, verify every
count from code, attack C1 deletions for hidden consumers (cron, CI,
discovery), confirm templates 29/20/9 and check counts 92/99, return
patch/design/proof in reply only.
