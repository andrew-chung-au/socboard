# Issue #103: a deleted user's id could go to a new user

**Date:** 2026-12-26T09:38Z (UTC)
**Spec version:** ab287b0

Tier: Heavy (from the PM proposal; no tier label). Claude Code cloud session on `claude/deleted-user-token-1798204912`, base `8248f4a`.

## What changed and why

A token names its user by id alone, and SQLite gave a new user the id of a deleted highest-id user. The deleted user's token was then accepted as the new user.

- `643336a`: migration `0003` rebuilds `users` with `AUTOINCREMENT` on SQLite and does nothing on Postgres; the model and the tests.
- `a29e948`: the decision record, the limits in `configuration.md`, the index row and the data-model note.
- `a990df0`: an interrupted run of `0003` no longer blocks later runs.
- `98795bd`, `11bc97a`, `8aea4e1`: text that says exactly when an id can still come back, and a test of that limit.
- QA, criteria: PASS at `a990df0`, https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8084599482. No behaviour changed after it.
- QA, code review: FAIL at `a990df0` and at `11bc97a`, both for untrue text only (https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8084723956, https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8089563862). PASS at `8aea4e1`, https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8089692101.

**What I learned:** a correction of a wrong claim has to name the claim, not the file. My first instruction named the documents, and the same claim stayed in a code comment.

## Reflection

### PM

Not posted on the issue; returned to the orchestrator.

Reflection:
1. Slowed down: a usage limit stopped the first run before it had saved any notes, so the reading was done again. The approved text also named a rebuild method nobody had run; only 20 repeated runs showed that its result varies (9 and 11).
2. Nearly went wrong: GitHub's copy of the new body had a footer that was not in the approved text. Comparing it with the file byte for byte caught it before the hash was recorded.
3. Proposed change: in `_docs/agent-kit/team/pm.md`, when an issue prescribes a migration method, run it several times on a scratch copy with the existing migration tests before asking for approval. Expected effect: fewer approved texts that need editing. Measure: the number of body changes after approval per issue.

### Engineer

https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8080630205

Reflection:
1. Slowed down: three full Python test runs of about 7 minutes 21 seconds each. The third was needed only because `make verify` had compared HEAD with itself.
2. Nearly went wrong: that `make verify` printed "No test files changed" although this issue changes two test files, because the branch has no upstream and the script falls back to HEAD. Also, the approved design leaves a table behind when the SQLite rebuild is interrupted, and later migrations then fail; no criterion asked about it.
3. Proposed change: in `_docs/agent-kit/scripts/verify.sh`, when the branch has no upstream, compare with the merge base of `origin/main` and not with HEAD. Expected effect: the whitespace and weakened-tests checks cover a new cloud branch without `BASE`. Measure: count the verify reports on branches with commits that say "Changes in this folder since HEAD"; it should be none.

### QA, first launch

https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8084600799

Reflection:
1. Slowed down: showing that the new tests run on Postgres. The job log is off limits, so I had to collect the tests locally with the two server calls replaced, and argue from that and the step's result.
2. Nearly went wrong: my interruption script reported four failures at the last statement. The script was wrong, not the code: that statement runs after the commit, so the version had already moved. I checked the rows and the version separately before I wrote the verdict.
3. Proposed change: let the `tests` job of `socboard postgres` write the count of passed and skipped tests per file to a check annotation. Expected effect: QA can read from the API which tests ran, without the log. Measure: count the QA comments that prove a Postgres result by local collection; it should be none.

### QA, second launch

https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8084725733

Reflection:
1. Slowed down: little. The migration needed one script that stops it at 12 points; the documents needed a second script to compare each stated limit with what the app does.
2. Nearly went wrong: the page's "two cases" reads as complete, and the known downgrade gap alone looked like wording. Running the case "deleted before `0003`, new user after it" showed a 200 for the old token with no downgrade at all. I also wrote my progress file once at the end instead of after each item.
3. Proposed change: in `_docs/agent-kit/team/qa-engineer.md`, under the Docs item, add "run each limit a new document states, and the case just next to it". Expected effect: wrong limits are found in the first launch. Measure: the number of docs findings that only the second launch reports.

### QA, second launch repeated at `11bc97a`

https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8089564759

Reflection:
1. Slowed down: the run was stopped by a usage limit before any progress file was written, so I started the checks again from the beginning.
2. Nearly went wrong: every limit in the documents was true when I ran it, which looked like a PASS. The untrue sentence was in a code comment that the correction had not touched; I found it by searching the repository for the claim itself.
3. Proposed change: in `_docs/agent-kit/team/software-engineer.md`, when QA finds an untrue statement, search the whole diff for the same claim, code comments and test comments included, and list the places in the `Engineer:` comment. Expected effect: one correction round per wrong claim. Measure: the number of QA launches that fail on a claim an earlier launch already reported elsewhere.

### QA, second launch repeated at `8aea4e1`

https://github.com/andrew-chung-au/socboard/issues/103#issuecomment-8089693237

Reflection:
1. Slowed down: little. Most of the work was running each stated limit again, because the earlier check scripts live only in `.scratch/` and a fresh reviewer should not rely on them.
2. Nearly went wrong: I read parts of two tracked files with a shell command instead of the read tool, which the project rules ask for. Nothing was changed by it.
3. Proposed change: when an issue's text is corrected after a QA PASS, have the Engineer's comment include a check that the code is the same once comments and docstrings are left out. Expected effect: the next QA launch can confirm "no behaviour change" in one step. Measure: the number of text-only corrections where QA has to write that check itself.

## Launch usage

Copied from the notifications. The figures of a resumed launch may include its earlier rounds and pauses, so they do not add up.

- PM: recheck 37221642 ms, 83 tool uses; body replaced 38412311 ms, 99; hash recorded 39601121 ms, 107
- Engineer: build 1891919 ms, 106 tool uses; interrupted runs 2710645 ms, 137; documents 16556239 ms, 167; decision record 38287 ms, 11; comments 229566 ms, 61
- QA, first launch: 2395555 ms, 77 tool uses
- QA, second launch: 425562 ms, 51 tool uses; repeated at `11bc97a` 209548 ms, 44, after a part of unknown length stopped by a usage limit; repeated at `8aea4e1` unknown (no figures arrived)

## Files created or modified

- `socboard/migrations/versions/0003_user_ids_never_reused.py`, `socboard/models.py`
- `tests/test_user_ids.py`, `tests/test_data_migrations.py`
- `_docs/decisions/2026-12-26T0023Z-user-ids-never-reused.md`, `_docs/decisions/2026-11-12T0834Z-data-model.md`, `_docs/index.md`, `_docs/reference/configuration.md`
- `_docs/records/findings/103.json`
- this summary

## Decisions made by the human

- Approved the new body of #103, with its decision record: keep `AUTOINCREMENT`, leave the token as it is.
- Approved the corrected title and Decision sentence of the record, and keeping it as a reworded version of the issue's section.
- Approved each push, and opening the pull request once QA and CI had passed.

Made by the orchestrator: an interrupted run of `0003` had to be repeatable. The issue did not ask for it.

## Mismatches with the spec or design docs

- none in the spec. For older text that is now inexact, see F-103-1.

## Commands to validate

- **Verify:** `make verify` passed in CI on `8aea4e1` (run 51927837866), and the tests passed on Postgres (run 51927837870). In this session `make verify` fails in `tests/test_deploy_script.py` only (F-388-6).
- **Assert clean:** `make assert-clean` passed after each finished QA launch.

## Proposed AGENTS.md changes

none

## Temporary changes

- `.scratch/` holds the scripts, code copies and throwaway databases of this issue, and files of #393 and #394. `make clean-scratch` waits until #393 is closed.
- No process left running by an agent; no system or repository setting changed by an agent.

## Interruptions

- Usage limits stopped the PM's recheck and the first repeat of QA's second launch once each. Both continued in the same launch.

## Unrelated problems noticed but not fixed

- F-103-1: Older text says a removed user takes effect at once, without the limit.
- F-103-2: Two sentences of the new decision record are not exact.
- F-103-3: `configuration.md` does not mention an id raised by hand.
- F-103-4: `make verify` checks nothing about the commits of a new branch without `BASE`.
- F-103-5: Which tests ran on Postgres cannot be read from the API.

## Follow-ups for the next session

- After the human merges: post the Close comment with `QA PASS commit: 8aea4e1`, then `make issue-close N=103`.
- A database at `0003` cannot be migrated by older code. Before the next deploy of an existing database, the human decides on a backup.
- F-103-4 is worth an issue: the check looks green without checking.
- #393 stays open until the human has looked at the published site (steps 5 and 6 of its task file).
- Still open from earlier: the cause of the observability failures (F-394-1), closing #300 and #301 as not planned, F-391-2 and F-391-3 for #253, and an issue for F-392-1 and F-392-2.
- A sweep is due.
