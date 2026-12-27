# Issue #401: the observability check failed now and then without saying why

**Date:** 2026-12-27T04:17Z (UTC)
**Spec version:** ab287b0

Tier: Standard (from the PM proposal; no tier label). Claude Code cloud session on `claude/observability-check-1798281706`, base `786df92`. The orchestrator's work moves to Kiro after this issue; "Follow-ups for the next session" is written for that.

## What changed and why

Tempo's search leaves out the leading zeros of a trace id. The proof dropped such an id without saying so, and then failed when the id of the trace it needed started with `0`, about 1 run in 16. A failed run showed only "exit code 1".

- `34d9e59`: `query.py` writes the names of what failed to a file.
- `fd1fca8`: shortened ids are read, unreadable ones fail the proof; `check.sh` runs 13 named parts and reports each failed part and its reason as an annotation and in a table; `drift.sh` gives its result.
- `e3d7da3`: `_docs/reference/operations.md` says where to read the reason.
- `86ceaf9`, `304fdc9`: comments. `5294039`: a test's stand-in ends by itself.
- `415bdd1`: corrects a timing fault of `fd1fca8` that showed only on a busy machine.
- CI at `415bdd1`: green, `socboard observability` included (run 52040637428).
- Red on purpose on `claude/401-red-run` (345a03d): the annotations API returned `drift check: the patch does not apply` (run 52040673417).
- QA: PASS at `415bdd1`, https://github.com/andrew-chung-au/socboard/issues/401#issuecomment-8111654019.

It is not proven that each of the four failed runs in the issue had this cause. If a later run is red, it names its part.

**What I learned:** a failure that comes and goes had a written reason in an earlier findings file (F-293-9), where it was put down to timing.

## Reflection

### PM

Not posted on the issue; returned to the orchestrator.

Reflection:
1. What slowed me down: the failed step exposes only "exit code 1", so I had to narrow the part from archive sizes and step times. The reason of an earlier failure was already in `_docs/records/findings/293.json` (F-293-9), and I found it late.
2. What nearly went wrong: I first suspected load and timing, as F-293-9 did. A longer deadline would have looked reasonable and changed nothing, because the shortened id can never match.
3. Proposed change: in `_docs/agent-kit/team/pm.md`, add "for a failure that comes and goes, search `_docs/records/findings/` for the script's name first". Expected effect: earlier evidence is found at the start. Measure: whether the grooming comment of the next such issue cites a finding or says there is none.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/401#issuecomment-8107394027

Reflection:
1. Slowed down: `make verify` takes 7 minutes and always ends in FAIL here because of the 208 known failures in `tests/test_deploy_script.py`. I ran it four times, and the result says nothing until the failures are compared by hand.
2. Nearly went wrong: I committed `check.sh` after its tests had passed on a quiet machine. With every core busy, 1 to 7 of 41 tests failed, because a timer stopped right after its start removed the stack in the middle of the run. A deliberate break also left a process of mine running, which I found only when I looked for one.
3. Proposed change: in `_docs/agent-kit/team/software-engineer.md`, ask for a repeated run under load before the first commit of a script that starts background jobs or uses signals. Effect: such faults are found before the commit. Measure: correcting commits after the first one in issues of this kind.

### QA

https://github.com/andrew-chung-au/socboard/issues/401#issuecomment-8111656709

Reflection:
1. Slowed down: `make verify` took more than 9 minutes and ended in FAIL for the 208 known failures in `tests/test_deploy_script.py`. To use the result I had to look for other failing files by hand and run that file on the base as well.
2. Nearly went wrong: my first check of the plain output reported a fault that I took for a mistake in my own script. A second look showed a real, small one: the reason line is joined to output that has no line end.
3. Proposed change: in `_docs/agent-kit/team/qa-engineer.md`, ask QA to list the files left in the temporary folder, and the processes left, after each stopped or interrupted run of a script under check. Effect: leftovers such as the copy that stays after the time limit are found in the first check. Measure: leftovers found by QA compared with those found after the merge, in issues that change such scripts.

## Launch usage

Copied from the notifications. The figures may include pauses.

- PM, grooming: 29418720 ms, 118 tool uses
- Engineer: unknown until a usage limit stopped it, then 900424 ms, 28 tool uses
- QA: 7271018 ms, 88 tool uses

## Files created or modified

- `observability/ci/check.sh`, `observability/ci/query.py`, `observability/ci/reason.py`, `observability/drill/drift.sh`, `scripts/observability_check.py`
- `tests/test_observability_check.py`, `tests/test_observability_check_script.py`, `tests/test_observability_query.py`
- `_docs/reference/operations.md`
- `_docs/records/findings/401.json`
- this summary

## Decisions made by the human

- Asked for #401 and #402 to be filed.
- Approved the groomed text of #401 by the `approved` label, with the run that is red on purpose.
- Approved the push of `claude/observability-check-1798281706` and of `claude/401-red-run`.
- The work moves to Kiro after this issue.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed in CI on `415bdd1` (run 52040637420). In this session it fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after QA.

## Proposed AGENTS.md changes

none

## Temporary changes

- `claude/401-red-run` is on GitHub only to show the red run. It is never merged; the human deletes it.
- `.scratch/` of the cloud session holds scripts, logs and drafts of #393, #394, #103 and #401. It is not in git and ends with the session. What the next session needs is in the issue comments and in `_session-summaries/`.
- No process left running by an agent; no system or repository setting changed by an agent.

## Interruptions

- A usage limit stopped the Engineer once. It continued in the same launch.

## Unrelated problems noticed but not fixed

- F-401-1: The drift check leaves its copy of the checkout behind when the time limit stops it.
- F-401-2: Outside GitHub Actions, a reason can be printed on the same line as earlier output.
- F-401-3: Four breaks of `check.sh` are not noticed by its tests.
- F-401-4: The header of `check.sh` does not list the exit codes after a signal.
- F-401-5: The proof's own table can show the short code of the app's answer.

## Follow-ups for the next session

- #401: after the human merges, post the Close comment with `QA PASS commit: 415bdd1`, then `make issue-close N=401`. Check the runs on `main`.
- #393 stays open until the human has looked at the published site (steps 5 and 6 of its task file). Step 7 passed: https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8067092953. Record all three results in the task file, then close with `QA PASS commit: 25e8989` and `Merge commit: 1ab7c49`.
- #402 is filed and not groomed. It should agree with #65, which is approved.
- #348 also changes `check.sh`; its checks become named parts.
- A sweep is due: 57 issues closed since 2026-11-14.
- Waiting for the human's decision: closing #300 and #301 as not planned; F-391-2 and F-391-3 for #253; an issue for F-392-1 and F-392-2; an issue for F-393-1 and F-393-2.
- #207, #237 and #240 are old. Their text needs a check against the code before anyone builds them.
