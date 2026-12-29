# Push one throwaway branch three times and read CI's BASE line

## Purpose

Check on real GitHub that the Verify step of `.github/workflows/verify.yml` compares a branch with the merge base with `origin/main` on a first push, a later push and a force-push, and record the run ids and BASE lines. Issue: #65.

## Where to run it

The clean clone, in a terminal at the repository root, with `gh` signed in. Not here: the agent's sandbox (the agent cannot push). Every command runs from the repository root.

The clean clone has no installed git hooks (`make hooks` is never run there). If a push is refused by a verify hook, stop and tell the orchestrator what was printed; do not bypass the hook.

If a tool shows a permission prompt, reject one prompt at a time; rejecting ends the agent's turn, so tell it to continue.

## Before you start

1. Check that the checkout holds the new `verify.yml`. Either the branch `issue-65-ci-verify-base` with the `verify.yml` commit made, or `main` after the pull request is merged.

```
grep -c "github.ref == 'refs/heads/main'" .github/workflows/verify.yml
```

Expected: `1`.
If different: the checkout does not hold the new Verify step. Stop and tell the orchestrator.

2. Check that nothing is uncommitted.

```
git status --short
```

Expected: no output.
If different: commit or stash the changes first, or use another clone.

3. Fetch `main`, so the expected BASE below is computed from the same `origin/main` that CI sees.

```
git fetch origin main
```

Expected: no error.

## Steps

### Step 1: create the throwaway branch

```
git switch -c throwaway-65-base-check
```

Expected: `Switched to a new branch 'throwaway-65-base-check'`.
If different: the branch name exists already. Stop and tell the orchestrator.

### Step 2: print the commit CI should name as BASE

```
git merge-base HEAD origin/main
```

Expected: one 40-character commit id. Keep it: this is the expected BASE for all three pushes. If `main` moves between pushes, the BASE of a later push is the new merge base; compare with the output of this command run again.
If different: no output means no shared history with `origin/main`. Stop and tell the orchestrator.

### Step 3: push 1, a first push that adds a skip marker to a test file

Create the file.

```
printf '%s\n' 'import pytest' '' '@pytest.mark.skip(reason="throwaway")' 'def test_throwaway():' '    pass' > tests/test_throwaway_65.py
```

Expected: no output.

Stage it.

```
git add tests/test_throwaway_65.py
```

Expected: no output.

Commit it.

```
git commit -m "Throwaway: add a skip marker (65 check)"
```

Expected: one commit, one new file.

Push the branch.

```
git push -u origin throwaway-65-base-check
```

Expected: the branch is created on `origin`.
Risk: a branch named `throwaway-65-base-check` appears on GitHub and a `socboard verify` run starts. Step 7 removes the branch.

### Step 4: read the run of push 1

Wait about 10 minutes for the run to end, then list the runs of the branch.

```
gh api "repos/andrew-chung-au/socboard/actions/runs?branch=throwaway-65-base-check&per_page=10" --jq '.workflow_runs[] | select(.name == "socboard verify") | [.id, .status, .conclusion, .head_sha] | @tsv'
```

Expected: one line, `status` `completed`, `conclusion` `failure`. Keep the first number (the run id) for the table at the end.
If different: `in_progress` means wait and run it again. `success` is a failure of the check: stop and tell the orchestrator.

In the next command replace RUN-ID-HERE with the run id from the line above (digits only).

```
gh run view RUN-ID-HERE --log
```

Expected, in the lines of the Verify step: `BASE=` followed by the commit id of step 2 and `(merge base with origin/main)`; `FAIL: skip, xfail or focus markers added:` followed by the added marker line; `VERIFY: FAIL`. The output is long: search it for `BASE=`, `FAIL:` and `bad object`.
If different: write what is printed in the table and tell the orchestrator. A message that the argument is not a number means RUN-ID-HERE was left in place.

### Step 5: push 2, a later push that changes no test file

```
git commit --allow-empty -m "Throwaway: a commit with no file change (65 check)"
```

Expected: one commit with no changed file.

```
git push
```

Expected: the branch is updated on `origin`.

Wait about 10 minutes, then list the runs again with the command of step 4. A second line with a new run id appears.

```
gh api "repos/andrew-chung-au/socboard/actions/runs?branch=throwaway-65-base-check&per_page=10" --jq '.workflow_runs[] | select(.name == "socboard verify") | [.id, .status, .conclusion, .head_sha] | @tsv'
```

Expected: the new run has `conclusion` `failure`. In the next command replace RUN-ID-HERE with the new run id (the one whose `head_sha` is the commit just pushed).

```
gh run view RUN-ID-HERE --log
```

Expected: the same `BASE=` line as push 1 (the commit id of step 2), the same `FAIL: skip, xfail or focus markers added:` block, `VERIFY: FAIL`, and no `No test files changed` line.
If different: a `BASE=` line naming the push 1 commit with `(given by BASE)`, and a green run, means the old Verify step ran. Stop and tell the orchestrator.

### Step 6: push 3, a force-push that rewrites the branch tip

Rewrite the tip commit.

```
git commit --amend --allow-empty -m "Throwaway: a rewritten commit (65 check)"
```

Expected: the tip has a new commit id (`--allow-empty` is needed because the tip commit of step 5 has no file change).

Force-push only this branch.

```
git push --force-with-lease origin throwaway-65-base-check
```

Expected: `+` and `(forced update)` in the output.
Risk: this rewrites only `throwaway-65-base-check`. The old tip is no longer reachable from any branch.

Wait about 10 minutes, then list the runs again.

```
gh api "repos/andrew-chung-au/socboard/actions/runs?branch=throwaway-65-base-check&per_page=10" --jq '.workflow_runs[] | select(.name == "socboard verify") | [.id, .status, .conclusion, .head_sha] | @tsv'
```

Expected: a third run, `conclusion` `failure`. In the next command replace RUN-ID-HERE with its run id.

```
gh run view RUN-ID-HERE --log
```

Expected: the same `BASE=` line as before, `FAIL: skip, xfail or focus markers added:`, `VERIFY: FAIL`, and no line containing `bad object` or `fatal`.
If different: a `bad object` line means the old Verify step ran. Stop and tell the orchestrator.

### Step 7: delete the branch

```
git push origin --delete throwaway-65-base-check
```

Expected: `[deleted]` for the branch.

```
git switch -
```

Expected: you are back on the branch you started from.

```
git branch -D throwaway-65-base-check
```

Expected: `Deleted branch throwaway-65-base-check`.

Check that the branch is gone on GitHub.

```
git ls-remote --heads origin throwaway-65-base-check
```

Expected: no output.
If different: run the delete command of this step again, then tell the orchestrator.

## Record the result

Fill in this table, then copy the run ids and BASE lines into the "Real-GitHub check" table of `_docs/decisions/2026-12-29T0000Z-ci-verify-base.md` and commit both files. Results contain no secrets.

| Step | Pass or fail | Run id and BASE line |
|---|---|---|
| 4 (push 1) | | |
| 5 (push 2) | | |
| 6 (push 3) | | |
| 7 (branch deleted) | | |

## Risk

A short-lived branch exists on GitHub between steps 3 and 7 and runs `socboard verify` three times. The force-push rewrites only that branch. Nothing else changes.
