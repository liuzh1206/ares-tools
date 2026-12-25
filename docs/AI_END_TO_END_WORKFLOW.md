# ares-tools development workflow for AI agents

Read [AGENTS.md](../AGENTS.md) first. Use [DEVELOPMENT.md](../DEVELOPMENT.md) for the toolchain,
module boundaries and checks. Use the [design](architecture/ARES_TOOLS_DESIGN.md) for behavior
and the [design open questions](open-questions/DESIGN_OPEN_QUESTIONS.md) for items that must be
frozen before implementation.

Follow the [coding standards](guides/CODING_STANDARDS.md) and
[project standards](guides/PROJECT_STANDARDS.md) for code, public interfaces, data formats and
release changes. Use the [software architecture](architecture/SOFTWARE_ARCHITECTURE.md) for
module boundaries and the ARES uppercase/lowercase input and enum rules, and the
[source architecture](architecture/SOURCE_ARCHITECTURE.md) for where new source code belongs.

The mandatory protocol applies to a new capability, parser/schema change, configuration
behavior or CLI-surface change. A documentation-only or typo fix may be a single commit without
the task trio. Confirmed behavior belongs in the design; chat approval alone does not change it.

| Request | Start here | Boundary |
| --- | --- | --- |
| Discuss or review | Read the relevant design sections, code and evidence | Keep the review read-only until the user asks for changes |
| Start a feature or behavior change | [A. Start a task](#a-start-a-task) | Isolate the branch and commit R0 task documents before production changes |
| Continue an existing task | [D. Resume or revise a plan](#d-resume-or-revise-a-plan) | Locate the actual branch and first unfinished stage |
| Finish or integrate | [Verification](#verification) | Check the exact candidate; push only on explicit request |
| Review a reusable choice or diagnosis | [Durable records](#durable-records) | Search before writing. Skip unchanged information |
| **Bootstrap** | [Bootstrap](#bootstrap) | Explicit user request only. Report in chat and stop |
| **Handoff** | [Handoff](#handoff) | Explicit user request only. Write local notes only |

## Mandatory task protocol

### A. Start a task

1. Read this workflow, the relevant design sections, the software/source architecture and the
   open questions they reference. Identify deliverables, explicit exclusions, module owners and
   acceptance rows.
2. Run `git status --short --branch` and `git log -1 --oneline`. Identify who owns existing
   changes. Preserve staged, unstaged and untracked work; do not carry unrelated changes into
   the task.
3. Create an isolated branch from `main` (or the base the user specified):

   ```bash
   git switch main
   git switch -c feat/<task>
   ```

   Use `fix/<task>` or `docs/<task>` when that matches the work. Keep development off `main`.
4. Read the relevant design, production code and tests. Before implementing an ARES format or
   file-name assumption, verify it against a real ARES run or the ARES input/output format. For k-point
   auto paths, verify the ASE `Cell.bandpath`/`pbc` API actually used.
5. Create the three R0 task documents in step B and commit them before production changes.

### B. Establish R0

Use one task ID `<TASK>` in the form `Txx-NAME` (for example `T04-INSPECT` or
`T10-CONFIG_DERIVE`) and create one set of three records:

| Record | File | Required contents |
| --- | --- | --- |
| Implementation status | `docs/implementation-notes/<TASK>_STATUS.md` | At the top: task branch, base branch and commit, source design section, current stage and first unfinished stage. Then scope, exclusions, dependencies, actual gaps, chosen conventions, limitations and next recovery action. Maintain an `R0 -> R1 -> ... -> Rn` table with deliverables, prerequisites and exit criteria; keep at most one stage in progress. |
| Testing matrix | `docs/testing/<TASK>_TESTING.md` | Map each acceptance row to a reproducible check: stable ID, case and input, reference or expected result, tolerance or limit, command and artifact, and status. Record baseline failures and untested paths separately. |
| Open questions | `docs/open-questions/<TASK>_OPEN_QUESTIONS.md` | Give each issue a stable ID (`OQ-<n>`). Record the question, alternatives, effects, status (open, decided or deferred), latest stage for resolution, decision and reasoning, and modules affected. State explicitly when no issue blocks progress. |

Write task documents in Chinese unless the user requests another language. Keep this workflow,
`AGENTS.md` and `DEVELOPMENT.md` in English. Preserve symbols, file names, paths, commands,
units, fixture identities and hashes. Do not copy large logs into task records; point to the
artifact and its provenance.

Git subjects are English unless the user directs otherwise. Use `type(scope): description`
with an imperative description, e.g. `docs(inspect): record R0 baseline and open questions`.
A body cannot repair a bad subject.

### C. Deliver each R stage

Before writing code for the next stage, answer these questions:

1. Which acceptance row or missing requirement will this stage close?
2. Is the existing evidence sufficient to move past this risk?
3. Does the plan add a public API or dependency solely for testing?
4. Does it cross an unfinished design decision or preempt a later requirement?
5. Does it preserve optional-dependency behavior and existing user-visible contracts?

Revise an unsupported, redundant or out-of-scope plan before proceeding. Keep test design and
implementation together; test-first work is welcome. Protect the design from test-only
concessions. Stop collecting similar proofs once the acceptance question is answered.

For each stage:

1. Implement the stage deliverable in the owning module; keep the CLI thin.
2. Add or update tests and the fixture evidence the acceptance row requires.
3. Run targeted tests, then the normal checks in [Verification](#verification).
4. Update the three task documents, the design and open questions when behavior changes, and
   the [documentation index](README.md) current-entry section when the task starts or closes.
5. Review whether a durable local entry in [DECISIONS.md/PITFALLS.md](#durable-records) is
   warranted. Zero changes is a valid outcome.
6. Commit one recoverable stage. Avoid one final commit for a multi-stage task and avoid
   fragmenting a stage into proof-only commits. Report the result and next stage, then normally
   continue without another prompt. Push only on explicit request.

### D. Resume or revise a plan

For a normal continuation, read `AGENTS.md`, this workflow, the design, the task's three
documents and its open questions. Then check `git status --short --branch`, staged and unstaged
diffs, relevant untracked files and recent commits on the task branch. Trace the current code
and tests. Resume at the first unfinished stage.

When assumptions fail, a dependency changes or the plan changes, first update the stage table,
chosen convention, restart point, acceptance mapping and the open-question decision. Preserve
original criteria and record any authorized change. Do not reconstruct state from chat
approvals or repeat completed stages by default.

Ordinary resumption does not trigger the [local context](#local-context) commands. An explicit
Bootstrap ends with a report.

### E. Report and close

Report the files or modules changed, capability delivered, checks run and omitted with reasons,
commit hash and subject, remaining risks and the next action. Give a rough percentage based on
requirements and acceptance gates, not file or commit counts.

At final review, audit every acceptance row against actual symbols, CLI behavior, tests and
documents. Correct stale file names, signatures and line references. Claim completion only
when all acceptance rows have evidence, required checks pass, code and documents agree, and the
worktree is clean.

## Evidence and testing rules

1. Derive ARES report fields, artifact names, units and format versions from a real ARES output
   or the ARES input/output format. Record the source and fixture provenance. Ignore
   unknown optional report fields, but fail on missing required fields or unsupported format
   versions. Never parse `.log` for scientific data.
2. Keep golden fixtures small and real under `tests/fixtures/`. Do not commit restricted VASP
   data, wavefunctions, PAO data or oversized binaries. A hand-written fixture is acceptable
   only for a declared unit-level edge case, not as evidence for an ARES format.
3. Preserve the CLI contract: strict non-interactive behavior with subcommands, no stdin wait
   outside a TTY, data on stdout, diagnostics on stderr, clean `--output -`, stable `--json`, and
   exit codes `0`, `2`–`6` as defined by the design. Test argument errors and missing artifacts,
   not only the success path.
4. `config derive` defaults to copying the source document. Test explicit overrides for
   self-contained target tasks (structure, pseudopotential mapping, XC, spin, cutoffs and FFT
   grid) and field-by-field source-state preservation plus SCF-source checks for fixed-potential
   targets. Test `config apply` backups, atomic replacement, refusal without `--replace`,
   `--dry-run` and the declared comment/section scope.
5. Test k-point modes for valid TOML, weights, shifts, reduced `KGEN`/`KSHIFT` and path
   segmentation. Test ASE 1D/2D/3D automatic paths with explicit `--pbc`; selected-segment and
   discontinuous-path warnings must be visible and must not be silently joined. Do not expect
   optional-dependency exit codes for ASE or matplotlib.
6. Run the complete test suite; ASE, matplotlib and their transitive dependencies are base
   runtime dependencies. Never import `spglib` directly. Do not skip plotting or k-point tests
   for missing extras.
7. Verify packaging with an editable install and, for packaging or release changes, a clean
   wheel install of the base package.
8. Do not weaken assertions, delete needed tests or mark a required gate passed without running
   it. Distinguish passed, failed, skipped, pending and blocked coverage. Tests must not require
   network access, an ARES executable or a DFT run.
9. Generated ARES TOML must use uppercase block/key names and numeric enum codes. Reading also
   accepts canonical lowercase names and ARES enum words as well as numeric codes; booleans
   accept `true`/`false` or `1`/`0`; tests must cover both names, enum words, numeric codes,
   conflict rejection and uppercase numeric output.
10. For interactive-menu changes, verify the stateful-form contract: persistent
   `Current settings`, editable fields, retained drafts on failure, return to the same form,
   exit only on success, and equivalent CLI argv. Cover a failure/retry path, not only the
   success path. New menu operations with settings must follow this pattern; do not add one-shot
   prompt sequences that lose values.

## Verification

### Normal checks

```bash
python -m pytest
ruff check .
ruff format --check .
```

For CLI changes also run `arestools --version` and each affected subcommand. See
[DEVELOPMENT.md](../DEVELOPMENT.md#verification) for packaging checks.

### Pre-commit sequence

Use this order when closing a stage:

1. Check the change scope and modes with `git status --short` and `git diff --summary`. Keep
   ordinary files at `0644` and directly executable scripts at `0755`; avoid unrelated permission
   changes.
2. Format the changed code with `ruff format .` (or the affected files), then run `ruff check .`,
   `ruff format --check .` and the targeted tests. Then run the full `python -m pytest`.
3. For documentation-only changes, verify affected links, commands and evidence and report which
   code tests were omitted and why.
4. Sync the implementation status, testing matrix and open questions. Confirm expected files,
   test outcomes and remaining gaps.
5. Inspect `git diff --cached` and the staged subject under the language rules. Use `git commit`
   for the intended changes only. Then report under section E.

### Integration

Keep the task branch through acceptance. Integrate on `main` only after acceptance checks pass,
preferring a fast-forward merge without a merge commit:

```bash
git switch main
git merge --ff-only feat/<task>
```

Rerun the checks that the changed scope requires on the final candidate. Push only when the
user explicitly requests it.

## Local context

Keep one shared local set under `arestools-local-notes/context/` beside the repository root,
ignored by Git. The design and the three tracked task documents remain authoritative for scope,
progress and evidence. Local records only help the next conversation find that work; they never
replace a task document or grant authority to merge, push or change acceptance criteria.

| File | Contents | Who initiates a write |
| --- | --- | --- |
| `LATEST.md` | One current snapshot of work to resume | The user, through Handoff or an explicit request to update this file |
| `DECISIONS.md` | Durable choices and reasons, indexed by `D-001` style IDs | The agent, when a material decision qualifies |
| `PITFALLS.md` | Reusable diagnoses and preventions, indexed by `P-001` style IDs | The agent, when a material finding qualifies |

Write notes in Chinese by default. Keep host paths and local environment details out of tracked
documents. Never store credentials, secret values or restricted source material.

**Bootstrap and Handoff are requests from the user.** Mentioning their names does not invoke
them. A new conversation, context compression, stage closure or task change never triggers
either operation. There is no background refresh of `LATEST.md`.

### Durable records

Review new information once at the end of an R stage. Save a decision when it sets a reusable
constraint or resolves a material tradeoff; save a pitfall when a reproducible symptom has a
useful diagnostic, prevention or regression check. Leave routine compiler errors, one-off input
mistakes, refactors and raw timings in the task records. If the review adds nothing of lasting
value, leave both files untouched.

Search both files first by ID, module, symbol, synonym and symptom. For the same decision or
underlying issue, keep the ID and improve the existing entry. A reversed decision keeps the old
rationale, is marked superseded and links to a new ID. A fixed pitfall keeps its ID and gains the
regression check. Use the next available number for a distinct item; never recycle IDs. Use one
writer at a time, reread the targets before writing, and report concurrent edits that cannot be
reconciled safely.

### Bootstrap

On an explicit Bootstrap request, recover the task read-only:

1. Read `LATEST.md` if it exists, including its timestamp, goal, acceptance criteria, constraints,
   unresolved items, branch, working files and next action. If it is missing, use the read-only
   checks in [section D](#d-resume-or-revise-a-plan) and report what can be recovered. Do not
   invent historical agreement or create a snapshot.
2. Resolve referenced decision and pitfall IDs and read the relevant entries. Flag missing files
   and broken references.
3. Compare the recorded task branch, base, HEAD, staged and unstaged changes and relevant
   untracked files with the actual worktree using read-only commands. Identify missing edits and
   newer verifiable progress.
4. Trace the entry point to implementation and tests. Distinguish design intent, current
   behavior and tested scope; give both sources and the impact when they conflict.
5. Report the goal, verified progress, evidence, discrepancies, unknowns, next executable
   action and how to judge its result. Separate facts verified now, historical reports and
   inference. Never claim an unrun test passed.

Stop after the chat report. Do not write files, switch branches, run tests, commit or invoke
Handoff.

### Handoff

On an explicit Handoff request, save the current task for another conversation:

1. Apply the durable-record rules first. On first use, title-only decision and pitfall files
   suffice.
2. Prepare one snapshot with: timestamp and time zone, repository and active branch/base/HEAD,
   working-tree edits; goal, stage, acceptance criteria, explicit user requests, exclusions,
   constraints and unresolved decisions; verified evidence and commands by revision, separate
   from unverified work, failures, unknowns and hypotheses; next executable action, expected
   outcome and decision threshold; recent work items, decisions and failed attempts.
3. Check that IDs resolve, referenced paths exist or gaps are flagged, test results match the
   correct revision and the next step is actionable. Recheck the worktree immediately before
   saving. Preserve other writers' changes and report conflicts.
4. Report the files updated, material changes, unverified items and missing evidence.

Limit writes to the authorized local context files. Do not edit code or tracked task records,
stage changes, commit, create a branch or produce a per-handoff copy. A Handoff does not end
the conversation or start the next task.

## Design changes

When an implementation task discovers a design gap, a confirmed ARES fact or a changed
acceptance criterion:

1. Update the relevant section of
   [docs/architecture/ARES_TOOLS_DESIGN.md](architecture/ARES_TOOLS_DESIGN.md) or record the
   decision in the task open questions when the design does not need a prose change.
2. Update [DESIGN_OPEN_QUESTIONS.md](open-questions/DESIGN_OPEN_QUESTIONS.md) or the task open
   questions with the decision and reasoning.
3. Keep the accepted criteria and note any authorized change; do not silently weaken them.
4. Update tests and the [documentation index](README.md) when the change affects entry points or
   coverage.
