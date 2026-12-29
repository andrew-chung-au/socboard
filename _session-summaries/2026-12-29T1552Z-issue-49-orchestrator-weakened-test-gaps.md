# Issue #49: the weakened-test check missed Vitest forms and test configuration

**Date:** 2026-12-29T15:52Z (UTC)
**Spec version:** unchanged

Tier: Heavy (from the PM proposal; no tier label). Kiro Web session on `issue-49-weakened-test-gaps`, base `0acdc3d`.

## What changed

`verify.sh` failed only five skip and focus markers and read no test configuration. The PM re-checked the old approved text after #402, #404 and #65, the human confirmed a new body, and approved it again (hash `dbca54afa314e3010d1955b0dcd860cc5891a5353dbafaca54d19682979435ac`).

- `3a1367d`, `de6b938`: `tests/test_verify_weakened.py` (38 cases over throwaway repositories).
- `37a97aa`, `2bdf425`, `4e952d5`: the decision record `_docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md`, its index row and the #49 roadmap row, with two rounds of wording corrections and the list of known false fails and gaps.
- `9e656bf`, `6b2a662`: `verify.sh` and `verify.md` (protected; the human approved both exact diffs, the second a comment only). Nine more marker forms fail; added lines naming `passWithNoTests`, `exclude`, `include`, `retry` or `bail` in the Vitest config, any change to `setup.ts` and an added or removed `"test"` line in `frontend/package.json` warn, in a `== Test configuration ==` section printed only when a warning fires.

QA, criteria: PASS at `9e656bf`, https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8184700068 (38 mutants of `verify.sh`; tests failed for all but three). QA, code review: PASS at `6b2a662`, https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8185117668, with one Medium finding that the human accepted: the `fit(` pattern fails an added `def fit(self):` in a Python test file. The decision record lists it.

**What I learned:** a pattern that applies to all test files needs a probe in the other languages of those files; the criteria named only `chart.fit(` and `benefit(`.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: running the current regex against each marker form showed gaps the body did not name.
2. Nearly went wrong: the one-line reason for Heavy named protection as the cause instead of the gate; the tier was right.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8184039316 and https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8184739352

Reflection:
1. Slowed down: the first full `make verify` failed because the test file held `chart.fit(` and `benefit(` on one line, which cost about 9 minutes.
2. Nearly went wrong: an always-printed section broke two tests of `test_verify_base.py`; a mutation run found a header printed per warning.

### QA

https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8184700068 and https://github.com/andrew-chung-au/socboard/issues/49#issuecomment-8185117668

Reflection:
1. Slowed down: the 9 minute verify run; the second launch had to probe other languages to find the `fit(` false fail.
2. Nearly went wrong: a first mutation run used the system Python without sqlalchemy, so every mutant looked killed; a control mutant that must survive exposed it.

## Findings

Recorded in `_docs/records/findings/49.json`: F-49-1 to F-49-4 (hardening), F-49-5 (test-gap), F-49-6 (docs), F-49-7 (wording).

## Files created or modified

- `_docs/agent-kit/scripts/verify.sh`, `_docs/agent-kit/procedures/verify.md` (protected)
- `tests/test_verify_weakened.py`
- `_docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md`, `_docs/index.md`, `_docs/planning/roadmap-1-core.md`
- `_docs/records/findings/49.json`
- this summary

## Decisions made by the human

- Confirmed the new body of #49 with the four PM recommendations, and approved it again.
- Approved the exact protected diffs of `9e656bf` and `6b2a662`.
- Accepted the `fit(` false fail in Python test files and chose to record it instead of restricting the pattern.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `9e656bf` in this session (BASE line `BASE=0acdc3d… (merge base with origin/main)`); the later commits changed a comment, wording and a test constant, and `make test-one FILE=tests/test_verify_weakened.py` passed at `4e952d5`. CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, mutant copies and throwaway repositories. `make clean-scratch` has not run.
- No repository setting changed.
