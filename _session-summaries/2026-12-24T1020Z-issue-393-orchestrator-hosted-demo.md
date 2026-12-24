# Issue #393: Publish the frontend in mock mode to GitHub Pages

**Date:** 2026-12-24T10:20Z (UTC)
**Spec version:** 85a2e33

Tier: Heavy (from the PM proposal; no tier label). Claude Code cloud session on `claude/hosted-demo-1798099331`, base `65d701e`.

## What changed and why

The app could only be tried by building it locally. The frontend in mock mode can now be published as a static site from `main`.

- `35060eb`: the router and "Go home" take their path from Vite's base, and the sign-in page says what mock mode is.
- `3918936`: README, development docs and the human's steps for turning on Pages.
- `6ac3cf2`, `5a64e02`, `25e8989`: `make demo-build` and `scripts/demo_site.py`, which adds the Content-Security-Policy and `404.html` and refuses a bad build. The last two make the page check stricter after QA.
- `c7de0e7`: `demo.yml`, its rule tests, one exception in the `id-token` rule and the decision record.
- `d63424c`: the command in `AGENTS.md`.
- `f181a4a`: the task file says to re-run failed jobs only on the newest demo run.
- QA, criteria: PASS at `25e8989`, https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8029456737 (after three FAILs on one criterion). QA, code review: PASS at `25e8989`, https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8029531896.

**What I learned:** a criterion that says "refuse" without naming whose input it covers has no natural end. Two fix rounds went to markup the build tool never writes.

## Reflection

### Engineer

https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8026529476

Reflection:
1. Slowed down: `make verify` took about 6 minutes and could only end in FAIL here (208 known failures in `tests/test_deploy_script.py`), so I had to sort its log by file to see that nothing else had failed.
2. Nearly went wrong: I used `sed -i` once and chained several commands, though the launch message and `AGENTS.md` forbid it. No hook stopped me, and I noticed only after a file had changed. `gh api` also refused all five action repositories, so I could not check the pins.
3. Proposal: have `.claude/hooks/guard_git_local.py` refuse `sed -i`. Expected effect: the slip is stopped before a file changes. Measure: count the `sed -i` slips that Engineer comments report over the next ten issues; the target is none.

### QA, first launch

https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8027841237 (posted after the first FAIL)

Reflection:
1. Slowed down: `make verify` took 6 minutes to show 208 failures already known, all in `tests/test_deploy_script.py`. I ran the browser and build checks beside it, so little time was lost.
2. Nearly went wrong: every bad build in the tests and in my first list was refused, so the check of the base path looked complete. It failed only when I tried the forms a browser reads differently from Python (`\` for `/`, a script inside an SVG).
3. Proposal: in `_docs/agent-kit/team/pm.md`, ask that a "Refused" criterion says whether it covers only what the build tool can write or any hand-made input. Expected effect: Engineer and QA test to the same limit. Measure: count QA FAILs on "Refused" criteria caused by an input form the issue does not name, over the next ten issues.

### QA, second launch

https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8029534943

Reflection:
1. Slowed down: little. The review needed one read of the diff, three test files and one script. My verdict text needed a second full write, because this launch had no edit tool.
2. Nearly went wrong: the rule tests for `demo.yml` pass on a copy whose build step ignores the result of its own check. Reading the tests did not make that obvious; running an altered copy did.
3. Proposed change: in `_docs/agent-kit/team/qa-engineer.md`, under Code review, ask for at least one altered copy that the tests do not list when a diff adds rule tests. Expected effect: gaps in rule tests are found before the merge. Measure: `test-gap` findings per heavy issue that came from an altered copy.

### PM

unknown (role not asked)

## Launch usage

Copied from the notifications. A resumed launch's figure may include its earlier rounds.

- PM: grooming 966440 ms, 55 tool uses; rewording 23418 ms, 4; hash record 24343 ms, 4
- Engineer: build 1028091 ms, 100 tool uses; final comments 102785 ms, 19; first correction unknown (stopped by a usage limit), then 474788 ms, 24; second correction 6327486 ms, 203
- QA, first launch: 1473692 ms, 71 tool uses; re-checks 372156 ms, 38, and 4158671 ms, 135; final verdict 484414 ms, 18
- QA, second launch: 172096 ms, 51 tool uses

## Files created or modified

- `.github/workflows/demo.yml`, `Makefile`, `AGENTS.md` (protected; the human approved the exact changes)
- `scripts/demo_site.py`, `tests/test_demo_site.py`, `tests/test_demo_workflow.py`, `tests/test_terraform_plan_workflow.py`
- `frontend/src/router.tsx`, `frontend/src/components/soc/ErrorPage.tsx`, `frontend/src/routes/login.tsx`, `frontend/src/test/hosted-demo.test.tsx`
- `README.md`, `frontend/README.md`, `_docs/reference/development.md`, `_docs/index.md`, `_docs/decisions/2026-12-24T0806Z-demo-on-github-pages.md`
- `_human-tasks/2026-12-24T0806Z-human-task-393-engineer-turn-on-pages-for-the-demo.md`
- `_docs/specs.md` (protected; the human approved the exact paragraph, added after QA)
- `_docs/records/findings/393.json`
- this summary

## Decisions made by the human

- Approved the groomed text of #393, with its decision record, by the `approved` label.
- Approved the exact changes to the protected files and the `id-token` rule, and each push of the branch.
- After the third FAIL on one criterion, chose to reword it to a `src` or `href` that points outside the base path (https://github.com/andrew-chung-au/socboard/issues/393#issuecomment-8029226437).

## Mismatches with the spec or design docs

- none left: Section 6 of the spec did not mention the hosted demo, and the human approved the PM's paragraph, which is added on this branch.

## Commands to validate

- **Verify:** `make verify` passed in CI on `25e8989` (run 51561105820). In this session it fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after each QA launch.

## Proposed AGENTS.md changes

none (the one in this issue is committed)

## Temporary changes

- `.scratch/` holds the PM's, Engineer's and QA's scripts and logs. `make clean-scratch` runs when the issue is closed and no other issue uses the folder.
- No process left running; no system or repository setting changed.

## Interruptions

- A usage limit stopped the Engineer during the first correction. Its edits were kept, and it continued in the same launch.
- The container's worker restarted before the first QA. The checks that were lost ran again.
- #394 was groomed in the same folder during the build; it changed no tracked file.

## Unrelated problems noticed but not fixed

- F-393-1: The rule tests would accept `continue-on-error` on the demo's build step.
- F-393-2: No pull request check runs `make demo-build`.
- F-393-3: No test covers the `self.close()` call in the page check.
- F-393-4: Re-running failed jobs on an old demo run could publish an older commit; only the task file warns of it.
- F-393-5: The host check does not see some forms of address; the policy blocks them.
- F-393-6: The page check accepts a script written before the head element.
- F-393-7: A page with no icon link passes the check.
- F-393-8: Any missing file is reported as a missing `index.html`.
- F-393-9: The message for a page that is not UTF-8 does not name the file.
- F-393-10: Two documents say the policy blocks every network call; files from the same host still load.
- F-393-11: `/socboard/index.html` and `/socboard/404.html` show "Page not found" with status 200.
- F-393-12: `sed -i` and chained commands were used against `AGENTS.md`. The result was checked.

## Follow-ups for the next session

- Before the merge, the human does steps 1 and 2 of the task file: Pages source and the `github-pages` Environment.
- After the merge: check section G, then post the Close comment with `QA PASS commit: 25e8989` and run `make issue-close N=393`. The issue stays open until the next pull request's demo run has both jobs skipped.
- #394 is approved and starts from the new `main` after this merge; compare its text with the merged files first.
- F-393-1 and F-393-2 are the findings most worth an issue.
- Still undecided by the human: closing #300 and #301 as not planned, adding F-391-2 and F-391-3 to #253, and an issue for F-392-1 and F-392-2.
- A sweep is due.
