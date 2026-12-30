# Issue #369: a contract row for alert.refused, and only traceparent from the caller

**Date:** 2026-12-30T09:35Z (UTC)
**Spec version:** unchanged

Tier: Standard (from the PM proposal; no tier label). Kiro Web session on `issue-369-alert-refused-contract`, base `3f6b8f7`.

## What changed

The observability contract had no row for `alert.refused`, and `socboard/telemetry.py` passed the caller's `tracestate` header to the trace context, so a caller-chosen value reached the exported span's trace state (the PM's probe sent a canary in `tracestate` with a wrong key and found it in the span).

- `2a05384`: the `alert.refused` row in `observability/contract.yaml` and `observability/CONTRACT.md`; in `scripts/observability_check.py`, `EVENTS` stays at two names and a new constant `REFUSED_EVENT` carries the third; the names test stays an equality over both.
- `4e616d7`: `_TRACE_HEADERS` is `(b"traceparent",)`; the middleware docstring and comments; tests in `tests/test_telemetry_ingest.py` (seven canaries over 401 and 201, `tracestate` alone, a test that the canary list is the contract's seven).

The PM's three questions were accepted by the human: one issue for the row and the header change; no header-rule bullet in `CONTRACT.md`; Standard. The body hash is `70fbb7d8f1c58906478e72e0d83e8bbc6d7953a84e6a49ba1cfd8558c76569e2`.

QA: PASS at `4e616d7`, https://github.com/andrew-chung-au/socboard/issues/369#issuecomment-8216566731. QA's own probe covered `tracestate` with and without `traceparent`, a malformed `traceparent`, repeated and upper-case headers and `baggage`: every exported span had an empty trace state. 10 of 11 mutants were killed; the survivor is equivalent.

**What I learned:** a log or text search for the canary alone passes on `main`, because the canary reaches only the span's trace state; the tests have to assert the trace state itself.

## Reflection

### PM

Reflection (returned to the orchestrator):
1. Slowed down: the first probe failed for want of a token secret.
2. Nearly went wrong: two claims in the draft could not be verified in the repository and were dropped; the contract row would have broken an existing equality test without a separate constant.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/369#issuecomment-8216285870

Reflection:
1. Slowed down: nothing significant.
2. Nearly went wrong: a header-name test looks stronger than it is, because the propagator ignores other header names anyway.

### QA

https://github.com/andrew-chung-au/socboard/issues/369#issuecomment-8216566731

Reflection:
1. Slowed down: the string form of an empty trace state is `[]`, which broke the first probe.
2. Nearly went wrong: mutants need a full copy of the tree with the path set so the copy imports its own code; a passing baseline then kills confirmed it.

## Findings

Recorded in `_docs/records/findings/369.json`: F-369-1 (test-gap), F-369-2 (wording), F-369-3 (hardening).

## Files created or modified

- `observability/CONTRACT.md`, `observability/contract.yaml`, `scripts/observability_check.py`, `socboard/telemetry.py`
- `tests/test_observability_check.py`, `tests/test_telemetry_ingest.py`
- `_docs/records/findings/369.json`
- this summary

## Decisions made by the human

- Accepted the PM's three recommendations for #369 and approved the body.

## Mismatches with the spec or design docs

- none

## Commands to validate

- **Verify:** `make verify` printed `PASS WITH WARNINGS` at `4e616d7` (BASE `3f6b8f7…`): the one weakened-test warning is the rewritten equality in `test_the_names_are_the_contracts`, which QA judged stronger than before. CI's result on the exact commit is recorded on the issue.
- **Assert clean:** `make assert-clean` passed after the QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds drafts, probes and mutant copies. `make clean-scratch` has not run.
- No repository setting changed.
