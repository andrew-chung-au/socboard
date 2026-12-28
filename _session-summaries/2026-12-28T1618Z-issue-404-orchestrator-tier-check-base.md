# Issue #404: `make tier-check TIER=light` checked none of a new branch's commits

**Date:** 2026-12-28T16:18Z (UTC)
**Spec version:** unchanged

Tier: Heavy (from the PM proposal; no tier label). Kiro Web session on `issue-404-tier-check-base`, base `cf1e16d`.

## What changed

Without `BASE`, `_docs/agent-kit/scripts/check-tier.sh` compared a branch with its upstream, and with `HEAD` when there was none. A new branch with a committed change outside `LIGHT_ALLOWED` printed `tier-check: PASS for light (0 changed lines since HEAD)` and exited 0.

- `a6d65af`, `653fce9`, `bf86a3a`, `21b8113`: `tests/test_tier_check_base.py` (29 tests over throwaway repositories, with a clone test of this repository).
- `f56fa35`: the decision record `_docs/decisions/2026-12-28T0740Z-tier-check-base-merge-base.md`, its index row, and one sentence in the #402 record.
- `f342d24`: the #404 row in `_docs/planning/roadmap-1-core.md`.
- `ef649a3`: `check-tier.sh` (protected; the human approved the exact diff). BASE is the merge base of `HEAD` and `origin/main`; the output names it; a missing `origin/main` or merge base exits 1 with no PASS line.

QA, criteria: FAIL at `ef649a3` for a clone test that could pass without comparing anything (https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8155717734); PASS at `bf86a3a` (https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8156285370). QA, code review: PASS at `21b8113` (https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8156592096).

**What I learned:** a test that returns early when its setup fails reports a pass without comparing anything, and a green `make verify` hid it. The gate rejects skip markers, so the test has to fail when its setup fails.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the actual behaviour of `check-tier.sh` showed up only by running it.
2. Nearly went wrong: a claim that the tests skip when `cf1e16d` is missing was written without reading the test; it was corrected before posting.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8143516976, https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8155972442 and https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8156544730

Reflection:
1. Slowed down: the first `make verify` ran 9 minutes before the weakened-test gate flagged two `pytest.skip` lines.
2. Nearly went wrong: the clone test depended on a local `main` that a CI checkout does not have.

### QA

https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8155717734, https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8156285370 and https://github.com/andrew-chung-au/socboard/issues/404#issuecomment-8156592096

Reflection:
1. Slowed down: mutant scripts that tailed the wrong pytest lines; a scenario that counted the copied old script as a changed file.
2. Nearly went wrong: the clone test was counted as covered because `make verify` was green, though it never asserted.

## Findings

Recorded in `_docs/records/findings/404.json`: F-404-1 (test-gap), F-404-2 (wording), F-404-3 (docs).

## Files created or modified

- `_docs/agent-kit/scripts/check-tier.sh` (protected)
- `tests/test_tier_check_base.py`
- `_docs/decisions/2026-12-28T0740Z-tier-check-base-merge-base.md`, `_docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md` (one sentence), `_docs/index.md`, `_docs/planning/roadmap-1-core.md`
- `_docs/records/findings/404.json`
- this summary

## Decisions made by the human

- Approved the groomed body of #404 and its decision record (a new record; no change to `process.md`).
- Approved the exact protected diff of `ef649a3`.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `21b8113` in this session (BASE line `BASE=cf1e16d… (merge base with origin/main)`). CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, logs and throwaway repositories. `make clean-scratch` has not run.
- No repository setting changed.
