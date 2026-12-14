# Phase 1 acceptance fixtures

These are immutable historical test inputs, **not active projects or reusable
owner consent**. Do not run paid tools or modify these files.

| Fixture | Purpose / acceptance consumer |
| --- | --- |
| `ctc_review_axes/annotations.json` | Human review-axis annotations for existing-audio tests. |
| `ctc_review_axes/retained_notes.json` | Retained audio-review observations used by those tests. |
| `ctc_review_axes/saved_report.json` | Saved CTC alignment report used by those tests; no model download. |

EP2 and Kreuger fixtures were deleted (simplify round 3 and audit cleanup 2026-12-12); they remain in Git history at tags `archive/pre-simplify3-2026-12-12` / `archive/pre-auditfix-20261212`.
The 20 already-quarantined legacy suites remain uncertified; their unconsumed
fixtures are available in Git history at `cfe9208` rather than in main.
