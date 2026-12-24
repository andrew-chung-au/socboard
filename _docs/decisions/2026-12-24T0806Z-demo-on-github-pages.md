# Decision: Publish the mock-mode frontend to GitHub Pages, from `main` only, after `verify`

One file per choice that may be revisited. **Status: approved** (the maintainer approved the groomed text of issue #393, which holds this record, with the `approved` label; copied from its `## Decision record` section).

- **Decision:**
  1. A separate workflow, `demo.yml`, starts when `socboard verify` completes. It goes on only for a successful run of a push to `main` of this repository, and only while that commit is still the newest.
  2. A `build` job with read access runs the repository's code and leaves the site as an artifact. A `deploy` job that alone holds `pages: write` and `id-token: write`, in the Environment `github-pages`, runs one pinned action and no repository code.
  3. The demo is a second build, with the mock on, its own folder, its own checks and a policy that blocks every network call. The production build keeps its checks.
  4. A direct link is served by `404.html`, with status 404.
  5. The human turns Pages on before the merge. There is no on/off variable.
- **Reason:** The app can be tried without an install, and there is no server, secret or stored data to protect. The job that can publish never runs code that a package could have changed. `workflow_run` uses the copy of the workflow on `main`, so a pull request cannot change it.
- **Alternatives:**
  - Start on a push to `main` and run the tests again: it repeats `verify`. The project's rules would also make it a required check in `publish.yml` and `scripts/publish_gate.py`, so a Pages fault would stop image publishing.
  - Follow `socboard publish`: the demo would wait for the Postgres, image and Compose checks, which say nothing about it.
  - A variable like `DEV_DEPLOYS` (#391): that switch exists because the dev server is absent for long periods. Here one setting, made once before the merge, is enough. A variable adds a script, tests and a second place to look.
  - Addresses with `#` (status 200): they would differ from the real app's addresses. One page file per screen (status 200): only works for the cases known at build time.
  - A `gh-pages` branch: needs `contents: write` and puts built files in git.
- **Trade-offs:** Direct links have status 404. If Pages is turned off while the workflow is on, its runs fail until the workflow is disabled too. Two merges close together can skip the older one, which is intended. The workflow cannot run before it is on `main`, so its first run is the first real test.
- **AWS:** no role in `terraform/ci-access/` accepts the new job's token. Each trust compares the whole subject, and they name only `pull_request` and the Environments `infra`, `deploy` and `deploy-prod`; this job's subject ends in `environment:github-pages`.
- **Evidence:** issue [#393](https://github.com/andrew-chung-au/socboard/issues/393) and its `PM:` comment; #235, #238 and #391 for the workflows it follows.
