## v17 — Adaptive duration precedence for NEW episodes
9–10 minutes (540–600s) is a planning reference, NOT a duration/word/beat quota. Start with the shortest COMPLETE narrative fulfilling one audience promise: event, causal mechanism, and evidence boundary. Expand only to fix a named comprehension loss, resolve a consequential question, change the meaning of evidence, or allow purposeful visual comprehension. Remove repetition and tangents; split two independent promises instead of compressing both. Never stretch audio, add filler holds, speed-read, or authorize another synthesis just to hit a clock.
Before the pre-audio duration plan and audio, the operator authors the actual-script-bound `.duration-plan.json` under ADAPTIVE_DURATION.md. Every beat needs its new understanding and loss-if-removed; all non-overlap holds and the ending are counted. Justify shorter/reference/longer and assess scope splitting. Independent B audit must bind `duration_plan_sha256`; local structural readiness is NOT semantic approval. Duration plan is advisory (X4, docs/STAGE_RULES.md); no gate enforces it.
New hosts use `duration_policy=adaptive-understanding.v1`. Actual decoded narration is assessed against the PRE-audio budget; deviation requires independent, exact-audio/plan-bound editorial reassessment, not automatic regeneration or repeated owner approval solely for duration. Final encoded clock includes the intentionally implemented ending; existing permissions, actual listening/AV review, immutable masters remain; narration attempts are capped at 10 per part (docs/RULES.md K06 — two parts from Episode 20, one legacy whole take before). Existing frozen hosts/locks keep their old contract; do not migrate accepted outputs. Legacy 15–20min/2070-word floors and 10–<15min short exceptions below are compatibility ONLY, not current episode targets. See ADAPTIVE_DURATION.md.

## Narrative Design for Retention

- Blueprint Error story-first standard (owner, 2026-12-24; replaces the Time And Ledger "follow the money" lead): (1) human stakes first — real named people in tense rooms, real-time decisions with lives, launches or livelihoods at risk; (2) every mechanism in plain everyday language, one or two sentences with an analogy where it helps, never a jargon wall or a repeated part code; (3) an open loop in the first 30 seconds that the ending pays off; (4) a re-hook every 60–90 seconds — a new question, warning, test result or decision that raises the stakes; (5) zero textbook or lecture repetition — never re-explain what the viewer already has. The script answers who built or approved the flaw, what the checks missed, and who paid (docs/STORY_FORMAT.md, The Ledger), unless the plan records a waiver. The viewer benefit is understanding, never fear for its own sake.
- Build one causal viewing experience, not a list of facts. In `00_PLAN.md` define the opening gap, the concrete viewer promise, the question chain that keeps that gap alive, the escalation path, and the specific payoff that closes it. Every major claim must advance that path or be cut.
- The hook starts with the most consequential unresolved fact, conflict or outcome the research can honestly support. Give enough orientation to understand why it matters, but delay background that does not sharpen the immediate question. Never use a generic greeting, topic announcement, call to action, empty tease or claim the episode cannot later pay off (`check.py text` blocks greeting / announcement / call-to-action phrasing in the first `LIMITS.json → script.hook_words` spoken words).
- Curiosity is causal, not cryptic. Each answered question should expose a more useful question, complication or consequence. Withholding basic context, stacking unrelated surprises and saying "but it gets crazier" without substance are not curiosity.
- Escalation must change the viewer's model: raise the stakes, narrow the options, introduce stronger evidence, reveal a mechanism, overturn an assumption or make the consequence more concrete. Repetition at a louder pitch is not escalation. Put the strongest defensible turn late enough to build toward, but early enough that the payoff has room to land.
- The payoff explicitly resolves the opening gap and delivers the promised understanding. It should connect the decisive evidence to its consequence, then stop. Do not bolt on a recap, second ending or unrelated call to action after the emotional and intellectual resolution.
- A beat is one meaningful narrative turn, not a slot in a template. Choose the fewest beats that preserve the causal chain, within the configured minimum and maximum. Start a new beat only when the question, evidence, stakes, interpretation or consequence materially changes. Hook, curiosity, escalation and payoff are functions of the whole arc; they may share a beat or recur, and never require one beat each. Merge beats that repeat a function; split a beat that contains two turns.
- The configured per-beat word ceiling is an anti-pathology guardrail, not a pacing target. If a beat exceeds it, split only at a genuine narrative turn; never pad a short beat or equalize beat lengths. Hooks and payoffs may be naturally shorter than development beats.
- End each beat with forward pressure created by substance: an unresolved implication, a newly constrained choice, a contradiction or a consequence the next beat answers. Do not use synthetic cliffhangers. The final beat closes the central loop rather than opening a larger unrelated one.


## Written for the ear
One idea per sentence; clear referents; purposeful variation of sentence length; numbers with sourced units/comparisons; no padded clauses or generic suspense. Existing check.py advisories remain advisories. Treat minimum words as a planning proxy, not a reason to damage an accepted narrative. For all new episodes, use the independently reviewed adaptive pre-audio plan, whether shorter or longer. The old planned-short contract is legacy-only; no fabricated review or automatic duration-driven regeneration. Exact decoded runtime remains separate.

## Story-craft review sheet — advisory review artifact

For EVERY episode, the independent reviewer of the narration text (a reviewer who did not write the draft) records a story-craft review sheet in the episode packet before text lock (advisory; no owner approval is sought at this station — C16, the only owner act is final viewing). The sheet replaces free-form review notes; it is a recorded artifact of the existing independent review, not an extra gate. Each of the eight items requires a PASS or FAIL verdict PLUS quoted evidence from the script itself; a bare tick, or a verdict without quoted evidence, is invalid.

1. **Hook.** The hook opens with the most consequential unresolved fact; no greeting, topic announcement or call to action. Evidence: quote the opening lines.
2. **Payoff.** The hook's promise is paid off. Evidence: quote the closing lines that pay it off.
3. **Central question.** The episode's one central question is answered by the end. Evidence: state the answer in one line.
4. **Forward pressure.** Every beat ends with forward pressure created by substance. Evidence: list each beat's closing pressure, or flag the exception.
5. **Question chain.** Each answered question opens a deeper one. Evidence: map the chain briefly.
6. **Escalation.** Escalation changes the viewer's model at least twice. Evidence: name the turns.
7. **Written for the ear.** One idea per sentence, clear referents, no padded clauses. Evidence: spot-check quotations.
8. **Source coverage.** Every claim and number in the script maps to the source map. Evidence: confirm coverage (state what was checked and any unmapped item).

**Section map — recorded field of the sheet (owner decision, 2026-11-22).** Alongside the eight verdict items, the sheet records a section map of the script against the locked story format (docs/STORY_FORMAT.md): every beat of the narration is assigned to exactly one of the eight sections (The Exhibit, The Question, The Rules, The Machine, The Warning, The Break, The Ledger, The Echo), with the approximate share of the whole narration each section occupies. The map is a recorded field, not a ninth verdict item: it carries no PASS/FAIL of its own, but it must be present and complete — a beat assigned to no section, or a section with no beat, is flagged on the sheet. A skipped section is a defect like any other: the narration may omit a section only under a waiver recorded as a row in the Exceptions register (docs/STAGE_RULES.md, rule X6), and shares must sit within the format's flex rule (±5 points by story type).

Any FAIL means the author fixes the script and the reviewer re-reviews the changed material before delivery. The completed sheet is stored with the episode packet and accompanies the narration in the packet. Presentation additionally requires the bound competitor content comparison (research-story.md v16) — for ledger packets this is mechanically guarded by `scripts/stage_preflight.py --station text_lock --review-ready --packet PACKET_DIR`, which fails without a hash-bound comparison record.

### Rationalizations and red flags — read before signing the sheet

The sheet fails in predictable ways. These are the skip modes already paid for in production (E3, 2026-11-19), each with its rebuttal; the anatomy is adopted from addyosmani/agent-skills (owner decision, 2026-11-19, docs/DECISIONS.md).

| Rationalization | Rebuttal |
| --- | --- |
| "The competitor comparison is only about tone and pacing." | It is a content record — opening promise, covered angles, unanswered points, supported quotes, competitor errors and our truthful treatment difference (research-story.md v16). E3's first draft skipped it and the omission reached the owner. |
| "The owner already approved a similar packet." | An approval binds the exact packet and hash shown. A similar packet is a different packet; a changed input requires that gate again. |
| "The mechanical check is just a formality." | Mechanical gates verify integrity, not quality; their pass never replaces this sheet — and their failure is a real stop, not paperwork to route around. |
| "The draft reads well; the sheet is a formality." | A verdict without quoted evidence is invalid by the sheet's own rule. If the evidence cannot be quoted from the script, the item fails. |
| "We can fix it after the owner sees the text." | Fix and re-review happen before delivery. Final viewing is a decision on finished work, not the review step. |
| "That number is just a rounding of the source value." | A rounding passes only when it is declared in the claim ledger and mechanically verified against the sourced precise value (owner decision, option B, 2026-11-19). An undeclared rounding fails like any unmapped number. |
| "The reviewer can be the author; they know the material best." | The sheet requires a reviewer who did not write the draft. Self-review is the configuration that let the E3 comparison skip through. |

Red flags — stop and re-check before the narration is presented:

- The narration is about to be shown to the owner and the comparison record is not hash-bound to the packet.
- An item's evidence cell quotes the plan, or the reviewer's paraphrase, instead of the script itself.
- A diagnostic pass (doctor, preflight) is being treated as consent, or as a quality verdict.
- An earlier approval is being cited for an artifact whose bytes changed after that approval.
- A gate step was run off-pipeline "to save time" and the episode state record will be "caught up later".
