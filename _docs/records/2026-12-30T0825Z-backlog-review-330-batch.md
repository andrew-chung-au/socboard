# Backlog review: #330, #307, #239, #254, #363 and #301 (main at 3f6b8f7)

Read-only check of six open issues against the code, the documents and the decision records. The human approved closing each as not planned on 2026-12-30.

| Issue | Labels | Body hash (equal to the recorded one) | Verdict | Evidence |
|---|---|---|---|---|
| #330 read-only check menu and agent role | none | `9e6cf68365d5f8907122f2af3e5b79fbf9b8d1d0158094def193a2fba593e03d` (none recorded) | The server it inspects was removed | `socboard-inspect` is in no file under `terraform/`, `_docs/` or `README.md`. `terraform/README.md` line 5 reads "Torn down on 2026-12-03. Every part below was destroyed". |
| #307 plan-log backstop check | none | `3b20c8775caf79ce641a322464e3a0d1a235336f07bf8ba67586f5f75a2238fc` (none recorded) | It guards the log of a plan job that cannot assume its role | `.github/workflows/terraform-plan.yml` lines 70 and 80 use `AWS_PLAN_ROLE_ID` and `AWS_PLAN_ROLE_ARN`. The role was destroyed with `ci-access/` (`terraform/README.md` line 5). |
| #239 [outline] apply from CI for the server part | none | `2dc710c797fe66ef6c1e9673f873feca902d335c4eeaa181c7f740f814254f22` (none recorded) | An ungroomed outline for an apply role and a server that no longer exist | No workflow applies Terraform. #240, which it blocks, was closed as not planned on 2026-12-29. |
| #254 Terraform README steps format | none | `648ef663184290c8042bebe483dcdaa1836ea36192226e6279e04b99fe4c9105` (recorded, equal) | Obsolete in its main purpose | The 2026-11-17 claim left no branch or pull request. `terraform/README.md` was last edited on 2026-12-03 (`1c70d89`) for the teardown note. Its criteria describe a maintainer mid-apply in a live account. |
| #363 prod live checks of #267 and #269 | none | `78e6284c581e7d0071ce6f0da1ad6aa3752f2e075da393f36233b2968bcb1b7a` (none recorded) | Every check needs the removed prod server or a dev record that does not exist | `_human-tasks/2026-11-17T0030Z-human-task-267-engineer-first-prod-deploy.md` line 363 (row 14) and `_human-tasks/2026-11-16T0332Z-human-task-269-engineer-promote-and-rollback.md` lines 320 and 321 (rows 5a, 5b) read "No result was recorded before the deployment was removed on 2026-12-03, so this can no longer be checked." Rows 11 to 13 (lines 360 to 362) need a prod or dev instance. Rows 6a and 6c (lines 322 and 324) need a `deploy-record-dev` artifact (`.github/workflows/promote-prod.yml` lines 3 to 6); the repository's 20 newest artifacts hold none, and `tests/test_ci_promote.py` line 222 shows `resolve` then refuses with "there is no dev deploy record to promote" (`scripts/ci_promote.py` line 166), not the refusal row 6a expects. |
| #301 O16 observability on dev | `approved` | `2a7b91321c8707197333fd56fd29cccbdf7d7cd5ba546b2107f6775f430ecd28` (recorded, equal) | The dev server it would run on was removed | The body reads "the server's free memory with dev (and prod, if it runs) up" and "a Grafana a reviewer can see" on dev. `_docs/reference/operations.md` line 140 reads "The server it deployed to was torn down on 2026-12-03". `README.md` line 175 reads "The observability stack runs in CI and locally, and the on-call drill ran in CI. Neither ever ran on the deployed server." |

## What is true now

- The AWS deployment was removed on 2026-12-03 (`terraform/README.md` line 5, `README.md` line 155). The runbook `_docs/runbooks/deploy-and-teardown.md` line 5 reads "The deployment no longer exists."
- What replaced each issue:
  - #363 and #301: the evidence is the committed record. The observability screenshots, the CI proof of the shared trace id and the on-call drill are linked from `README.md` line 140, with the local run steps in `_docs/reference/operations.md`, section "Observability" (line 43). The public demo is the GitHub Pages demo (#393).
  - #330, #307, #239: no server, role or apply workflow exists. If a server is rebuilt, they should be filed again and sized against what then runs.
  - #254: the format and default rules can be reused through #252.
- #301's other premises are gone too: its dependencies #292 and #294 are closed, and the first deploy (#237, closed not planned) ran on a server that no longer exists. The unauthenticated-UI refusal case has nothing to run against; the local stack binds `127.0.0.1` only (`_docs/reference/operations.md` line 45).
- None of the six blocks an open issue. #254 is named by #253, which stays open and is blocked by #252.
- #300 is not in this record: part of it is still buildable without a deployment.

## Not checked

Anything in AWS or on the server. The repository's variables and secrets (HTTP 403), so the value of `DEV_DEPLOYS` was not read. Terraform (not installed). No test was run; nothing destructive was run.
