# Turn on GitHub Pages for the hosted demo, then check the first run

## Purpose

Let the `socboard demo` workflow publish the frontend in mock mode to https://andrew-chung-au.github.io/socboard/, from `main` only. Issue: #393.

## Where to run it

A browser: the repository's settings on github.com as its owner, then the published site. Not here: the agent's sandbox. The agent never changes a repository setting.

## Before you start

1. Check that the pull request for #393 is not merged yet.

Expected: the pull request is open.
If different: the `deploy` job of the first `socboard demo` run has failed, and nothing else is affected. Do steps 1 and 2, then open the newest `socboard demo` run for `main` in the Actions tab, choose "Re-run failed jobs" and go on with step 4. Do this only on the newest run: "Re-run failed jobs" repeats only `deploy` and keeps the earlier answer of `build` that its commit is the newest, so on an older run it could publish an older commit.

## Steps

### Step 1: set the source of Pages (before the merge)

Open Settings, Pages. Under "Build and deployment", set Source to "GitHub Actions".

Expected: the page says that Pages is built with GitHub Actions. Nothing is published yet. If an address is shown, it ends in `/socboard/`.
If different: with another address, such as a custom domain, the demo's files are not found. Stop and tell the orchestrator the address shown.
Risk: the repository can now publish a public site. To undo it, see Risk at the end.

### Step 2: allow only `main` to deploy to the `github-pages` Environment (before the merge)

Open Settings, Environments, `github-pages`. If it is not there, create it with "New environment" and that exact name. Under "Deployment branches and tags", choose "Selected branches and tags" with one rule, the branch `main`.

`VERIFY:` GitHub is expected to create this Environment with this rule in step 1. Record which it was.

Expected: one rule, `main`, and no secret or variable in the Environment.
If different: remove any other rule. If you cannot, stop and tell the orchestrator what is listed.

### Step 3: merge the pull request

Expected: a `socboard verify` run starts for the merge commit on `main`, and a `socboard demo` run starts when it completes. The README's link does not work until that run has ended.
If different: with no `socboard demo` run after `socboard verify` has completed, tell the orchestrator.
Risk: the merge publishes the site. To undo it, see Risk at the end.

### Step 4: check the run

Open the Actions tab, `socboard demo`, and the run for the merge commit.

Expected: the `build` and `deploy` jobs succeeded, and `deploy` names the Environment `github-pages`.
If different: with `deploy` failed, check steps 1 and 2. If this is still the newest `socboard demo` run for `main`, choose "Re-run failed jobs" once; if not, look at the newest one instead and never re-run the older one's failed jobs (the reason is under "Before you start"). With `deploy` skipped, a newer commit was on `main`: look at the run for that commit. Anything else: stop and send the orchestrator the link to the run.

### Step 5: check the site as an Analyst

Open https://andrew-chung-au.github.io/socboard/ and sign in with the `analyst-a` account listed on the page. Then open `/socboard/cases/C-1001` on the same site in the same tab, and reload it.

Expected: the sign-in page shows the demo notice above the accounts. The queue opens after signing in, with the badge "MOCK" in the header. The case is shown again after the reload.
If different: write down what is shown and tell the orchestrator.

### Step 6: check the site as a Lead

Choose "Log out", then sign in in the same tab with the `lead` account listed on the page. Open "Closed" and any case in it.

Expected: the case shows its audit trail.
If different: write down what is shown and tell the orchestrator.

### Step 7: check that a pull request publishes nothing (on the next pull request)

Open the `socboard demo` run that starts after `socboard verify` has completed for the next pull request.

Expected: both jobs are skipped.
If different: disable the workflow (see Risk) and tell the orchestrator at once.

## Record the result

Write pass or fail for each step. Commit this file with the result so a later run can compare. Results contain no secrets either.

| Step | Pass or fail | Output or note |
|---|---|---|
| 1 | pass | 2026-12-24: the settings page shows the GitHub Actions view and no custom domain. Done after the merge, before the first demo run started |
| 2 (`VERIFY:` was the Environment already there, with the rule?) | pass | 2026-12-24: one rule, `main`; no secret and no variable. Not recorded: whether GitHub had created it |
| 3 | pass | Merged as 1ab7c49 (pull request 398) |
| 4 | pass | Run 51611544591: `build` and `deploy` succeeded; the deployment is recorded under `github-pages` |
| 5 | not done yet | Put off by the human on 2026-12-24 |
| 6 | not done yet | Put off by the human on 2026-12-24 |
| 7 | not done yet | Checked on the pull request for #394 |

## Risk

The site is public. It holds made-up data and the demo accounts of mock mode, which mean nothing on a deployed system, and no secret. To stop it: in the Actions tab, open `socboard demo` and choose "Disable workflow" in its menu; then unpublish the site under Settings, Pages. Do both, in that order: with Pages off and the workflow on, every run fails.
