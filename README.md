# SOCBoard

[![verify](https://github.com/andrew-chung-au/socboard/actions/workflows/verify.yml/badge.svg?branch=main)](https://github.com/andrew-chung-au/socboard/actions/workflows/verify.yml)
[![compose](https://github.com/andrew-chung-au/socboard/actions/workflows/compose.yml/badge.svg?branch=main)](https://github.com/andrew-chung-au/socboard/actions/workflows/compose.yml)
[![postgres](https://github.com/andrew-chung-au/socboard/actions/workflows/postgres.yml/badge.svg?branch=main)](https://github.com/andrew-chung-au/socboard/actions/workflows/postgres.yml)
[![image](https://github.com/andrew-chung-au/socboard/actions/workflows/image.yml/badge.svg?branch=main)](https://github.com/andrew-chung-au/socboard/actions/workflows/image.yml)
[![publish](https://github.com/andrew-chung-au/socboard/actions/workflows/publish.yml/badge.svg?branch=main)](https://github.com/andrew-chung-au/socboard/actions/workflows/publish.yml)

SOCBoard is an alert triage case manager for a security operations centre (SOC). Alerts arrive through an API, get a severity from fixed rules, and appear in a shared queue. Analysts claim a case, investigate it and close it with a reason, and every step goes into an append-only audit trail.

It is a full-stack project taken from specification to production: React + TypeScript frontend, FastAPI backend, Postgres, a container image, Terraform for AWS, CI/CD with a manual promotion to prod, OpenTelemetry observability, an alert on user impact, and an on-call agent that opens a pull request when that alert fires. It was built by a team of AI agents (PM, Software Engineer, QA and an orchestrator) working from a public issue tracker, with me as the human who writes the spec, approves the work and applies anything that touches the cloud account.

All data is synthetic. There is no machine learning in the critical path, so every severity and every status change can be explained and tested.

These pictures are from the [local demo](#try-it), with sample data and sample severities.

The open queue, most severe first:

![The open queue, signed in as an Analyst: 12 open cases in a table with severity, title, type, asset, age, owner and status. Two are Critical, three High, four Medium and three Low, and one title contains a script tag shown as plain text.](_docs/evidence/ui/2026-12-24/queue.png)

A case being investigated:

![Case C-1001, "Ransomware binary executed on finance file server": Critical, Investigating, owned by Ana Alvarez. The page shows the alert with its severity rule and description, one note, a box to add a note, and the actions, of which only "Close case" is enabled.](_docs/evidence/ui/2026-12-24/case.png)

Three more: [the close dialog, which needs a reason](_docs/evidence/ui/2026-12-24/close-case-dialog.png), [the closed cases with their reasons](_docs/evidence/ui/2026-12-24/closed-cases.png) and [a closed case with its audit trail](_docs/evidence/ui/2026-12-24/audit-trail.png).

## Try it

The AWS deployment was removed on 2026-12-03. Each way below says what it needs.

| You have | Do this |
|---|---|
| A browser and nothing else | Open the [hosted demo](https://andrew-chung-au.github.io/socboard/) and sign in with an account listed on its sign-in page. It has no backend and keeps nothing: a reload starts again. Or read the [evidence](#evidence): CI runs, pull requests, screenshots and records. |
| Python 3.12, uv, bun and make | The local demo below: the real frontend with an in-memory mock backend and built-in demo sign-ins. |
| Docker | `make compose-up`: Postgres, the app and a proxy with one command, with its own generated secrets. |
| An AWS account | [Reproduce the deployment](#reproduce-the-deployment) with Terraform. |

**Local demo (no configuration):**

```sh
make install         # once: Python and frontend packages
make frontend-start  # http://127.0.0.1:5173/, mock mode
make frontend-stop   # when finished
```

The three demo sign-ins (an Analyst, a second Analyst and a Lead) are listed in [development](_docs/reference/development.md#local-demo-no-configuration). They work only in mock mode and mean nothing on a deployed system. A new alert arrives every 20 seconds.

**Real backend, no Docker:** set five environment variables in your shell (`SOCBOARD_TOKEN_SECRET`, `SOCBOARD_SEED_PASSWORD_ANALYST_A`, `SOCBOARD_SEED_PASSWORD_ANALYST_B`, `SOCBOARD_SEED_PASSWORD_LEAD` and `SOCBOARD_INGEST_API_KEY`; what each must hold is in [configuration](_docs/reference/configuration.md)), then `make run` migrates, seeds and starts the backend and frontend, and `make stop` stops them. Details: [development](_docs/reference/development.md).

## What it does

### Problem

Small security teams receive alerts from many sources: failed logins, malware detections, unusual network traffic. Without a shared system, alerts sit in inboxes, chat threads and spreadsheets. This causes three problems:

- Nobody knows who owns an alert. Two analysts investigate the same one, or nobody does.
- There is no record of what happened. When an alert is closed, there is no trace of who decided what, or why.
- Priority is inconsistent. Each analyst judges severity differently, so urgent alerts wait behind noisy ones.

### Solution

SOCBoard gives every alert one owner, one consistent severity and one recorded history. Alerts come in through an API, a fixed rule set scores them, and analysts work them through a defined workflow.

### Users

- Analyst: works the queue, adds notes, moves cases through the workflow.
- Lead: reviews the queue and the closed cases, and reads the audit trail.

### Core functionality

1. Ingest: alerts come in through the API with a source, type, affected asset and timestamp.
2. Score: a fixed rule set assigns severity from alert type and asset criticality.
3. Queue: analysts see open alerts sorted by severity and age.
4. Triage: an analyst claims an alert, adds notes and moves it through the workflow.
5. Audit: every status change, assignment and note records who, what and when.

### Case workflow

New → Investigating → Closed, with a required closing reason (for example true positive, false positive or duplicate). A blocked transition, such as closing a New alert without investigating it, returns a clear error and is never silently allowed.

### Expected behavior

- A new alert appears in the queue within 5 seconds with a severity. This is the product's one promise, and an [alert](observability/alerts/queue_latency.yml) is defined for it.
- An alert can have only one owner at a time.
- Closing a case requires a reason.
- The audit trail for a case can be read in order, start to finish.
- Alert text is untrusted input: it is escaped when shown and never treated as instructions.

### Severity rules

Severity comes from a fixed table of alert type and asset criticality (`socboard/scoring.py`). The same inputs always give the same severity and the same rule text.

| Type | Low | Medium | High | Critical |
|---|---|---|---|---|
| failed_login | Low | Low | Medium | High |
| malware_detection | Medium | High | Critical | Critical |
| unusual_network_traffic | Low | Medium | High | High |

- An alert type that is not in the table gets Medium (rule `unknown type, default -> Medium`). An asset that is not in the inventory is scored as criticality Medium.
- Matching is exact and case-sensitive, with no trimming, for both the alert type and the asset name.
- Asset criticality comes from the seeded inventory (`make seed`, after `make migrate`).

The full product description is in [`_docs/specs.md`](_docs/specs.md).

## Engineering highlights

Each point links to where it can be checked. The points about AWS and deploys describe the deployment of 2026-11-16 to 2026-12-03 and the code that builds it.

- **Tamper-evident audit trail.** Postgres triggers refuse an update, delete, id reuse or truncate of the audit table, and the application's database role cannot switch them off. [Compose stack](_docs/reference/operations.md#compose-stack), [data model decision](_docs/decisions/2026-11-12T0834Z-data-model.md).
- **Security by default.** Signed stateless tokens and scrypt password hashes, login and ingest rate limits, a deployed mode that refuses to start with a weak or missing secret, and no secret in the repository, the image, the bundle or Terraform state. [Configuration](_docs/reference/configuration.md), [deploy decision](_docs/decisions/2026-11-13T2156Z-deploy.md).
- **Testing at four levels.** More than 3,000 Python tests, the frontend's Vitest tests, Postgres integration tests, and user journeys plus a Playwright browser test against the real Compose stack. A check fails the build if a test is deleted or weakened, and the OpenAPI contract is validated. [Workflows](.github/workflows/).
- **Infrastructure as code.** Terraform in four parts (state bucket, CI access, IAM and budgets, server), checked offline with `terraform test` on a mock provider. A plan runs on pull requests that change the server's Terraform. [`terraform/README.md`](terraform/README.md).
- **No long-lived cloud keys.** GitHub Actions reaches AWS through OIDC with three narrow roles (plan, apply, deploy). CI cannot widen its own permissions; a person applies the access definitions. [Decision](_docs/decisions/2026-11-14T0928Z-ci-oidc-roles.md).
- **Deploy by digest, with a rollback path.** A green `main` is published to the container registry. A published `main` is deployed to dev only while the repository variable `DEV_DEPLOYS` is `on`, and a digest dev has run is promoted to prod by hand after an approval. The deploy script proves the new image as a candidate before a short-outage swap and restores the previous one if the check fails. [Deploy to dev](_docs/reference/operations.md#deploy-to-dev), [promote to prod](_docs/reference/operations.md#promote-to-prod).
- **Observability tied to user impact.** The app emits a trace, structured logs and a metric that share one trace id, with no alert text or secret in any signal. CI proves the shared id in Tempo, Loki and Prometheus exemplars and searches all stores for planted canary secrets. One alert, `QueueLatencyOverSLO`, fires when the 95th percentile of time-to-queue exceeds 5 seconds, with `promtool` tests. [Contract](observability/CONTRACT.md), [alert](observability/alerts/queue_latency.yml), [setup and evidence](_docs/reference/operations.md#observability).
- **An on-call agent, with limits.** In a recorded drill a planted defect made the alert fire, an agent read the incident bundle and opened a draft pull request with a fix and a failing-then-passing test. The agent runs read-only, hands back a patch, and a separate job with no model key checks it with a guard taken from `main`. It never merges. [Drill](_docs/reference/operations.md#on-call-drill), [mandate](observability/oncall/MANDATE.md).

```mermaid
flowchart LR
  Browser --> Caddy
  subgraph Server["AWS, 2026-11-16 to 2026-12-03: one EC2 server, dev and prod stacks"]
    Caddy --> App["FastAPI app + built React site"]
    App --> PG[("Postgres 16")]
  end
  GH["GitHub Actions"] -->|"OIDC, image digest"| SSM["Systems Manager document"] --> Server
  subgraph Obs["Observability stack (runs in CI and locally only)"]
    Collector --> Tempo & Loki & Prometheus
    Prometheus --> Alertmanager --> Agent["On-call agent: draft PR"]
    Tempo & Loki & Prometheus --> Grafana
  end
  App -->|OTLP| Collector
```

## Evidence

- **Tracker:** over 145 issues (over 110 closed) with acceptance criteria, filed from an [intake template](.github/ISSUE_TEMPLATE/intake.yml). Agents comment as `PM:`, `Engineer:`, `QA:` and `Orchestrator:`. See [#234](https://github.com/andrew-chung-au/socboard/issues/234) for a finished issue with grooming, two QA failures and the final pass. Over 200 merged pull requests.
- **CI:** the [Actions tab](https://github.com/andrew-chung-au/socboard/actions). Every pull request runs the full tests, the Postgres tests, the image build and the Compose stack with a browser test.
- **Deploys:** the first deploy from CI, [run 43979237337](https://github.com/andrew-chung-au/socboard/actions/runs/43979237337) (2026-11-16), and the first promotion to prod, [run 44001761105](https://github.com/andrew-chung-au/socboard/actions/runs/44001761105) (2026-11-17), with the recorded results in the [dev deploy](_human-tasks/2026-11-15T2100Z-human-task-238-engineer-deploy-dev-workflow.md#record-the-result) and [promote](_human-tasks/2026-11-16T0332Z-human-task-269-engineer-promote-and-rollback.md#record-the-result) task files. The last dev deploy record (digest, tag, revision and run) is committed [here](_docs/evidence/deploy/deploy-record-dev.json).
- **Interface:** [five pictures of the local demo](_docs/evidence/ui/2026-12-24/), taken in mock mode on 2026-12-24.
- **Observability:** [dashboard, trace and log screenshots](_docs/evidence/observability/2026-11-17/), the [CI proof of the shared trace id](https://github.com/andrew-chung-au/socboard/actions/runs/44016640671), and the [on-call drill record](_docs/evidence/observability/2026-11-17-oncall-drill/README.md) with the agent's [pull request #381](https://github.com/andrew-chung-au/socboard/pull/381).
- **Timeline of checks on real systems, with two incidents and how they were handled:** [deploy evidence timeline](_docs/records/2026-11-16T0000Z-measure-planning-deploy-evidence-timeline.md).

## How it was built

A human-written spec ([`_docs/specs.md`](_docs/specs.md)) becomes a public backlog. Agents work it in a loop: the PM grooms an issue with acceptance criteria, the Software Engineer implements it, and QA verifies it in a fresh session that does not share the author's context. I approve each issue and each protected change, review every diff and apply every step that touches the cloud account.

- **Instructions:** [`AGENTS.md`](AGENTS.md) is the file every agent reads first, and it points to the [process](_docs/agent-kit/process.md), the [role files](_docs/agent-kit/team/) and the [decision records](_docs/decisions/).
- **Guardrails:** git hooks refuse secrets, broad staging and unapproved changes to protected files; the verification gate catches weakened tests; agents cannot push to `main` or apply Terraform.
- **Tool-agnostic:** the same team definitions exist for [Claude Code](.claude/agents) and [OpenCode](.opencode/agents), with working rules for Kiro in [`.kiro/steering/`](.kiro/steering/).
- **The kit:** the process comes from my own [agent-kit](https://github.com/andrew-chung-au/agent-kit) (version 1.10 with local changes, recorded in [`agent-kit.conf`](agent-kit.conf)).
- **Archive of the work:** [session summaries](_session-summaries/) (one per agent session), [human tasks](_human-tasks/) (the step-by-step instructions I followed for cloud changes, with recorded results) and [records](_docs/records/) (measurements and sweeps). They are dated working records, written as the project went.

## Reproduce the deployment

My deployment ran from 2026-11-16 and was torn down on 2026-12-03; the Terraform is the repeatable part. A new apply creates a new Elastic IP, so the public address is new; `terraform output hostname` prints it.

1. Read the [Terraform README](terraform/README.md). It covers the four parts in apply order (`state/`, `ci-access/`, `iam-and-budgets/`, `server/`), what each needs, and the teardown order.
2. Follow the [deploy and teardown runbook](_docs/runbooks/deploy-and-teardown.md) for the first deploy, credentials, rollback, restore from a snapshot and a check that nothing still bills.
3. Budget notifications at 50, 80 and 100 percent are part of the Terraform, so a forgotten stack does not bill silently.

An AWS account and a GitHub repository of your own are needed. IAM and budgets are applied by a person, never by CI.

## Roadmap and known limits

**Planned**

- Reassigning a case to another analyst, as a Lead ([#394](https://github.com/andrew-chung-au/socboard/issues/394)).
- A LangGraph step that suggests a severity and a summary for an analyst to confirm. It is advisory only and never in the scoring path.
- n8n workflows for intake and escalation.
- An MCP server for querying cases and checking a vulnerability tracker for known exposures.

**Deliberate limits**

- Real log sources, real customer data and automated response actions are out of scope. The on-call agent acts on SOCBoard's own latency alert, not on security alerts, and only opens a pull request.
- The deployment is designed as one server, one region and one database, with no high availability. Dev and prod are two Compose stacks on the same server.
- The observability stack runs in CI and locally, and the on-call drill ran in CI. Neither ever ran on the deployed server.
- Login and ingest rate limits live in the process, assume one worker and reset on restart.
- The observability stores are in memory: a restart starts empty.
- Rollback is the promote workflow with an earlier digest. Which promote, rollback and refusal runs have been recorded is in the [promote task file](_human-tasks/2026-11-16T0332Z-human-task-269-engineer-promote-and-rollback.md).

## Documentation map

| Where | What |
|---|---|
| [`_docs/specs.md`](_docs/specs.md) | The product specification |
| [`_docs/reference/`](_docs/reference/) | [Configuration](_docs/reference/configuration.md), [development](_docs/reference/development.md), [operations](_docs/reference/operations.md) |
| [`_docs/decisions/`](_docs/decisions/) | One record per decision, with reasons and alternatives (`make decisions` lists their status) |
| [`_docs/runbooks/`](_docs/runbooks/) | Deploy, roll back, restore, tear down |
| [`_docs/planning/`](_docs/planning/) | Roadmaps for the core, deploy and DevOps phases |
| [`terraform/`](terraform/README.md), [`observability/`](observability/CONTRACT.md) | Infrastructure and the signal contract |
| [`_docs/index.md`](_docs/index.md) | Index of every document type and where it lives |

Licence: [MIT](LICENSE).
