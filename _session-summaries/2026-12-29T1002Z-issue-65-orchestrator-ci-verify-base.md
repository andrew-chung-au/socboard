# Issue #65: CI's weakened-test check compared a later push with only the previous push

**Date:** 2026-12-29T10:02Z (UTC)
**Spec version:** unchanged

Tier: Heavy (from the PM proposal; no tier label). Kiro Web session on `issue-65-ci-verify-base`, base `c044591`.

## What changed

The approved text of 2026-11-11 was partly untrue after #402 and #404: a first push already uses the merge base, because `github.event.before` is 40 zeros there and `verify.sh` treats that as no BASE. The PM re-checked the issue; the human confirmed the new body and approved it again (hash `84dcfa2122ebd6ff55021dd5e2d944f7f2b93232b04ca966c2f749e546521e8b`).

What was still wrong: `.github/workflows/verify.yml` passed `github.event.before` for every push. A later push of a branch compared only its own commits, and a force-push passed a commit the clone does not hold.

- `a68bd95`: `tests/test_verify_workflow_base.py` and the decision record `_docs/decisions/2026-12-29T0000Z-ci-verify-base.md` with its index row.
- `92bfe3f`: the human task file for the three-push check, a runbook bullet, and the #65, #402 and #404 roadmap rows.
- `b26aa8e`: `verify.yml` (protected; the human approved the exact diff). BASE is set for a pull request and for a push to `main`; every other push passes an empty BASE, so `verify.sh` uses the merge base.
- `6dbc6af`: the test evaluator now models GitHub's `false` and null values; step 6 of the task file uses `--allow-empty`; a runbook wording fix.

QA, first launch: FAIL at `b26aa8e` for two Medium findings (an evaluator that hid `BASE="false"`, and a task step that fails as written), https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181359555. QA, re-check: PASS at `6dbc6af`, https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181696125. QA, code review: PASS at `6dbc6af`, https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181796274.

**What I learned:** a model of an external system's rules has to be mutation-tested. The first evaluator treated every falsy value as an empty string, and dropping the final `|| ''` left all tests green.

## Not done

The real-GitHub check: the human pushes one throwaway branch three times and fills in the table of the decision record (`_human-tasks/2026-12-29T0010Z-human-task-065-engineer-ci-verify-base-three-push-check.md`). Until then CI's behaviour on real pushes is read from GitHub's rules and from throwaway repositories, not observed.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: CI job logs and a local reproduction were needed to see which event cases were still wrong.
2. Nearly went wrong: a first draft kept a phrase about the pre-push hook that was untrue, and a branch name with a model-like word; both were removed before posting.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8180247357 and https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181619205

Reflection:
1. Slowed down: `pyyaml` is not installed, so the workflow step is parsed as text; nested `make` pushed the BASE line off line 1.
2. Nearly went wrong: the first evaluator returned an empty string for every falsy result; the mutant run found it. The mutant should have been run before the first QA.

### QA

https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181359555, https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181696125 and https://github.com/andrew-chung-au/socboard/issues/65#issuecomment-8181796274

Reflection:
1. Slowed down: the 9 minute verify run; `gh run view --log` printed nothing, so run logs came from the REST API.
2. Nearly went wrong: running the human task's git commands in a throwaway repository caught step 6; reading the file did not.

## Findings

Recorded in `_docs/records/findings/65.json`: F-65-1 and F-65-6 (hardening), F-65-2 and F-65-5 (wording), F-65-3 and F-65-4 (test-gap).

## Files created or modified

- `.github/workflows/verify.yml` (protected)
- `tests/test_verify_workflow_base.py`
- `_docs/decisions/2026-12-29T0000Z-ci-verify-base.md`, `_docs/index.md`, `_docs/runbooks/kiro-web-to-dev-container-handover.md`, `_docs/planning/roadmap-1-core.md`
- `_human-tasks/2026-12-29T0010Z-human-task-065-engineer-ci-verify-base-three-push-check.md`
- `_docs/records/findings/65.json`
- this summary

## Decisions made by the human

- Confirmed the new body of #65, with the four PM recommendations, and approved it again.
- Approved the exact protected diff of `b26aa8e`.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `6dbc6af` (BASE line `BASE=c044591… (merge base with origin/main)`). CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, mutant copies and throwaway repositories. `make clean-scratch` has not run.
- No repository setting changed.
