# Issue #321: the fetched compose files were root 0600, so db-init could not read them

**Date:** 2026-12-30T08:25Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-330-batch-review`, base `3f6b8f7`. No new code: the change was merged earlier.

## What happened

The deploy script fetched the compose files as root with mode 0600, so db-init (uid 10001) could not read them. The change (commit `4d8d887`, pull request 322) sets the directory to 755 and the files to 644 and exits 4 if the mode change fails. The issue stayed open with no recorded hash, no `approved` and no QA verdict.

- The human confirmed the body as it stood. The PM recorded its hash `43d61f6ea3ade31c2acafcf1a32125a9e147f63c36c8424912d1be37e3c634b6`, https://github.com/andrew-chung-au/socboard/issues/321#issuecomment-8214836721. The human added `approved`.
- QA checked `main` at `3f6b8f7`: PASS, https://github.com/andrew-chung-au/socboard/issues/321#issuecomment-8216013924. `make test-one FILE=tests/test_deploy_script.py` gave 289 passed. The tests caught 16 of 19 mutants; the three that survived widen files that must stay narrow.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the paths came from the commit stat, not from rereading the body.
2. Nearly went wrong: the tier reason assumed a deploy script is outside `LIGHT_ALLOWED` and was not checked against `scripts/check-tier.sh`.

### QA

https://github.com/andrew-chung-au/socboard/issues/321#issuecomment-8216013924

Reflection:
1. Slowed down: nothing significant; the PM's line numbers saved time and were still checked against `main`.
2. Nearly went wrong: the mutation script showed that the tests guard the files that get widened but not the files that must stay narrow.

### Engineer

unknown (role not asked; no Engineer launch for this issue, the build predates this session)

## Findings

Recorded in `_docs/records/findings/321.json`: F-321-1 (test-gap), F-321-2 (docs), F-321-3 (wording).

## Files created or modified

- `_docs/records/findings/321.json`
- this summary

## Decisions made by the human

- Confirmed #321's body as it stood and added `approved`.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** no change to code in this session. `make test-one FILE=tests/test_deploy_script.py` passed (289) in QA's run on `main` at `3f6b8f7`.
- **Assert clean:** `make assert-clean` passed after the QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts and mutant copies. `make clean-scratch` has not run.
- No repository setting changed.
