# Orchestrator session 2026-12-27 to 2026-12-31: state for the next agent

**Date:** 2026-12-31T01:53Z (UTC)
**Spec version:** unchanged

Kiro Web session. `main` was at `101d12a` when this note was written. No building is planned in this session after this note.

## Closed in this session

| Issue | Result | Merge commit |
|---|---|---|
| #401 | merged earlier; closed | `8286d1f` |
| #402 | `make verify` default BASE is the merge base with `origin/main` | `cf1e16d` |
| #404 | the same for `make tier-check TIER=light` | `54eb142` |
| #49 | more Vitest skip forms fail; test configuration warns | `52bfeb6` |
| #160 | `nosniff` and `frame-ancestors 'none'` on served files; warning for a bad static folder | `8bca578` |
| #411 | odd paths give the JSON 404; only hashed assets get the one-year cache | `3f6b8f7` |
| #369 | `alert.refused` contract row; only `traceparent` read from the caller | `101d12a` |
| #324, #321 | built earlier; QA passed on `main`; closed as completed | `4c5a358`, `b45b167` |
| #416 | `make observability-links-check` (links and retention statements of the observability documents); closed as completed | `014e95f` |
| #207, #237, #240, #218, #330, #307, #239, #254, #363, #301 | closed as not planned (records `_docs/records/2026-12-29T0059Z-backlog-review-old-issues.md`, `_docs/records/2026-12-29T1845Z-backlog-review-218-324.md`, `_docs/records/2026-12-30T0825Z-backlog-review-330-batch.md`) | none |
| #300 | closed as not planned on 2026-12-31; the buildable part is #416; the review is the comment https://github.com/andrew-chung-au/socboard/issues/300#issuecomment-8242281142 | none |

## Waiting on the human

- **#65** (CI weakened-test check, merged in pull request 409): the three-push check on real GitHub from `_human-tasks/2026-12-29T0010Z-human-task-065-engineer-ci-verify-base-three-push-check.md`, then the run ids and BASE lines in the table of `_docs/decisions/2026-12-29T0000Z-ci-verify-base.md` (it reads TO BE FILLED). Close #65 only after that: the Close comment needs QA PASS commit `6dbc6af` and merge commit `0acdc3d`.
- **#393** (hosted demo): steps 5 and 6 of `_human-tasks/2026-12-24T0806Z-human-task-393-engineer-turn-on-pages-for-the-demo.md`. The Close comment then carries `QA PASS commit: 25e8989` and `Merge commit: 1ab7c49`.
- **Labels** (each issue is groomed with a recorded hash; the human accepted the PM's recommended answers on 2026-12-31 and each answer is recorded in an `Orchestrator:` comment on the issue; the bodies need no change; the human adds `approved` to #153, #203 and #419, and #420 already has it):
  - #153: two flaky tests; Standard; tests only; one issue, no follow-ups, no `freezegun`.
  - #203: `make test-postgres`; Standard; protected `Makefile`, `AGENTS.md` and `.github/workflows/postgres.yml`; host rule allows `127.0.0.1`, `localhost`, `::1` and `db`; CI's Postgres step calls the target; an unreachable server ends in pytest's exit 4.
  - #419: demo build check on pull requests as a step in the protected `.github/workflows/verify.yml`.
  - #420: two stale statements (`terraform/README.md`, the spec's dev-deploy wording "...while `DEV_DEPLOYS` is `on`"); the human approves the exact spec text before it is written.
- **#253** has a new criterion (F-391-2, F-391-3) and a new recorded hash `70699b3aadb80ad05e37312f9640d6b9ef871b91ae7e1a05c693ac2f719bf1a9`; it is blocked by #252 (no `steps.md` exists).
- **Branches to delete** on GitHub: all merged branches of this session, and the test branch `claude/401-red-run` (never merged).

## Open issues checked and not groomed

The PM checked these against `main` at `3f6b8f7`; the notes lived in `.scratch/` and are lost, so the verdicts are here:

- #348: true, mostly built elsewhere (`check.sh` has no `promtool`); needs a body change; Standard, small.
- #164: true; `Makefile` lines 220 to 230 have no working-directory check; needs a body change.
- #110: true; findings 1, 2 and 5 open, others done; needs a body change.
- #112: true; needs the human's decision on the status and code name and whether Postgres is in scope.
- #122: true, Heavy; needs a body change; later.
- #252: true, Heavy; the "existing wording test" it names does not exist; defer or change the body.
- #226: low value; last. #349, #350: true but the deploy job is off; wait.

## Environment notes

- `make install` fails here because `uv` cannot download Python. The `.venv` was built with the pyenv 3.12 interpreter; do not rerun `make install`.
- A full `make verify` takes about 9 minutes. Run it in a foreground call with a long timeout; a background run is killed.
- The pre-push hook runs `make verify` and can only verify a branch that is checked out: check the branch out, then push.
- `gh pr` and `gh issue` subcommands fail; use `gh api`.
- Repository variables and secrets return HTTP 403.
- Sub-agents slipped on the command-shape rule several times (heredocs, inline Python). Each launch brief repeats the rule.

## Process notes

- A body changed after approval needs the human's confirm in an `Orchestrator:` comment, a new `PM:` hash record, and the human's `approved` again; this happened for #65, #49, #160 and #411.
- On every Heavy issue the second QA launch found an untrue statement the first had not; searching the whole diff for the same claim before the next launch worked.
- A test that returns early passes without comparing anything; a model of an external tool's rules needs mutation tests.

## Files created or modified

- `_docs/planning/roadmap-1-core.md`
- this summary
