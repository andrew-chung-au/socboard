# Issue #411: the entry-page route answered odd paths with the entry page and cached unhashed assets for a year

**Date:** 2026-12-30T06:17Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-411-spa-odd-paths`, base `49a8f9d`.

## What changed

Split from #160 (item C). The route answered dotfile and trailing-dot paths, `//api/x` and non-file paths under `assets/` with the entry page, and gave the one-year lifetime to every file under `assets/`, hashed or not. A missing `index.html` gave a 500.

- `099a87b`: `socboard/spa.py` and `tests/test_spa_serving.py`. A path whose last non-empty segment contains a dot, `//api` variants and non-file paths under `assets/` give the JSON 404. Only a hashed name directly in `assets/` (stem, `-`, exactly 8 characters from `A-Za-z0-9_-`, extension) gets the one-year lifetime; every other name gets `no-cache`. A missing `index.html` gives the JSON 404.
- `268efd7`: `_docs/reference/development.md` and the serve-built-frontend decision record (status stays `proposed`).
- `e16a794`: tests for every path, method and content type of the body, and corrections of five statements in the documents and comments.

The human decided four questions (dotfile and trailing-dot paths give the JSON 404; unhashed names under `assets/` get `no-cache`; every non-file path under `assets/` gets the JSON 404; a missing `index.html` gives the JSON 404). After the build, the body contradicted itself on `/.git/config`; the human kept the stated rule, and the PM rewrote the body with four behaviours the build showed. The new hash is `67df3d61ae013f595b914aa96fe9e713cc8fb4692e3dc34ed194426d29c24cc6`.

QA: FAIL at `268efd7` for tests that did not cover the paths added to the body after the build, https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8211702571. PASS at `e16a794`, https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8212081856 (1162 requests per code version compared; 40 mutants, 39 caught; all 23 names of a real build match the hashed pattern).

**What I learned:** a body that is rewritten after the build needs the tests re-read against it criterion by criterion; the first FAIL came from tests that followed the earlier body.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the draft's claims no longer matched the code; the hashed-name shape had to be checked against a real build.
2. Nearly went wrong: the first draft kept a placeholder and a wrong file count; a criterion listed `/.git/config` against the body's own rule, which only the build showed.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8208182882 and https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8211975336

Reflection:
1. Slowed down: the first launch was cancelled part way; its edits had to be reviewed before use.
2. Nearly went wrong: the first test table was checked against the Engineer's own test list and not against the body row by row.

### QA

https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8211702571 and https://github.com/andrew-chung-au/socboard/issues/411#issuecomment-8212081856

Reflection:
1. Slowed down: no make target runs a scratch script, so probes ran through `.venv/bin/python`.
2. Nearly went wrong: the first launch should have diffed the Engineer's coverage against the body-diff paths first; the gap came from the body changing after the build.

## Findings

Recorded in `_docs/records/findings/411.json`: F-411-1 (hardening), F-411-2 and F-411-3 (test-gap), F-411-4 (process), F-411-5 (wording).

## Files created or modified

- `socboard/spa.py`, `tests/test_spa_serving.py`
- `_docs/reference/development.md`, `_docs/decisions/2026-11-13T2156Z-serve-built-frontend.md`
- `_docs/records/findings/411.json`
- this summary

## Decisions made by the human

- Answered the four design questions of #411 as the PM recommended.
- Approved the body, then confirmed and approved the rewritten body after the build (keep the stated dot rule; drop `/.git/config`; add four behaviours).

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `e16a794` in the Engineer's run (BASE line `BASE=49a8f9d… (merge base with origin/main)`) and at `268efd7` in QA's run. CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, probes, mutant copies and a scratch build of the frontend. `frontend/dist` was removed after each real build. `make clean-scratch` has not run.
- No repository setting changed.
