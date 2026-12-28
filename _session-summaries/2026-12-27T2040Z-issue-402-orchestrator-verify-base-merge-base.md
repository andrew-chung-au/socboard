# Issue #402: `make verify` checked none of a new branch's commits

**Date:** 2026-12-27T20:40Z (UTC)
**Spec version:** unchanged

Tier: Heavy (from the PM proposal; no tier label). Kiro Web session on `issue-402-verify-base`, base `8286d1f`.

## What changed

Without `BASE`, `_docs/agent-kit/scripts/verify.sh` compared a branch with its upstream, and with `HEAD` when there was none. A new branch's commits were compared with themselves, so the whitespace and weakened-test checks said nothing about them.

- `aceb358`: `tests/test_verify_base.py` (17 tests over throwaway repositories), the decision record `_docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md` and its index row.
- `4ec0032`: `verify.sh` and `procedures/verify.md` (protected; the human approved the exact diff). BASE is the merge base of `HEAD` and `origin/main`; the first line printed names it; a missing `origin/main` or merge base exits 1.
- `4ea184a`: the record states what CI's first push does (`github.event.before` is all zeros, which the script treats as not given) and names the stop hook as a caller.
- `c01669b`: a comment in `verify.sh` states which BASE values count as given (protected; comment only; the human approved the exact diff).
- Also placed #402 and #404 in `_docs/planning/roadmap-1-core.md` (pull request 405). #404 is the same gap in `check-tier.sh`.

QA, criteria: PASS at `4ec0032`, https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8121489924. QA, code review: FAIL at `4ec0032` for an untrue statement in the record, https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8121521454; PASS at `c01669b`, https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8129964308.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: `AGENTS.md` has no "Issues" section, though documents point to it, so the owner-authored rule came from `process.md`.
2. Nearly went wrong: a footer could have been removed without any process text asking for it; line numbers for `check-tier.sh` were wrong at first and were corrected before posting.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8120926468 and https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8121727575

Reflection:
1. Slowed down: background `make verify` runs were killed after about 5 minutes; only a foreground call with a long timeout finished. Each full run takes about 8 minutes.
2. Nearly went wrong: the first tests wrote a literal skip marker into the test file, which the gate itself would have failed. The record first stated planned #65 behaviour as if it existed.

### QA

https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8121489924, https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8121521454 and https://github.com/andrew-chung-au/socboard/issues/402#issuecomment-8129964308

Reflection:
1. Slowed down: the 8 minute verify run and paging through the steering files.
2. Nearly went wrong: the Engineer's comment said the protected files were uncommitted when the checked commit included them; two Low wording errors came from copying earlier text without rechecking it.

## Findings

Recorded in `_docs/records/findings/402.json`: F-402-1 (hardening), F-402-2 to F-402-4 (wording), F-402-5 (test-gap).

## Files created or modified

- `_docs/agent-kit/scripts/verify.sh`, `_docs/agent-kit/procedures/verify.md` (protected)
- `tests/test_verify_base.py`
- `_docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md`, `_docs/index.md`
- `_docs/records/findings/402.json`
- this summary

## Decisions made by the human

- Approved the groomed body of #402 and its decision record (exit 1 when `origin/main` is missing; Heavy; #404 as a separate issue).
- Approved the exact protected diffs of `4ec0032` and `c01669b`.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify BASE=origin/main` passed in this session at `4ea184a` (exit 0). `make verify` without BASE also passed at `4ec0032`. CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts and logs. `make clean-scratch` has not run.
- `make install` fails here because uv cannot download Python; the environment was set up with the pyenv 3.12 interpreter. No repository setting changed.
