# External Agent Prompts

## Set the access boundary first

- Assume every external agent can write until the user confirms otherwise in the current task, because connected agents often hold edit, commit, and push access that is invisible from the prompt side.

- Open every prompt with the access boundary in plain words, stating that the task is read only and that the agent must not edit, create, delete, commit, push, open pull requests or issues, or change settings.

- Name the exact deliverable that replaces writing, such as findings with file and line evidence, a design, or a patch returned as text for the coordinator to apply and prove.

- Allow writing only when the user explicitly authorizes it for this task, and then name the exact files, branch, and actions allowed instead of granting open ended access.

- Keep secrets, tokens, and credentials out of every prompt, and point the agent at the repository path and commit where its evidence pack lives instead of attaching files for the user to forward.

## Write one prompt that finishes the job

- State the whole job in a single prompt, including the goal, the scope, the order of work, the decisions the agent may make on its own, and the completion criterion that tells it the task is done.

- Tell the agent to choose the best option when several routes exist and to continue to completion without asking the user what to do next, because drip by drip relay prompts waste the user's time and stall the work.

- Tell the agent what to do when part of the task is blocked, which is to record the exact blocker and its evidence, finish everything else, and report the blocked part plainly in the final answer.

- Verify every factual premise the prompt asserts about the code or records against the source itself before sending, and delete any premise you cannot prove.

## Match the demand to what the recipient can actually do

- Build the recipient set from the records before writing or offering the prompt, covering any mandatory roster for this kind of task, who has already been consulted, and what each recipient is proven able to do, and name that set explicitly instead of offering a generic prompt for the user's agents.

- Treat a partial recipient set as partial in every report and synthesis, add any missing mandatory recipient or name it as still open before acting on the answers, and never present a subset as the full council or full review.

- Establish the recipient's real capabilities before assigning any check, covering code execution, network access, repository reading, opening the artifact itself, and perceiving it in the modality the task needs, from its prior replies or a proven route rather than from assumption.

- Judge modality per model, mode, and session rather than per service name, because one route may take video frames without audio, another may receive only frames plus a transcript instead of the sound itself, and upload length or size caps may force split parts with recorded offsets.

- Scope the prompt and the weight of the answer to the modality actually delivered, so a visual-only or transcript-based reviewer is never asked for or treated as judging pronunciation, music, sound levels, or sync it cannot hear.

- Name only recipients proven for the required modality when handing the user a prompt to forward, give other recipients an adapted text or evidence variant they can execute, or exclude them explicitly.

- Give every execution demand a reachable input, meaning the exact commit and paths plus the artifact in a form that recipient can open, bound by its hash and its full duration or size, because a private link, a deleted artifact, or a short sample cannot support a verdict on the final artifact.

- Give repo connected agents exact paths, branches, commits, and claims to confirm or refute, and give agents without repo access one self contained prompt that carries the needed evidence inline.

- Remove the execution demand when you cannot provide that access, and scope the prompt to what that recipient can evidence instead, such as reading records, refuting claims, or reviewing a design.

- Ask the agent to separate verified findings, unverified items, and items not executable in its environment, and never force a binary pass or fail verdict where the only failure is the recipient's lack of access.

- Demand executed evidence only for checks the recipient can execute, such as files opened, commands run, and outputs shown, and ask it to mark anything else unverified instead of guessing.

- Treat a reply that could not run the checks as a prompt and routing failure in your synthesis, not as a product defect, and do not count repeated identical absence verdicts from several recipients as independent findings.

- Fix the route once before sending again, by providing an accessible copy of the artifact, choosing a recipient that can execute, or running the check yourself, rather than broadcasting the same impossible prompt to more agents.

## For a change, have them write it first

- When the user has directed that changes be written by the external agents they provided before you implement them, send the problem to the full recipient set before writing your own implementation, and ask each recipient to write the change itself, meaning the complete patch or design as text, the exact files it touches, and the proof and deliberate bad cases that would show it works.

- Do not write the change solo first and then ask the recipients only to attack or review your draft, because that reverses the directed order and anchors every answer on your draft.

- Do not implement while the writings are still pending and call the result theirs, and label any urgent partial implementation you must start early as your own unreviewed draft until the writings arrive.

- Read every writing in full, take the best parts, then implement and prove the result yourself on the real artifact, since their writing replaces your first draft and never replaces your verification.

## Verify dispatch before you report it

- Treat starting a browser task, opening the service, or the user saying an account is connected as an attempt, not as proof that the prompt reached the recipient or that its access works in the session you are actually using.

- Before naming a recipient as sent, or telling the user not to send the prompt there again, verify in that signed in session that the account is the intended one, the requested model or mode is available rather than locked or under maintenance, any repository connection works for that account, and the submitted prompt is visible or accepted there.

- Report any recipient that fails one of those checks as not yet sent or unverified, name the exact blocker, and route an evidence pack or another capable recipient instead of recording the connection as a fact.

- Name a substituted model or mode as a substitution in the report, because an answer from a fallback mode is not an answer from the mode the user asked for.

- Keep one state per recipient, moving only from prepared, to dispatch started, to submitted with a receipt, to answered, and use the word sent only for the submitted state, including synonyms such as gave it to them, handed it over, or started the council.

- Never claim sent in the same message that starts the browser or subagent task that is supposed to send it, because a task acceptance card proves only that work was queued, and the receipt must come back first showing the submitted prompt visible or generating in that recipient's own session, with its conversation title or identifier where the service shows one.

- Treat a report made before any receipt arrives as a progress note that says sending or not yet verified and names who is still pending, and require a separate receipt for every recipient in a multi recipient claim, because one recipient's receipt covers nobody else and a partial list reported as complete is a false claim.

## Final check before you report

- Read the finished prompt once as the recipient and ask whether it could change anything the user did not intend, and rewrite the boundary until the answer is no.

- Read it again and ask whether the agent could finish the whole task from this one prompt without another message from the user, and fill any gap that would force a relay round.

- Confirm the prompt names where the evidence lives, what done looks like, and what form the answer takes, so the reply can be judged by what it executed rather than by its tone.

- Confirm every check the prompt demands is executable by this recipient with the access, artifact, and modality you actually provided, and rewrite or remove any check that is not.

- Confirm the recipient set against the recorded roster before reporting or synthesizing, cite the records checked before saying no route or recipient exists, and name any mandatory recipient still missing.

- Confirm dispatch itself before reporting it, covering the signed in account, the available model or mode, the working connection, and the visible submitted prompt for every recipient you name.

- Confirm the receipt for each named recipient came back before this message rather than being expected from a task just started, and downgrade any recipient without one to sending or not yet verified.

- Confirm a change the user directed external agents to write first was actually sent to them to write before your own implementation existed, and that no solo draft was presented to them as the thing to merely attack.

## Available connectors

- [GitHub](/opt/hatch/connectors/github/CONNECTOR.md) for reading the exact repository state, paths, and commits a prompt points external agents at.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Run the consultation yourself on accounts the user has provided when a route exists, and reserve forwarded prompts for agents only the user can reach.

- Send the same complete prompt to several agents in parallel only when each of them can access the evidence, perceive it in the required modality, and execute the checks it demands, and tailor the prompt to each recipient's capabilities otherwise.
