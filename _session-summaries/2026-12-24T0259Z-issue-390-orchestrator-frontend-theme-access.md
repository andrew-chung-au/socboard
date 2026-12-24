# Issue #390: Frontend: theme on pages without a toggle, Reassign label, user list focus, contrast test

**Date:** 2026-12-24T02:59Z (UTC)
**Spec version:** 66ffb03

Tier: Standard (from the PM proposal; no tier label). Claude Code cloud session on `claude/frontend-theme-access-179807021627678`, base `4143866`.

## What changed and why

The restyle (#388) left four small gaps, F-388-1 to F-388-4. This closes them.

- `c9891a0`: `main.tsx` applies the theme before the first render, from one rule in the new `lib/theme.ts`, which the toggle uses too. "Page not found" and "This page didn't load" now follow the user's setting when opened directly.
- `9a51338`: the "Reassign to" label is linked to its select, and the focused option in the list shows a 2px ring.
- `f55af20`: a test checks the text of hovered and pressed buttons against 4.5:1 in both modes, from the `color-mix` lines in `styles.css`.
- QA: PASS at `f55af20`, https://github.com/andrew-chung-au/socboard/issues/390#issuecomment-8018367894.

**What I learned:** a test that mounts the whole app must unmount it afterwards. Apps left mounted share `window.history`, and Vitest's own timeout did not stop the resulting loop.

## Reflection

### Engineer

https://github.com/andrew-chung-au/socboard/issues/390#issuecomment-8014290153

Reflection:
1. What slowed me down: my first run of the new theme tests never ended and used its full 400 s limit. Apps left mounted by earlier tests shared `window.history`, and I believe they redirected each other without end; unmounting each one after its test fixed it.
2. What nearly went wrong: Vitest's own test timeout did not stop that loop, and I had piped the output through `tail`, so nothing showed which file was stuck.
3. Proposed change: in the Makefile, run `frontend-test` under a time limit of about 5 minutes. Expected effect: a looping test fails quickly instead of blocking `make verify`. Measure: add a test that loops forever and time how long the target takes to fail.

### QA

https://github.com/andrew-chung-au/socboard/issues/390#issuecomment-8018368619

Reflection:
1. Slowed down by: `make verify` took 7 minutes locally and ended with 208 failed or errored tests that the issue already expects in a cloud session, so its result had to be sorted by file by hand.
2. Nearly went wrong: my pixel check reported a cut-off ring at 375 px. The option's width is a fraction of a pixel and my sampler rounded it; a pixel-by-pixel profile showed the full 2px.
3. Proposed change: in `_docs/agent-kit/team/qa-engineer.md`, say that checks which need changed code run on a copy in `.scratch/`. Expected effect: no edit to tracked files during QA, and no wait for verify to end first. Measure: QA launches that edit a tracked file.

### PM

unknown (role not asked)

## Launch usage

- PM, grooming: unknown (not kept)
- Engineer, build and comments: 1308803 ms, 28 tool uses
- QA: 544780 ms, 60 tool uses

## Files created or modified

- `frontend/src/lib/theme.ts` (new), `frontend/src/main.tsx`, `frontend/src/components/soc/AppShell.tsx`
- `frontend/src/components/ui/select.tsx`, `frontend/src/routes/cases.$id.tsx`
- `frontend/src/test/theme.test.tsx` (new), `frontend/src/test/screen-behaviour.test.tsx`, `frontend/src/test/restyle.test.tsx`
- `_docs/records/findings/390.json`
- this summary

## Decisions made by the human

- Approved the groomed text of #390 with the `approved` label, which leaves the light blank page before the app's script loads out of scope.
- Approved the push of the branch, after being told of the side effect in F-390-1.

## Mismatches with the spec or design docs

none

## Commands to validate

- **Verify:** `make verify` passed in CI on `f55af20` (run 51472451307). In this session it fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after QA.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds the Engineer's and QA's scripts, screenshots and logs. `make clean-scratch` runs when the issue is closed and no other issue uses the folder.
- No process left running; no system or repository setting changed.

## Interruptions

- #392 was groomed and built in the same folder. The two issues have separate branches from the same base, and only one build or QA used the folder at a time, except that the PM groomed #392 during the start of this build.

## Unrelated problems noticed but not fixed

- F-390-1: With `localStorage` blocked, the sign-in page now opens instead of "This page didn't load".
- F-390-2: In that state, pressing the theme toggle raises an uncaught error and the choice is not kept.
- F-390-3: The ring also shows when the list is opened with the mouse.
- F-390-4: No automated test covers the ring.
- F-390-5: No gate type-checks the frontend. `tsc --noEmit` reports 7 errors in existing test files.
- F-390-6: `make frontend-test` has no overall time limit.

## Follow-ups for the next session

- After the human merges: post the Close comment with `QA PASS commit: f55af20`, then `make issue-close N=390`.
- F-390-2, F-390-4, F-390-5 and F-390-6 could be one small follow-up issue, if the human wants it.
- #392 is built and pushed at `85a2e33`; its QA is next. #393 and #394 are filed and not groomed.
- A sweep is due.
