# Issue #394: Lead reassignment with the real backend

**Date:** 2026-12-25T11:25Z (UTC)
**Spec version:** a9dbabf

Tier: Heavy (from the PM proposal; no tier label). Claude Code cloud session on `claude/lead-reassign-1798126011`, base `1ab7c49`.

## What changed and why

The contract, the client and the case page had a reassignment, but the backend had no route, so the control was hidden with the mock off.

- `87f49bd`: `POST /api/cases/{id}/reassign`, the contract and their tests. The route locks the case's row, checks, and writes the new owner and one audit entry together.
- `4f0cfe0`: the control with the real backend, offering Analysts only, and the mock with the same rules.
- `7e76db3`: a journey and a browser test.
- `404b747`: documents and the decision record.
- `0b450a1`: keeps the on-call drill's patch applying to `cases.py`.
- `bc7d04e`, `33f801e`: the demo shows the control; the browser test's counts in `AGENTS.md`.
- QA, criteria: PASS at `33f801e`, https://github.com/andrew-chung-au/socboard/issues/394#issuecomment-8062885456. QA, code review: PASS at `33f801e`, https://github.com/andrew-chung-au/socboard/issues/394#issuecomment-8064530863.

**What I learned:** a change to `socboard/cases.py` also has to keep the drill's patch applying, and starts the observability run. Neither was in the issue.

## Reflection

### Engineer

https://github.com/andrew-chung-au/socboard/issues/394#issuecomment-8049340361

Reflection:
1. Slowed down: `make verify` ran twice. The first run, on 404b747, found that my reflowed import in `socboard/cases.py` stopped `observability/drill/defect.patch` from applying, which cost a fifth commit (0b450a1).
2. Nearly went wrong: I had committed all four parts before running the full tests, so 87f49bd to 404b747 each fail `test_defect_patch_applies_to_the_current_files`. The 208 `tests/test_deploy_script.py` results in the same run could have hidden that one failure.
3. Proposed change: in `_docs/agent-kit/team/software-engineer.md`, under Commits, add "Run `make test` before the first commit that changes application code, and compare the failures with the base commit's." Expected effect: a break in a file outside the issue is found before it is committed. Measure: the number of commits per issue that only repair an earlier commit of the same issue.

### QA, first launch

https://github.com/andrew-chung-au/socboard/issues/394#issuecomment-8062887296

Reflection:
1. Slowed down: the first start of this check was interrupted and left no file in `.scratch/`, so nothing could be kept and all of it was done again.
2. Nearly went wrong: my own check expected 401 for every request without a token and reported 6 failures. They were bodies that are not JSON, which `openapi.yaml` already describes as 422. Without reading that section I would have reported a failure that is not one.
3. Proposed change: in `_docs/agent-kit/team/qa-engineer.md`, add "Write each finished criterion and its evidence to `.scratch/qa-<issue>-progress.md` as you go." Expected effect: an interrupted check continues instead of starting again. Measure: the number of criteria checked twice after an interruption.

### QA, second launch

https://github.com/andrew-chung-au/socboard/issues/394#issuecomment-8064532980

Reflection:
1. Little slowed me down. The longest step was six runs of `tests/test_reassign_concurrency.py`, 37 to 45 seconds each, to see whether the two tests that need both orders depend on machine load; none failed.
2. I wrote `.scratch/qa2-394-progress.md` once, at the end, although the launch asked for each item as it was finished, so an interruption would have lost the notes. No command was blocked.
3. Proposed change: `_docs/agent-kit/team/qa-engineer.md`, Code review: say whether a preference with no concrete failing case fails the Heavy second launch. Expected effect: the same finding gets the same verdict from any launch. Measure: count second launches whose verdict is later questioned over a preference.

### PM

unknown (role not asked)

## Launch usage

Copied from the notifications. A resumed launch's figure may include its earlier rounds.

- PM, grooming: 472808 ms, 42 tool uses
- Engineer: build 28187064 ms, 213 tool uses; final comments 123763 ms, 16; the observability investigation unknown (stopped once by a usage limit)
- QA, first launch: unknown until a usage limit stopped it, then 996849 ms, 80 tool uses
- QA, second launch: 4921163 ms, 57 tool uses (includes a pause of the session)

## Files created or modified

- `socboard/cases.py`, `socboard/errors.py`, `socboard/schemas.py`, `openapi.yaml`
- `frontend/src/routes/cases.$id.tsx`, `frontend/src/services/config.ts`, `frontend/src/services/mockService.ts` and three test files
- `tests/test_reassign_api.py`, `tests/test_reassign_concurrency.py`, `tests/test_contract_operations.py`, `tests/test_journeys.py`, `e2e/tests/journey.spec.ts`
- `README.md`, `frontend/README.md`, `_docs/reference/development.md`, `_docs/reference/operations.md`, `_docs/index.md`, `_docs/decisions/2026-12-24T1545Z-lead-reassignment.md`
- `Makefile`, `AGENTS.md` (protected; the human approved the exact diffs)
- `_docs/records/findings/394.json`
- the task file of #393, with the results so far
- this summary

## Decisions made by the human

- When two Leads reassign the same case at once, the later one wins.
- Approved the groomed text of #394, with its decision record, by the `approved` label.
- Approved the exact diffs of `Makefile` and `AGENTS.md`, and the push of the branch.
- #393: put the check of the published site off, to be done later (https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8037984689).

## Mismatches with the spec or design docs

- none left: Section 6 of the spec listed Lead reassignment as work to come, and the human approved the PM's wording, which is added on this branch after QA (`_docs/specs.md`, protected).

## Commands to validate

- **Verify:** `make verify` passed in CI on `33f801e` (run 51685063315). In this session it fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none (the one in this issue is committed)

## Temporary changes

- `.scratch/` holds the PM's, Engineer's and QA's scripts and logs, and those of #393. `make clean-scratch` runs when both issues are closed.
- No process left running; no system or repository setting changed by an agent.

## Interruptions

- Usage limits stopped the Engineer and the first QA launch once each. Both continued in the same launch.
- `socboard observability` failed once on `33f801e`. The cause was looked for and not found, and the one re-run passed (F-394-1).

## Unrelated problems noticed but not fixed

- F-394-1: The observability run fails at times, also on `main`, and nobody knows why.
- F-394-2: A body that is not JSON gets 422 before the token check, as the contract says and the issue's table does not.
- F-394-3: `reassignCase` has no `validation_error` example in the contract.
- F-394-4: The groomed text for #112 does not cover the new route.
- F-394-5: The header of `tests/test_journeys.py` does not name the new journey.
- F-394-6: A comment in `socboard/cases.py` points to "the import above" loosely.
- F-394-7: Type errors in three frontend test files; no gate runs the type check.

## Follow-ups for the next session

- After the human merges: post the Close comment with `QA PASS commit: 33f801e`, then `make issue-close N=394`.
- #393 stays open until the `socboard demo` run of this pull request has both jobs skipped (orchestrator) and the published site has been looked at (human, steps 5 and 6 of its task file).
- F-394-1 needs an issue of its own: a check that fails now and then hides a real failure.
- Still undecided by the human: closing #300 and #301 as not planned, adding F-391-2 and F-391-3 to #253, and an issue for F-392-1 and F-392-2.
- A sweep is due.
