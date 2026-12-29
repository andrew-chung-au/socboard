# Backlog review: #207, #237 and #240 (main at 54eb142)

Read-only check of three old issues against the code, the documents and the decision records. The human approved closing each as not planned on 2026-12-29.

| Issue | Labels | Body hash (equal to the recorded one) | Verdict | Evidence |
|---|---|---|---|---|
| #207 first apply, part A | `approved` | `648e001c02c17af4e12eae725ef8ed456b2cb622b74d68b49f3691f6c3dffcd4` | The work is done and the remaining criteria cannot be met | The task file line 3 reads "Record of a finished run ... Do not run it again". Rows 28 and 30 read "the deployment was removed on 2026-12-03, so this can no longer be checked". |
| #237 deploy script, first deploy | `approved` | `a9508b1e0efdb2198190835dff70174eaa649407b325701e98eae5152cfb4bd3` | Stage (a) merged (#270), the first deploy ran and was recorded, the deployment was removed; the body is no longer true | `terraform/server/deploy_document.tf` line 2 reads "plus two parameters, `digest` and `environment`"; the body reads "No other parameter exists". |
| #240 deploy and teardown runbook | `approved` (2026-11-16T03:44:55Z) | `9d8b00cbb19d1c9657ec544b2d580b1f73cc45752112fba63e6e1e4bbbe9ad33` | The runbook merged (#326) and was rewritten; stage (b) cannot be run | The task file rows read "No result was recorded before the deployment was removed on 2026-12-03". The runbook line 5 reads "The deployment no longer exists." |

## What is true now

- The AWS deployment was removed on 2026-12-03 (`terraform/README.md` line 5, `README.md` line 155). The public demo is the GitHub Pages demo (#393). The follow-up for a production deploy is #363.
- None of the three issues is blocked by an open issue, and none blocks one.
- `_docs/planning/deploy-backlog-proposal.md` and `_docs/planning/deploy-coordination.md`, named in the three bodies, are under `_docs/archive/planning/`.
- #240's body still starts with "Not approved." although the label is set; the body is not changed.

## Not checked

Anything in AWS or on the server. Nothing destructive was run.
