# Issue #160: harden the served frontend and the server's argument handling

**Date:** 2026-12-29T20:00Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-160-spa-hardening`, base `52bfeb6`.

## What changed

The approved text of 2026-11-14 named documents that had moved and statements that were stale (the deployed Caddy, a third site, a 304 answer that does not occur), and it held five unanswered questions. The PM re-checked it, the human answered the questions and confirmed a new body (hash `3e4bd5d6ceb671f70a49d0ec0267323725848e90ddcf5436b6c44fb1de1f2d14`), and approved it again. Item C (path and cache changes in the entry-page route) moved to #411.

- `682ea50`: `socboard/spa.py` sends `X-Content-Type-Options: nosniff` and `Content-Security-Policy: frame-ancestors 'none'` on every file the route serves, and logs one fixed warning for a non-blank `SOCBOARD_STATIC_DIR` without an `index.html`; tests in `tests/test_spa_serving.py` and `tests/test_backend_server.py`, including the `--` forms and `python -m socboard.server --bogus`.
- `3a6bc1a`: `_docs/reference/development.md` and one sentence in the Trade-offs of `_docs/decisions/2026-11-13T2156Z-serve-built-frontend.md` (status stays `proposed`).
- `a2808a8`: the Trade-offs text of that record made consistent with the code.

QA: PASS at `3a6bc1a`, https://github.com/andrew-chung-au/socboard/issues/160#issuecomment-8198109982. QA sent 41 requests to the old and the new code and only the two headers differ; 19 mutants of the new code were all caught.

**What I learned:** an unanswered question left in an approved body is a reason to re-read the whole body before building; the first approval covered text that could not be built as written.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the stale statements had to be found by checking each named file and line against the code.
2. Nearly went wrong: a "304 Not Modified" carve-out in the old body was untrue; a probe showed a matching `If-None-Match` gets 200.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/160#issuecomment-8197814777

Reflection:
1. Slowed down: applying each of 10 mutants by hand.
2. Nearly went wrong: an empty heredoc and a heredoc append broke the command-shape rule; nothing in the diff was affected.

### QA

https://github.com/andrew-chung-au/socboard/issues/160#issuecomment-8198109982

Reflection:
1. Slowed down: no make target runs a scratch script, so scripts ran through `.venv/bin/python`.
2. Nearly went wrong: `-x` in the mutant runs stops at the first failing test, which proves a mutant is caught but not how many tests catch it.

## Findings

Recorded in `_docs/records/findings/160.json`: F-160-1 (test-gap), F-160-2 (wording), F-160-3 (process).

## Files created or modified

- `socboard/spa.py`, `tests/test_spa_serving.py`, `tests/test_backend_server.py`
- `_docs/reference/development.md`, `_docs/decisions/2026-11-13T2156Z-serve-built-frontend.md`
- `_docs/records/findings/160.json`
- this summary

## Decisions made by the human

- Answered the five questions of #160 (split item C, no full Content Security Policy now, the app sets the headers, no warning for a missing default folder in deployed mode, README wording moved to the current documents).
- Confirmed the new body of #160 and approved it again.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `3a6bc1a` in this session (BASE line `BASE=52bfeb6… (merge base with origin/main)`); the last commit changed one line of a decision record. CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after the QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, probes and mutant copies. `make clean-scratch` has not run.
- No repository setting changed.
