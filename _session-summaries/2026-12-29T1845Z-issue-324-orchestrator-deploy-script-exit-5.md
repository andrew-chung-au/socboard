# Issue #324: the deploy script printed nothing on exit 5

**Date:** 2026-12-29T18:45Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-218-324-review`, base `52bfeb6`. No new code: the change was merged on 2026-11-16.

## What happened

The script printed nothing useful on exit 5. The change (commit `70b77ae`, pull request 327) was built and merged by an earlier session. The issue carried `approved`, no recorded hash and no QA verdict, so it stayed open.

- The human confirmed that the body as it stood was the approved text. The PM recorded its hash `c6d53f777ef326af05c84488e5d4e204b0c77545bd9784189d1e7a909aa901a8`, https://github.com/andrew-chung-au/socboard/issues/324#issuecomment-8195812095.
- QA checked `main` at `52bfeb6` against the five Proposal items and the Tests paragraph: PASS, https://github.com/andrew-chung-au/socboard/issues/324#issuecomment-8196104186. `make test-one FILE=tests/test_deploy_script.py` gave 289 passed. The tests caught 10 of 12 mutants.
- The review of #218 and #160 is in `_docs/records/2026-12-29T1845Z-backlog-review-218-324.md`.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: nothing in the issue says it was built; the build was found through `git log` on the script's path.
2. Nearly went wrong: Standard has no label, so the proposal takes effect only through the hash plus the `Proposed tier:` line; since the work is merged it is a record only.

### QA

https://github.com/andrew-chung-au/socboard/issues/324#issuecomment-8196104186

Reflection:
1. Slowed down: the first mutation run failed on every mutant, including an unchanged control, because the copied test file resolved its repository root from `.scratch/`.
2. Nearly went wrong: the two test-gap findings came from mutants that passed all 289 tests, not from reading the tests.

### Engineer

unknown (role not asked; no Engineer launch for this issue, the build predates this session)

## Findings

Recorded in `_docs/records/findings/324.json`: F-324-1 and F-324-2 (test-gap), F-324-3 (hardening), F-324-4 (wording), F-324-5 (docs).

## Files created or modified

- `_docs/records/2026-12-29T1845Z-backlog-review-218-324.md`, `_docs/index.md`
- `_docs/records/findings/324.json`
- this summary

## Decisions made by the human

- Confirmed #324's body as it stood and accepted QA of the merged work.
- Approved closing #218 as not planned (guards Terraform that is not applied).
- Accepted the PM's five recommendations for #160.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** no change to code in this session. `make test-one FILE=tests/test_deploy_script.py` passed (289) in QA's run on `main` at `52bfeb6`.
- **Assert clean:** `make assert-clean` passed after the QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, probes and mutant copies. `make clean-scratch` has not run.
- No repository setting changed.
