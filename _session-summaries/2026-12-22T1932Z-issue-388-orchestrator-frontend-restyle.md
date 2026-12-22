# Issue #388: Restyle the frontend to the new design mockups

**Date:** 2026-12-22T19:32Z (UTC)
**Spec version:** 66ffb03

Tier: Standard (from the PM proposal; no tier label). Claude Code cloud session on `claude/awesome-noether-03ns7e`, base `03aac06`.

## What changed and why

- PR #385 had added five HTML mockups in `frontend/design/` with no change to the app. This session filed #388 for the missing work, groomed it and built it.
- `c33627f`: the mockups' colours, sizes and corners go into the app's existing CSS variables, and the shared components and five views follow the drawn layout in light and dark mode. Behaviour and wording stay as they were.
- Where the mockups and the app differ, the app wins (section D of the issue): Closed stays Lead-only, Reassign has no "Unclaimed", and the audit trail stays a table.
- Three mockup colour choices failed 4.5:1 contrast and were replaced. QA's lowest measured text contrast is 4.69.
- QA: FAIL on one criterion (`make verify` cannot pass in this session), https://github.com/andrew-chung-au/socboard/issues/388#issuecomment-7962605801, then PASS on CI evidence for the same commit, https://github.com/andrew-chung-au/socboard/issues/388#issuecomment-7964321044

**What I learned:** in this cloud session `tests/test_deploy_script.py` fails the same 208 tests on the unchanged base, so compare with the base before suspecting the change.

## Reflection

### Engineer

https://github.com/andrew-chung-au/socboard/issues/388#issuecomment-7964812243

Reflection:
1. Slowed down: `make verify` took 7 min 36 s for the Python tests, then failed on 197 deploy tests that found the agent tool's `rm` guard first on the PATH. It stopped before the frontend tests, so I ran those separately.
2. Nearly went wrong: `make frontend-format` rewrote the five mockups, which the issue puts out of scope. `git status` showed it and I restored them. My first browser check also reused cached stub data, so some state screenshots were wrong until I fixed the script.
3. Proposed change: add `design/` to `frontend/.prettierignore`. Expected effect: formatting leaves the mockups alone. Measure: `git status --short` lists no `frontend/design/` file after `make frontend-format` on a clean tree.

### QA

https://github.com/andrew-chung-au/socboard/issues/388#issuecomment-7964814106

Reflection:
(1) Slowed: my browser audit script needed three runs because of my own mistakes: it reopened sign-in while still signed in, and its hover check closed the dialog. `make verify` also spent 7m45s in pytest on failures already seen on the base commit.
(2) Nearly went wrong: my role file says to run Verify myself and never mentions CI. I found the human's CI-VERIFIED ruling in `.kiro/steering/delivery-pace.md` only at the re-check, by searching. It asks for log lines, which this session's settings refuse, so I cited step results.
(3) Proposed: in `_docs/agent-kit/team/qa-engineer.md`, link that ruling and say what to cite when logs cannot be read. Expected effect: the first verdict names the exact CI evidence needed. Measure: QA re-checks per issue caused only by a local Verify failure (one here).

### PM

unknown (role not asked)

## Launch usage

Figures as the completion notifications gave them. Each role was resumed; its later figures may include earlier ones. QA's times include a long wait for a usage limit.

- PM, grooming: 480505 ms, 59 tool uses; after the section-reference fix: 562378 ms, 64 tool uses
- Engineer, build: 1366777 ms, 86 tool uses; reflection: 11318 ms, 2 tool uses
- QA, first launch: stopped by the usage limit, unknown; resumed to its verdict: 37018863 ms, 43 tool uses; re-check: 40265614 ms, 54 tool uses; reflection: 15649 ms, 3 tool uses

## Files created or modified

- `frontend/src/styles.css`, `frontend/src/components/soc/` (4 files), `frontend/src/components/ui/` (8 files), `frontend/src/routes/` (5 files), `frontend/src/test/restyle.test.tsx` (new)
- `_docs/records/findings/388.json`
- this summary

## Decisions made by the human

- File the restyle issue, keeping app behaviour where the mockups differ.
- Keep the mockup's plain text back link on the case page (it replaces the button look asked for in #131) and its faint borders (about 1.3:1).
- Push the branch although `make verify` failed in this session, so that CI could run it.
- Write the summary on the branch and open the pull request.
- The ten screenshots were sent to the human on 2026-12-22; the comparison with the rendered mockups is still the human's to do.

## Mismatches with the spec or design docs

- None with the spec. The differences from the mockups are listed in sections C and D of the issue, and the Engineer's own choices in https://github.com/andrew-chung-au/socboard/issues/388#issuecomment-7942415746

## Commands to validate

- **Verify:** `make verify` passed in CI on `c33627f` (run 51139679334). In this session it fails in `tests/test_deploy_script.py` only.
- **E2E:** `make e2e` passed in CI's Compose job on `c33627f` (run 51139679175).
- **Frontend build:** `make frontend-build` passed locally.
- **Assert clean:** `make assert-clean` passed after QA's first verdict and after its re-check.

## Proposed AGENTS.md changes

none

## Temporary changes

- `frontend/node_modules/` from `make frontend-install` (git-ignored, the normal install).
- `.scratch/` holds the screenshots, QA's scripts and `base388/`, a copy of the base commit used to compare test failures. `make clean-scratch` has not run; it runs when the issue is closed.
- The dev servers the roles started are stopped. No system change.

## Interruptions

- QA's first launch hit the account's usage limit before a verdict. It had posted nothing and changed nothing (HEAD, tree and body hash checked), and was resumed from its saved work.
- The session's worker restarted after the push; the push was confirmed on GitHub.

## Unrelated problems noticed but not fixed

- F-388-1: The page-not-found page opens in light mode even when the setting is dark.
- F-388-2: The Reassign to label is not linked to its select.
- F-388-3: The open user list has no focus ring.
- F-388-4: The contrast test skips the hover and pressed colours.
- F-388-5: `make frontend-format` rewrites the mockups and three markdown files.
- F-388-6: `make verify` cannot pass in a cloud session because of the deploy script tests.

## Follow-ups for the next session

- After the human merges: post the Close comment naming `QA PASS commit: c33627f`, run `make issue-close N=388`, then `make clean-scratch`.
- Suggested to the human, not filed: one issue for F-388-1 to F-388-4.
- The UI screenshots task (`_human-tasks/2026-11-30T0000Z-human-task-orchestrator-capture-ui-screenshots.md`), Part B, can be done after the merge.
- A sweep is due (`make sweep-due`: 51 closed since 2026-11-14).
- Issues #207, #237, #301 and #363 need a check now that the deployment is torn down.
