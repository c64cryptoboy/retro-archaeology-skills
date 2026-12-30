---
name: github-issue-writing
description: "Draft clear, concise GitHub issues, pull-request descriptions, and issue/PR comments from evidence. Use when turning logs, code findings, discussions, or user reports into GitHub-ready text. Keep public drafts portable: omit arbitrary local paths and harness details unless essential to reproduction, while preserving relevant build provenance and observed behavior. Never post or submit. For bug issues, give practical impact, reproduction, expected behavior, and a focused fix when supported. Also use for early PR scope/consequence checks, bounded prerequisite triage and pivots back to the requested feature, and operator-run command handoffs accompanying GitHub work."
license: MIT
---

# GitHub Issue, Pull Request, and Comment Drafting

Use this skill to produce polished GitHub issues, pull-request descriptions, and comments suitable for copying into GitHub.

This skill prepares scope recommendations, drafts, and operator-run handoff scripts only.  It does not authorize implementation, executing those scripts, or performing Git/GitHub mutations.

Do not:

* create an issue,
* submit an issue,
* open or merge a pull request,
* post comments,
* modify an existing issue,
* assign users,
* add labels,
* or perform any GitHub write action.

Even if GitHub tools are available, only inspect source material when needed to understand the issue. Return the proposed issue text to the user for review.

## Goals

Produce drafts that are:

* concise,
* technically accurate,
* easy for a maintainer to understand,
* actionable,
* reproducible when the problem is a bug,
* explicit about expected versus actual behavior,
* clear about practical impact,
* grounded in evidence rather than speculation.

A maintainer should be able to quickly answer:

1. What is wrong or being requested?
2. **Who or what does it affect, and why does it matter?**
3. How can I reproduce or observe it?
4. What should happen instead?
5. Is there an obvious fix or implementation direction?

## Proportional engineering and stopping criteria

Use these rules throughout PR planning, implementation, review, testing, and preparation.  They govern the scope and stopping decisions in the sections below.  Apply the repository's established standards in proportion to the change's actual risk; do not impose a stronger private assurance standard by default.

The following prompts are retained verbatim:

* Favor simplicity. Make the smallest reasonable change that solves the actual problem.
* Prioritize evidence over speculation. Focus on bugs, edge cases, and compatibility concerns supported by code, tests, specifications, or realistic usage.
* Don't overengineer. Avoid speculative defensive programming, unnecessary abstractions, and elaborate handling of unlikely scenarios.
* Be proportional. The amount of investigation and testing should match the scope and risk of the change.
* Timebox uncertainty. If an edge case cannot be reproduced, measured, or reasonably validated, document the uncertainty briefly and move on unless the potential consequences are serious.
* Know when to stop. Once the implementation works, relevant tests pass, and no credible blockers remain, consider the task complete.
* Don't chase perfection. A focused, maintainable PR is better than an exhaustive solution to hypothetical problems.
* Once the change works, relevant tests pass, and no credible blockers remain, stop investigating and prepare the PR.
* Optimize for correct, appropriately scoped, mergeable PRs—not for eliminating every conceivable uncertainty.

An unmeasured optional guarantee or speculative edge case is not automatically a PR blocker.  Document nonblocking limitations briefly, and proceed to preparation without another investigation or review cycle unless new evidence identifies a credible blocker.  This does not permit hiding failures, weakening required tests, or claiming unrun checks passed.

## Warn about scope consequences before feature work

Apply this checkpoint when planning a PR, not only when writing its description.  A short request can require a new subsystem or stronger guarantees than the existing implementation provides.  Do not assume that exposing existing functionality through an API is merely a wrapper.

Before proceeding with a feature that could substantially expand the work, tell the user directly:

* What can reuse existing behavior, and what needs new mechanisms, finer tracking, synchronization, or architectural changes.
* The likely implementation and validation consequences, including new fixtures, native runs, rebuilds, and uncertain prerequisites.  State uncertainty rather than inventing a schedule.
* Any likely continuing runtime, memory, or compatibility cost, including work performed even when the new API is not called.
* A smaller useful PR that preserves existing semantics, versus a separate exploratory or higher-fidelity PR, when that is a meaningful split.

For example, exposing an existing rewind control and promising “go back N instructions” may be very different projects: the latter might require continuously maintained instruction history and new correctness tests.  Explain that consequence before undertaking the extra work, and let the user choose whether to keep, defer, or split it.  If the expansion becomes apparent during investigation, pause the expanded work and raise it then, not after implementation or benchmarking.

Use a bounded source/dependency check to establish the choice; do not start an open-ended feasibility study, test matrix, or unrelated bug hunt.  Record the selected scope, finite deliverable, and stop condition.  Reopen the decision only for a material new consequence.  A narrower PR still requires safe operation, truthful completion/error reporting, and appropriate validation; never manufacture a split by weakening tests or claiming unsupported guarantees.  This checkpoint does not authorize implementation or publication.

## Keep prerequisite work bounded and return to the feature

Deliver the requested capability, not a progressively larger repair program.  The user should not need domain expertise to keep the engineering effort on course.  Record the original user benefit, the smallest useful contract, and what completion requires; measure progress against that result, not the number of helpers, reviews, or successful intermediate checks.

When a bug or infrastructure problem appears:

1. **Classify it before making it a dependency.**  Distinguish a regression introduced by the proposed change, an inherited defect, a limitation of a stronger optional guarantee, and a fault in our own testing or delivery machinery.  Use evidence from the relevant baseline; failure in an unpublished patch is not automatically an upstream bug.
2. **Fix first only when necessary and tractable.**  A prerequisite needs a focused cause, a small repair, and an affordable validation path.  An unrelated small fix can be proposed separately without holding up the feature.  Do not require broad cleanup merely because the opportunity to investigate it arose.
3. **Set a cumulative effort limit.**  Before pursuing a prerequisite, state the hypothesis, smallest discriminating check, success condition, and finite attempt or effort budget.  If no budget was agreed, reassess after two unsuccessful fix-and-validation cycles, or sooner when scope expands.  Count user-run commands, long builds, agent/review work, and test-harness repairs as part of the same cost.  A new packet, renamed subproblem, fresh agent, or smaller-looking next probe does not reset the budget.
4. **Pivot when work stops converging.**  Repeated failures without a narrowing cause, growing validation machinery, or little progress toward the original capability are reasons to stop that repair lane, not ask for another routine retry.  Preserve the useful evidence and prepare an issue draft with observed facts, uncertainties, attempted approaches, and possible next steps.  Do not publish it automatically.  Return to the original feature wherever it is genuinely separable; only a materially changed plan justifies extending the repair budget.
5. **Reduce unsupported promises, not correctness.**  An inherited defect need not block a useful feature that neither introduces it nor materially increases exposure to it.  State the actual limits plainly and remove guarantees that depended on the deferred fix.  Check whether automation, polling frequency, new threads, or extra lifecycle transitions amplify the inherited risk; reusing an existing call is not by itself proof of non-regression.  If separation is not possible, offer a concrete smaller capability or explain the blocker rather than pretend the original guarantee still holds.

This is not permission to hide a new regression, knowingly report false success, weaken tests, skip required acceptance gates, or call unrun validation successful.  Keep old failure evidence and distinguish the revised feature contract from the abandoned stronger one.  Changes to defective tests need independent evidence and negative controls that still reject incorrect behavior.  Prefer the project's existing build and test routes; our private validation machinery must not become a larger prerequisite project than the feature itself.

Own this triage and recommend the practical next step.  Ask the user to choose only when value, risk, authority, or material scope changes -- not to supply the technical methodology or approve an endless chain of individually small repairs.  These rules guide separately authorized work; they do not expand this skill's implementation or publication authority.

## Coordinate related open PRs

Use a lightweight overlap check to anticipate integration work without speculatively combining features or predicting which PRs will merge.

* Before handing off a PR, briefly compare its changed paths and shared contracts with the contributor's other open PRs targeting the same upstream branch.  Inspect relevant overlap, not every unrelated PR.
* Flag concrete textual or semantic risks and explicit dependencies, such as shared registrations, tool counts, and tests.  File overlap alone does not prove a conflict; a clean textual merge does not prove compatible behavior.
* Keep independent PRs independent.  Avoid needless overlap in the new change, but do not import another pending PR's features or rewrite sibling branches for hypothetical merge orders.  If an intentional dependency is needed, state it explicitly.
* After a relevant PR actually merges, recheck affected open PRs against the new base and recommend focused updates.  Prepare those updates only when separately authorized, preserving each feature and the merged upstream behavior.
* Do not test every possible merge order, require blanket rebuilds, or create continuous synchronization.  Stop once material overlap, dependencies, and any necessary next action are recorded.

This check does not authorize branch mutations, commits, pushes, or GitHub writes.  Retain the skill's proportional testing and owner-handoff boundaries.

## Recommend useful testing before a PR write-up

Recommend a focused build, regression test, or runtime check when code, tests, specifications, or realistic usage identify a credible concern material to the proposed change.  Explain directly and early what the check would resolve and whether it should precede the write-up or only final submission.  Do not treat every potentially informative measurement as mandatory, repeat sufficient checks without a relevant change, or delay a draft to exhaust hypothetical cases.  Once the proportional stopping criteria above are met, prepare the PR.  Keep genuinely required but unrun tests explicit, and label affected claims provisional; never claim a check passed when it has not run.

## Demo videos for issues and pull requests

Use video when seeing an interaction or a change over time helps a reviewer evaluate it.  Prefer one concise walkthrough per PR when several features fit a natural sequence.  These are upload preferences, not requirements for every contribution.

* Prefer silent H.264 MP4 with no audio track.  Burn concise, readable captions into a separate band below the action.  Explain what to try and what changes without covering the controls or the result.
* Start at 15 fps for mostly static interfaces.  Use 30 fps when motion, scrolling, or timing matters.  Do not exceed 30 fps for the review copy.
* Keep each file under 10 MB.  This is a per-file target, not a budget for the whole PR.  Add another clip only when a separate example is easier to follow or the size limit would otherwise compromise legibility.  Choose natural breaks rather than splitting automatically by feature.  Check [GitHub's attachment limits](https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/attaching-files) if the destination differs.
* Preserve the original recording.  Crop unrelated or private UI, identify mockups separately from working features, and disclose edits that affect timing or interpretation.  Check the exported files for size, format, legibility, and privacy at the expected viewing size.  Hand them to the contributor for review and manual attachment, not automatic upload.

## Tested comment lead

For an issue or PR comment reporting a successful test, open with one short, plain outcome sentence such as “Tested on Windows x64 Debug -- works for me.”  Put supporting environment, checks, and material limits under **Details:** rather than making readers wait for the verdict.  Qualify the lead to the scope actually tested; do not say “works for me” for an unrun test, a failure, or an unverified broader claim.  Keep the details concise and distinguish separate builds or tests when combining evidence.

## Tone

Optional [fresh-reader pass](../../shared/fresh-reader.md) on the draft: Can the recipient explain the impact and tell what to reproduce, review, or decide?

Write like a helpful contributor explaining the change to the maintainer, not an audit report.  Make this the default from the first draft, not a cleanup pass the user has to request.  Use plain, natural language to explain what broke, what changed, and what was tested.  First person is appropriate when describing the user's actual experience (for example, "This fixes the build on my end"); never invent experience or testing.

Lead with the practical question or problem the change helps solve. One or two short, recognizable examples can make a feature easier to understand; prefer generic examples over private project stories. Introduce API names and implementation details after the reader understands the benefit. Use short paragraphs, useful bullets, and ordinary headings such as "What this adds," "How it works," "Testing," and "Limitations and overhead" when they fit. These are options, not a mandatory template.

Prefer concrete verbs to compressed audit labels. For example:

* Instead of "Query nonmutation was validated," say what stayed unchanged: "The checks confirmed that queries leave the tracked records and pause/run state unchanged."
* Instead of "Backend omission regression coverage," say "The test fails if an enabled backend is missing."

Keep important scope limits, but state them simply: "I've only tested x64 Debug" rather than a long defensive disclaimer. Do not soften a limitation into vague reassurance. Preserve exact test scope, configurations, measurements, and meaningful distinctions such as test doubles versus full-application tests, build success versus runtime success, or bookkeeping cost versus whole-application performance. Clear prose must retain the evidence, not merely sound more confident.

Keep detailed hashes, investigative chronology, and toolchain analysis in supporting evidence unless they help the maintainer reproduce or assess the patch. Compare against the relevant upstream or released behavior, not an unpublished development draft. Do not imply the PR fixes an upstream defect when it only corrects an intermediate version of the new change. When work is known to be in progress, a brief acknowledgment that equivalent fixes may already be pending is useful. Avoid ritual caveats and repeated assurances.

Before delivery, read every section from an outside maintainer's perspective: is it clear what the change does, why it helps, what was tested, and what remains uncertain? Rewrite noun-heavy shorthand and internal workflow language as direct statements. Keep necessary technical identifiers, but remove drafting history, needless ceremony, and anything the reader would need our private conversation to interpret. A prose pass alone does not require rerunning tests; recommend new validation only if a changed claim needs new evidence.

## Public-draft boundary: portable evidence, not local harness details

Before delivering **any** issue, PR description, or comment, review the final pasteable text from an outside maintainer's perspective. Raw evidence may contain local usernames, home directories, container mounts, host/guest path translations, scratch names, temporary profiles, ports, PIDs, tokens, or internal harness commands. Keep the original evidence private.  Do not copy incidental local paths or test infrastructure into the public draft merely because they appeared in a log.

Never paste credentials into a draft, attachment, or new evidence copy.  Replace bearer tokens, private keys, session cookies, and signed URL secrets with obvious placeholders before quoting.  For example, keep `Authorization: Bearer <REDACTED>` and the observed HTTP status, not the token.  Check screenshots and link destinations as well as visible text.  If a reproducer needs authentication, explain how to supply a fresh credential locally.

Describe the **relevant input property** instead: for example, "a file path confirmed absent on the Windows host" and the invariant `File not found` result, rather than an arbitrary full path echoed by the application. If exact path syntax or a fixture is necessary to reproduce the bug, provide a portable example clearly marked as illustrative, or use the real path only with the user's approval. Never present a substituted path or edited output as an exact observed transcript. Quote only the stable error fragment when a full error line embeds private details.

Preserve meaningful version/commit and patch provenance, exact error codes, and environment facts that change the result. Mention isolation, a container, or a custom harness only if essential to understanding or reproducing the behavior, not as routine narration. Scan pasted logs, code blocks, screenshots, URLs, and Markdown links too; if an identifier might be sensitive or its relevance is unclear, ask before including it. Do not redact away an actual reproducer or conceal a material testing limitation.

## State impact early

Express the practical impact of the bug or requested feature **early in the issue**, preferably in the opening description or summary.

Do not make the reader work through reproduction steps, implementation details, or source analysis before learning why the issue matters.

For a bug, briefly explain consequences such as:

* operation fails entirely,
* incorrect results are produced,
* data is lost or corrupted,
* valid input is rejected,
* performance degrades significantly,
* interoperability breaks,
* a workflow requires a workaround,
* only particular users, platforms, inputs, or configurations are affected.

For a feature or enhancement, briefly explain what the current limitation prevents or makes difficult.

Prefer concrete impact:

> `FooReader` rejects files containing empty repeated fields, preventing applications from reading otherwise valid datasets containing empty lists.

over:

> `FooReader` does not correctly handle empty repeated fields.

For a feature:

> Supporting custom allocators would allow applications with constrained or externally managed memory to use the library without copying buffers into library-owned allocations.

over:

> It would be useful to support custom allocators.

Keep the impact statement concise and proportional to the issue. Do not exaggerate severity.

If the impact is unknown, do not invent one. State only what can be established from the available evidence.

# Source context

When source material is available, include only the context necessary to understand the issue.

If a relevant source checkout has already been downloaded locally, inspect the implicated code before finalizing a technical issue. Correlate observations with that checkout, state when the running build may differ, and do not claim an exact source-level cause without matching build evidence.

Possible source material includes:

* source code,
* an existing GitHub issue or pull request,
* logs,
* compiler output,
* stack traces,
* command output,
* specifications,
* documentation,
* test results,
* user reports,
* runtime observations.

Keep source context terse.

Prefer:

> `foo()` rejects empty arrays because the validation path treats `length == 0` as an invalid buffer.

over several paragraphs explaining how the source was investigated.

Do not include investigative history unless it materially helps reproduce or understand the problem.

## Quote sparingly

Prefer paraphrasing.

Use short exact excerpts only when:

* an exact error message matters,
* a specific API or specification sentence is important,
* exact output demonstrates the bug,
* exact wording prevents ambiguity.

Preserve relevant identifiers, function names, field names, error codes, and version numbers. Include an exact path or address only when its spelling matters to reproduction or interpretation; otherwise describe the portable property it demonstrates.

# Bug reports

For bugs, loosely follow this structure.

Use sections when the information is available. Omit irrelevant boilerplate rather than filling sections with meaningless placeholders.

## Describe the bug

State the defect clearly and concretely.

Prefer one short paragraph.

Include:

* what component is affected,
* what input or situation triggers the behavior,
* what actually happens,
* and, when useful, why that behavior appears incorrect.

Example:

```markdown
## Describe the bug

`FooReader` rejects files containing an empty repeated field even though the same schema is accepted when the field contains at least one value. The failure occurs during repetition-level validation and prevents otherwise valid files from being read.
```

Avoid vague descriptions such as:

```text
FooReader doesn't work correctly.
```

## To Reproduce

Give the shortest reliable reproduction.

Use numbered steps.

Prefer a minimal reproducible case over a description of a large application workflow.

Example:

```markdown
## To Reproduce

1. Create a file with schema `...`.
2. Write one row where `items` is an empty list.
3. Read the file using `FooReader`.
4. Observe `Invalid repetition level`.
```

Include commands, code, or test cases when they are more precise than prose.

If a tiny program reproduces the issue, include it.

If reproduction depends on a particular file or fixture, identify it clearly.

Do not invent steps that were not established.

If the bug is known from source inspection but has not yet been reproduced, say so explicitly rather than pretending a runtime reproduction exists.

## Expected behavior

State what should happen instead.

Be specific.

Prefer:

```markdown
## Expected behavior

The row should decode successfully with `items` represented as an empty list.
```

over:

```text
It should work correctly.
```

When relevant, connect the expected behavior to:

* documented behavior,
* an existing specification,
* behavior of another implementation,
* established API semantics,
* behavior in an earlier version.

## Actual behavior

The original GitHub template may not contain this heading, but include it when separating expected and observed behavior makes the report clearer.

Example:

```markdown
## Actual behavior

The reader returns `Invalid repetition level` and aborts the scan.
```

For very simple bugs, the actual behavior may already be sufficiently clear in **Describe the bug**.

## Screenshots

Use screenshots only when text cannot adequately convey the problem.

Good reasons include:

* visual corruption,
* rendering/layout problems,
* graphical artifacts,
* UI state that is difficult to describe,
* an application window whose visual relationship is itself the bug.

Do not use screenshots merely to show:

* terminal output,
* error text,
* stack traces,
* source code,
* logs,
* configuration,
* command results.

For those, copy the relevant text into the issue.

If screenshots are unnecessary, omit the section entirely.

Do not write:

```text
Screenshots: N/A
```

unless the project's issue template explicitly requires it.

## Desktop / Environment

Include environment information relevant to reproducing the problem.

At minimum, when applicable:

```markdown
## Desktop

- OS: Windows 11
- Version: 0.64.60.04E
```

Expand when technically relevant:

```markdown
## Environment

- OS: Ubuntu 24.04
- Architecture: x86-64
- Version: 1.8.2
- Python: 3.13.1
- Compiler: clang 19.1
```

Do not include irrelevant environment details simply because they are available.

For platform-independent source bugs, environment information may not be necessary.

## Additional context

Use this for supporting information that does not belong elsewhere.

Possible content:

* regression information,
* affected versions,
* known-good versions,
* related issues or pull requests,
* specification references,
* unusual input characteristics,
* suspected root cause,
* workaround,
* compatibility implications.

Keep it concise.

# Suggested fix

For bugs, include a suggested fix when the correction appears straightforward or strongly supported by the evidence.

Use a section such as:

```markdown
## Suggested fix

Change the zero-length check in `validate_levels()` to permit an empty repeated field and retain the existing validation for non-empty values.
```

A suggested fix may include:

* the likely function or code path to change,
* the condition that appears incorrect,
* a small algorithmic change,
* a missing bounds check,
* a likely test case,
* a documentation correction.

Do not force a suggested fix when the root cause is uncertain.

Instead say, if useful:

```markdown
## Possible cause

The failure appears to originate in `validate_levels()`, but this has not yet been confirmed.
```

Clearly distinguish diagnosis from hypothesis.

## Tests

When an obvious regression test follows from the bug, mention it.

Example:

```markdown
A regression test should cover both an empty list and a non-empty list using the same schema.
```

For source-level bugs, a good suggested fix often includes both:

1. the likely code change,
2. the test that should fail before the change and pass afterward.

# Non-bug issues

Do not use the bug template for feature requests, enhancements, cleanup, standards discussions, or general design issues.

Use a structure appropriate to the request.

A useful default is:

```markdown
## Summary

Briefly describe the requested change.

## Motivation

Explain why it is useful or what limitation it addresses.

## Proposed approach

Describe the intended behavior or implementation direction.

## Additional context

Include relevant examples, related issues, specification text, compatibility concerns, or alternatives.
```

Use only the sections that add value.

For very small issues, fewer sections are better.

# Feature requests

Describe:

* the capability being requested,
* the use case,
* current limitation,
* desired behavior,
* and, if useful, a possible implementation direction.

Avoid prescribing implementation details unless they matter.

Prefer:

```text
Allow callers to provide a custom allocator.
```

over an unnecessarily detailed implementation design when several valid implementations may exist.

# Performance issues

Include measurable information where available:

* dataset size,
* operation,
* current runtime,
* expected or comparison runtime,
* memory use,
* relevant query or code,
* profiling evidence.

Avoid claims such as "very slow" when measurements exist.

Clearly distinguish:

* measured performance,
* suspected cause,
* proposed optimization.

# Specification or standards issues

When drafting an issue against a specification:

* identify the exact ambiguity, omission, or incompatibility,
* describe the real-world consequence,
* provide a minimal example,
* distinguish normative requirements from implementation behavior,
* avoid implying consensus that does not exist.

When proposing wording, keep the issue focused on the behavior or requirement rather than prematurely treating specific text as final.

# Code and technical details

Use code blocks for:

* minimal reproductions,
* commands,
* stack traces,
* error output,
* SQL,
* configuration,
* source excerpts.

Trim irrelevant output.

For example, prefer:

```text
Error: invalid repetition level 0
```

over a 200-line log containing that one relevant line.

Use exact symbols and identifiers where available.

# Titles

Suggest a concise GitHub issue title.

Bug titles should normally describe the failing behavior.

Good:

```text
Reader rejects empty repeated fields
```

```text
Incorrect screen address when VIC bank 2 is selected
```

```text
LOAD corrupts destination when length is exactly 64 KiB
```

Avoid:

```text
Bug in reader
```

```text
Something wrong with LOAD
```

Feature titles should describe the requested capability:

```text
Add support for custom memory allocators
```

Avoid prefixes such as `[BUG]` or `[FEATURE]` unless the repository convention requires them.

# Evidence and uncertainty

Do not overstate conclusions.

Use definitive language for observed facts:

```text
The function returns `EINVAL`.
```

Use qualified language for inference:

```text
This appears to result from the unsigned comparison in `parse_header()`.
```

Never turn a plausible root cause into a claimed root cause merely to make the issue sound more authoritative.

# Maintain scope

Keep each issue focused on one coherent problem.

If investigation reveals multiple unrelated defects, recommend separate issues.

Do not expand a straightforward bug report into a broad redesign proposal unless the problems are inherently coupled.

# Surgical patch recommendations and review

When proposing or reviewing a patch for an upstream issue or pull request:

* Prefer the smallest evidence-backed change that fixes the reported behavior.
* Match the surrounding code's indentation, brace placement, naming, idioms, and local conventions; do not impose the assistant's preferred style.
* Preserve existing line endings and encodings unless changing them is necessary to fix the defect.
* Preserve existing documentation and code comments unless there is an established factual error, the patch makes an update necessary, or the user explicitly requests a documentation edit.  Personal wording preferences and lack of independent revalidation do not justify rewriting or removing existing explanations or warnings.  When an update is necessary, change only the affected claim and retain still-applicable context.
* Avoid unrelated refactoring, cleanup, renaming, reformatting, dependency upgrades, and opportunistic fixes. Put independently useful changes in separate proposals.
* Introduce new abstractions or broader restructuring only when the narrow repair is insufficient; explain the necessity and seek approval before expanding scope.
* Review the final diff hunk by hunk: every changed line should support the fix or its focused regression coverage. State any necessary style departure or untested configuration explicitly.

These rules govern suggested patches and review; they do not expand this preparation-only skill's authority to edit repositories, commit, push, or submit anything.

# Operator-run command scripts

When handing the user several related terminal commands for Git/GitHub work, prefer a small, task-scoped throwaway script over a multiline block to paste.  Make this the default without waiting for the user to ask.  A simple single command can stay inline; do not build a publishing framework for a one-off handoff.

* Before asking the user to reconstruct an established handoff, inspect prior task scripts, logs, and current project guidance.  Reuse the confirmed owner identity, contributor fork, shell, and accessible-path convention; revalidate only task-specific or changed assumptions.  An unset Git identity in an agent's temporary clone does not mean the owner's identity is unknown.  Keep personal identities and local paths in private project guidance, not this portable skill.
* Write the script to a user-accessible file for the actual shell and platform, then give one exact invocation.  Do not make the user paste a multiline heredoc to create it or require a new checkout-path mapping when an existing accessible workflow can be reused.  An established shared-folder handoff is suitable for a task-scoped script, but is not a substitute for the canonical source checkout or a publishing framework.
* Preserve the reviewed commands, operation order, and safety checks.  Check relevant repository, branch, commit, remote/push destination, staged-file, and source assumptions before mutation.  Packaging commands does not authorize extra changes or publication.  Use an exact branch-specific lease only for an explicitly approved history update, never plain force.
* Fail clearly on unexpected state.  Preserve backups, partial results, and logs; explain when rerunning is unsafe rather than automatically resetting, deleting, or retrying mutations.
* Syntax-check the script and use a suitable linter when available.  Distinguish those checks from actual execution; do not run a mutating script merely to validate it.
* Give the invocation, expected result, log/result path, and next contingent action up front.  Capture useful output without secrets, review the returned evidence promptly, and do not claim unseen execution succeeded.

Keep task-specific scripts and logs outside the proposed public patch unless they are intended deliverables.  "Throwaway" means narrowly scoped, not permission to delete retained evidence.  Script preparation does not expand this skill's no-execution/no-submission boundary.

# Paste-safe Markdown delivery

Do not wrap a complete GitHub issue or pull-request body in an outer fenced code block when the body contains fenced code blocks of its own. Markdown fences do not nest; the result can expose literal backticks, turn most of the body into code, suppress headings, and interfere with links.

When exact copy/paste fidelity matters:

* provide the title separately;
* prefer a body-only `.md` file when the body contains code fences or the chat transport may insert line breaks;
* omit delivery-only labels such as `# Title` and `# Body` from that body-only file;
* provide a short clipboard or file-opening command when the user is working through a terminal; for UTF-8 files in PowerShell, use `Get-Content -Raw -Encoding UTF8` before `Set-Clipboard`;
* ask the user to check the rendered preview, including headings, lists, code blocks, and issue references, before submission.

This delivery rule also applies to pull-request descriptions and other Markdown pasted into GitHub.

# Output

Follow the applicable repository template when available.  For an issue form, give a suggested title and separately pasteable answers in field order.  Flag missing required facts and leave personal attestations to the submitter.  Do not invent answers or claim a box has been checked.

For a new issue without a form, normally provide a suggested title and complete body. For a PR, provide a title and concise purpose/change/testing/limitations body. For a comment, provide only the comment text unless the user requests context or evidence separately. Do not inflate a short confirmation comment into a full bug-report template.

The output should be ready to copy and paste into GitHub.

Keep headings, list items, and code blocks structurally separate as Markdown requires.  Preserve code, URLs, version numbers, and verbatim evidence.

Do not include discussion about how the draft was produced unless the user asks for it.

Do not submit or post any issue, PR, or comment.
