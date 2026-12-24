"""The workflow that publishes the hosted demo (#393), checked from its text. Nothing here runs Actions.

The rules hold on the real file, and each one refuses a broken copy. The `id-token: write` rule for this file
is in test_terraform_plan_workflow.py (DEPLOY_EXCEPTIONS).
"""

import os
import re
import subprocess
from pathlib import Path

import pytest
import yaml

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"
DEMO = "demo.yml"
PINS = [
    "actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1",  # v7.0.1
    "actions/setup-node@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce",  # v7.2.0
    "oven-sh/setup-bun@0c5077e51419868618aeaa5fe8019c62421857d6",  # v2.2.0
    "actions/upload-pages-artifact@184611a949513b20f61dfa428290541c8711cfdf",  # v5.0.1
]
DEPLOY_PIN = "actions/deploy-pages@368f82528645a54fb793d4d04e342629a3f51346"  # v5.0.1
CONDITION = (
    "github.event.workflow_run.conclusion == 'success' && "
    "github.event.workflow_run.event == 'push' && "
    "github.event.workflow_run.head_branch == 'main' && "
    "github.event.workflow_run.head_repository.full_name == github.repository"
)
TESTED_COMMIT = "${{ github.event.workflow_run.head_sha }}"


def demo_text():
    return (WORKFLOWS / DEMO).read_text(encoding="utf-8")


def problems(text):
    doc = yaml.safe_load(text)
    found = []

    def rule(holds, message):
        if not holds:
            found.append(message)

    # PyYAML reads the key `on` as True.
    trigger = {"workflow_run": {"workflows": ["socboard verify"], "types": ["completed"]}}
    rule(doc.get(True) == trigger, "the only trigger is not 'socboard verify' completed")
    rule(doc.get("permissions") == {"contents": "read"}, "the default permissions are not contents: read")
    rule(doc.get("defaults") == {"run": {"shell": "bash"}}, "scripts do not run in bash with pipefail")
    rule("secrets" not in yaml.safe_dump(doc), "a secret is named")
    lines = [line for line in text.splitlines() if "uses:" in line]
    rule(all(re.search(r"@[0-9a-f]{40} # v\d+\.\d+\.\d+$", line) for line in lines), "an action has no commit or no version comment")
    jobs = doc["jobs"]
    if set(jobs) != {"build", "deploy"}:
        return [*found, f"jobs are {sorted(jobs)}, not build and deploy"]

    build = jobs["build"]
    steps = build["steps"]
    rule(" ".join(str(build.get("if")).split()) == CONDITION, "the build job's condition is not the four checks")
    rule("permissions" not in build, "the build job has permissions of its own")
    rule("environment" not in build, "the build job names an Environment")
    rule([step["uses"] for step in steps if "uses" in step] == PINS, "the build job's actions are not the pinned ones")
    rule(steps[0].get("with") == {"ref": TESTED_COMMIT, "persist-credentials": False}, "the tested commit is not what is checked out")
    rule([step["run"] for step in steps if "run" in step][:-1] == ["make frontend-install", "make demo-build"], "the build steps differ")
    uploads = [step.get("with") for step in steps if step.get("uses") == PINS[-1]]
    rule(uploads == [{"path": "dist/demo"}], "something other than dist/demo is uploaded")
    last = steps[-1]
    rule(last.get("id") == "newest", "the check for the newest commit is not the last step")
    rule(last.get("env") == {"GH_TOKEN": "${{ github.token }}", "SHA": TESTED_COMMIT}, "the newest check has another environment")
    rule("${{" not in last.get("run", ""), "an expression is written into a script")
    rule(build.get("outputs") == {"newest": "${{ steps.newest.outputs.newest }}"}, "the newest check is not the job's output")

    deploy = jobs["deploy"]
    rule(deploy.get("needs") == "build", "the deploy job does not wait for build")
    rule(deploy.get("if") == "needs.build.outputs.newest == 'true'", "the deploy job runs for an older commit")
    rule(deploy.get("environment") == "github-pages", "the deploy job does not name github-pages")
    rule(deploy.get("permissions") == {"pages": "write", "id-token": "write"}, "the deploy job's permissions differ")
    rule(deploy.get("steps") == [{"uses": DEPLOY_PIN}], "the deploy job runs something other than deploy-pages")
    rule(deploy.get("concurrency") == {"group": "demo-pages", "cancel-in-progress": False}, "deploys can overlap or be cancelled")
    return found


def test_the_demo_workflow_passes_its_rules():
    assert problems(demo_text()) == []


# id: (text to replace, its replacement, the problem reported)
BROKEN = {
    "a push trigger added": ("on:\n", "on:\n  push:\n", "the only trigger"),
    "a pull_request trigger added": ("on:\n", "on:\n  pull_request:\n", "the only trigger"),
    "started by hand": ("on:\n", "on:\n  workflow_dispatch:\n", "the only trigger"),
    "another workflow": ("- socboard verify", "- socboard publish", "the only trigger"),
    "started before verify ends": ("types: [completed]", "types: [requested]", "the only trigger"),
    "a failed verify": ("conclusion == 'success'", "conclusion != 'success'", "the four checks"),
    "a pull request's run": ("github.event.workflow_run.event == 'push' &&", "", "the four checks"),
    "another branch": ("github.event.workflow_run.head_branch == 'main' &&", "", "the four checks"),
    "a fork": (" &&\n      github.event.workflow_run.head_repository.full_name == github.repository", "", "the four checks"),
    "any one check is enough": ("== 'success' &&", "== 'success' ||", "the four checks"),
    "write at workflow level": ("permissions:\n  contents: read", "permissions:\n  contents: write", "default permissions"),
    "Pages rights at workflow level": ("  contents: read\n", "  contents: read\n  pages: write\n", "default permissions"),
    "write in the build job": ("  build:\n", "  build:\n    permissions:\n      contents: write\n", "permissions of its own"),
    "the Environment on build": ("  build:\n", "  build:\n    environment: github-pages\n", "names an Environment"),
    "another write in deploy": ("      pages: write\n", "      pages: write\n      contents: write\n", "permissions differ"),
    "no Environment": ("    environment: github-pages\n", "", "does not name github-pages"),
    "another Environment": ("environment: github-pages", "environment: deploy", "does not name github-pages"),
    "deploy does not wait": ("    needs: build\n", "", "does not wait"),
    "an older commit published": ("    if: needs.build.outputs.newest == 'true'\n", "", "an older commit"),
    "repository code in deploy": ("    steps:\n      - uses: actions/deploy", "    steps:\n      - run: make x\n      - uses: actions/deploy", "other than deploy-pages"),
    "another action in deploy": ("actions/deploy-pages@", "actions/other@", "other than deploy-pages"),
    "deploys can be cancelled": ("cancel-in-progress: false", "cancel-in-progress: true", "overlap or be cancelled"),
    "an action by tag": ("@8fccf151e3ba8038c300f83b40c8fd1e94f9c5ce", "@v7", "no commit"),
    "an action at another commit": ("setup-bun@0c50", "setup-bun@0c51", "not the pinned ones"),
    "a secret": ("${{ github.token }}", "${{ secrets.PAGES_TOKEN }}", "a secret is named"),
    "main instead of the tested commit": ("ref: ${{ github.event.workflow_run.head_sha }}", "ref: main", "the tested commit"),
    "the token kept on disk": ("persist-credentials: false", "persist-credentials: true", "the tested commit"),
    "another folder uploaded": ("path: dist/demo", "path: .", "other than dist/demo"),
    "the newest check compares another commit": ("SHA: ${{ github.event.workflow_run.head_sha }}", "SHA: ${{ github.sha }}", "another environment"),
    "the newest output is fixed": ("newest: ${{ steps.newest.outputs.newest }}", 'newest: "true"', "not the job's output"),
    "a third job": ("jobs:\n", "jobs:\n  other:\n    runs-on: ubuntu-latest\n    steps: []\n", "not build and deploy"),
}


@pytest.mark.parametrize("case", BROKEN)
def test_a_broken_demo_workflow_is_refused(case):
    old, new, problem = BROKEN[case]
    text = demo_text()
    assert old in text
    found = problems(text.replace(old, new, 1))
    assert any(problem in message for message in found), found


@pytest.mark.parametrize(
    ("main_head", "gh_exit", "returncode", "output"),
    [("a" * 40, 0, 0, "newest=true\n"), ("b" * 40, 0, 0, "newest=false\n"), ("", 1, 1, "")],
    ids=["still the newest", "a newer commit on main", "GitHub does not answer"],
)
def test_the_newest_check_compares_main_with_the_tested_commit(tmp_path, main_head, gh_exit, returncode, output):
    script = yaml.safe_load(demo_text())["jobs"]["build"]["steps"][-1]["run"]
    gh = tmp_path / "gh"
    gh.write_text(f'#!/bin/sh\n[ "$2" = "repos/o/r/commits/main" ] && echo "{main_head}"\nexit {gh_exit}\n', encoding="utf-8")
    gh.chmod(0o755)
    files = {"GITHUB_OUTPUT": str(tmp_path / "output"), "GITHUB_STEP_SUMMARY": str(tmp_path / "summary")}
    for path in files.values():
        Path(path).touch()
    env = {"PATH": f"{tmp_path}{os.pathsep}{os.environ['PATH']}", "GITHUB_REPOSITORY": "o/r", "SHA": "a" * 40, **files}
    # The command line GitHub uses for `shell: bash`.
    done = subprocess.run(["bash", "--noprofile", "--norc", "-eo", "pipefail", "-c", script], env=env, capture_output=True, timeout=60)
    assert done.returncode == returncode
    assert (tmp_path / "output").read_text(encoding="utf-8") == output


def writes_pages(text):
    """True when the workflow, or a job in it, may write Pages."""
    doc = yaml.safe_load(text)
    grants = [doc.get("permissions")] + [job.get("permissions") for job in doc["jobs"].values()]
    return any(grant == "write-all" or (isinstance(grant, dict) and grant.get("pages") == "write") for grant in grants)


def test_no_other_workflow_may_write_pages():
    files = [path for path in WORKFLOWS.iterdir() if path.suffix in (".yml", ".yaml")]
    assert {path.name for path in files if writes_pages(path.read_text(encoding="utf-8"))} == {DEMO}


@pytest.mark.parametrize(
    "text",
    [
        "on: push\npermissions: {pages: write}\njobs: {a: {steps: []}}\n",
        "on: push\npermissions: {contents: read}\njobs: {a: {permissions: {pages: write}, steps: []}}\n",
        "on: push\npermissions: write-all\njobs: {a: {steps: []}}\n",
        "on: push\njobs: {a: {permissions: write-all, steps: []}}\n",
    ],
)
def test_a_pages_grant_is_seen_at_both_levels(text):
    assert writes_pages(text)
