# Issue #416: a check for the links and retention statements in the observability documents

**Date:** 2026-12-31T01:20Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-416-doc-link-check`, base `101d12a`.

## What changed

Filed as the buildable part of #300 after the review of old issues: nothing checked that the links in `README.md` and `_docs/reference/operations.md` point at tracked files or that a link to a CI run is labelled as a run.

- `a2f262b`: `README.md` line 140 reads "CI run that proves the shared trace id".
- `b017e1d`: `scripts/check_observability_links.py` and `tests/test_check_observability_links.py`.
- `b5b87c5`: the `Makefile` target `observability-links-check` and its `AGENTS.md` Commands line (protected; the human approved the exact diff).
- `c85092f`, `177c148`: the refusal text says "tracked"; the docstring lists the `retention-days` refusal; an unreadable doc or workflow exits 2; the `AGENTS.md` line corrected (protected; the human approved the exact diff).

`make observability-links-check` prints `checked: 71 relative links, 3 fragment-only links skipped, 7 CI run links, 2 retention statements` and exits 0. The PM's three questions were accepted by the human: the README link text; the script and target name; all artifact download links refused. The body hash is `4e6707b762c240a2fd27ee6f73a83914f5b105141b7e6ce53c671fe6e1d3eea0`.

QA: PASS at `b5b87c5`, https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8220136068, with untrue statements in the script text and the `AGENTS.md` line, which the human chose to fix. PASS at `177c148`, https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8240423625. 26 of 30 mutants killed in the second launch.

**What I learned:** a statement of exit codes in the file every agent reads has to be tested against inputs the code does not parse (a non-UTF-8 path, a very long number); the first fix covered only the cases QA had named.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the upload step count was 12 in the draft and 11 after a grep.
2. Nearly went wrong: the replay ran on another branch's working tree; a diff showed the documents and workflows were equal.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8219345970 and https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8221668951

Reflection:
1. Slowed down: nothing significant.
2. Nearly went wrong: the word "committed" was in test names as well as in assertions; the mutants of the second round were run back to back without restoring the first.

### QA

https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8220136068 and https://github.com/andrew-chung-au/socboard/issues/416#issuecomment-8240423625

Reflection:
1. Slowed down: a mutation that replaced the first occurrence of a string hit the docstring, not the code, and showed as surviving.
2. Nearly went wrong: probing the dependencies found two exit-1 tracebacks the script's own tests do not reach.

## Findings

Recorded in `_docs/records/findings/416.json`: F-416-1 to F-416-4 and F-416-7 (hardening), F-416-5 (wording), F-416-6 (test-gap).

## Files created or modified

- `scripts/check_observability_links.py`, `tests/test_check_observability_links.py`
- `README.md`, `Makefile`, `AGENTS.md` (the last two protected)
- `_docs/records/findings/416.json`
- this summary

## Decisions made by the human

- Accepted the PM's three recommendations for #416 and approved the body.
- Approved the exact protected diffs of `b5b87c5` and `177c148`.
- Chose to fix the untrue statements and the traceback after the first QA launch.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` passed at `b5b87c5` in QA's run and at `c85092f` with the `AGENTS.md` edit in the tree in the Engineer's run (BASE line `BASE=101d12a… (merge base with origin/main)`). CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, probes and mutant copies. `make clean-scratch` has not run.
- No repository setting changed.
