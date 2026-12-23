# Issue #391: Deploy to dev: skip cleanly when no dev server exists

**Date:** 2026-12-23T13:10Z (UTC)
**Spec version:** 66ffb03

Tier: Standard (from the PM proposal; no tier label). Claude Code cloud session on `claude/dev-deploy-switch-179797391812811`, base `825383f`.

## What changed and why

- The dev server was removed on 2026-12-03, but each push to `main` that published an image still started a deploy to dev, and it failed (runs 47069714566 and 51154532669).
- `0bca209`: the `find` command of `scripts/ci_deploy.py` reads the repository variable `DEV_DEPLOYS`. Only `on` deploys. Not set, empty or `off` skips the deploy with a fixed reason in the log and the run's summary. Any other value fails the run.
- `a333bfb`: the runbook, `operations.md` and the deploy-to-dev decision record describe the switch.
- `ecbee23`: the workflow passes the variable to the `find` step. The `deploy` job has no changed line.
- QA: PASS at `ecbee23`, https://github.com/andrew-chung-au/socboard/issues/391#issuecomment-7992478263. Section E (a real skipped run) can only be checked after the merge.

**What I learned:** GitHub's workflow expressions ignore case when they compare strings, so the script compares the switch, not an `if:`.

## Reflection

### Engineer

https://github.com/andrew-chung-au/socboard/issues/391#issuecomment-7987801441

Reflection:
1. Slowed down: the 208 known failures in `tests/test_deploy_script.py` filled verify's output and its end was cut, so I read the failure list from pytest's cache and ran the contract, lint and whitespace checks again by hand.
2. Nearly went wrong: my first text for runbook Step 1.2 said a missing `DEV_DEPLOYS` line means the variable was set on an Environment, which is only one possible cause. I corrected it before the commit; no test would have caught it.
3. Proposed change: `_docs/agent-kit/scripts/verify.sh` also saves its full output to `.scratch/verify.log` and ends with one PASS or FAIL line per gate. Expected effect: one run is enough evidence even when many tests fail. Measure: how many gates are run again separately per issue (three here).

### QA

https://github.com/andrew-chung-au/socboard/issues/391#issuecomment-7992479743

Reflection:
1. Slowed down: the local `make verify` cannot pass in a cloud session. Its log has 208 failures and errors, all in `tests/test_deploy_script.py`, and I needed a script to show that none came from another file.
2. Nearly went wrong: the container restarted during the check and the notice said my verify run had ended. The log in `.scratch/` was complete, so nothing was rerun; without the file it would have cost another run.
3. Proposed change: in `_docs/agent-kit/scripts/verify.sh`, print the number of failed and errored tests per file before the result. Expected effect: the cloud-session rule can be checked from the verify output alone. Measure: whether the next cloud QA needs its own script or search to count failures by file.

### PM

unknown (role not asked)

## Launch usage

- PM, grooming: unknown (the notification gave no figures)
- Engineer, build: 677702 ms, 56 tool uses; after its final comments (may include the build): 45310069 ms, 71 tool uses, with a long wait for the human in between
- QA: unknown (the container restarted before the notification arrived)

## Files created or modified

- `scripts/ci_deploy.py`, `tests/test_ci_deploy.py`, `tests/test_deploy_dev_workflow.py`
- `.github/workflows/deploy-dev.yml` (protected; the human approved the exact diff)
- `_docs/runbooks/deploy-and-teardown.md`, `_docs/reference/operations.md`, `_docs/decisions/2026-11-15T2100Z-deploy-dev-from-ci.md`
- `_docs/records/findings/391.json`
- this summary

## Decisions made by the human

- Approved the groomed text of #391 with the `approved` label.
- Approved the exact diff of `.github/workflows/deploy-dev.yml` (five added lines) and the push of the branch.

## Mismatches with the spec or design docs

- Decision 1 of the deploy-to-dev record said every published push deploys. One line, marked as added, now says it applies only while the switch is on.

## Commands to validate

- **Verify:** `make verify` passed in CI on `ecbee23` (run 51289082905). In this session it fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after QA.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds QA's scripts and logs and the issue drafts of this session. `make clean-scratch` runs when the issue is closed.
- No process left running; no system or repository setting changed.

## Interruptions

- The session's worker or container restarted several times during the push, the Engineer's comments and QA. Each time the state was read from git and GitHub before going on; nothing was lost or posted twice.

## Unrelated problems noticed but not fixed

- F-391-1: The workflow rules do not catch a job that dumps every variable with `toJSON(vars)`.
- F-391-2: No runbook step sets or checks `DEPLOY_URL` for a rebuilt server.
- F-391-3: Runbook Step 9.0.1 lists too few runs to be sure that no deploy is still going.
- F-391-4: The README says a green `main` is always deployed to dev.
- F-391-5: GitHub's job log probably shows a refused switch value.
- F-391-6: `operations.md` says the runbook's server steps are not yet run.
- F-391-7: The Terraform plan workflow probably fails now that the role it assumes is gone.

## Follow-ups for the next session

- After the human merges: check section E (no `socboard deploy dev` run for the merge commit fails, and the run that found an image skipped its `deploy` job), put the run link in the Close comment with `QA PASS commit: ecbee23`, then `make issue-close N=391` and `make clean-scratch`.
- F-391-4 and F-391-6 fit the docs issue #392.
- #390 is groomed and waits for the `approved` label. #392, #393 and #394 are filed and not groomed.
- A sweep is due.
