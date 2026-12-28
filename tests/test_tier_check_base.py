"""The BASE default of `_docs/agent-kit/scripts/check-tier.sh` (#404).

Each test builds a throwaway git repository in a temporary folder, copies the real `check-tier.sh`
and `lib.sh` into it, writes an `agent-kit.conf` whose `LIGHT_ALLOWED` is `docs/*`, and runs
`check-tier.sh` there. Most tests use the `repo` fixture, which has a local bare repository as
`origin`; `test_no_remote` and `test_standard_and_heavy_are_unchanged` have no remote at all.
Nothing here needs the network or Docker. Only `test_this_repository_clone` clones this
checkout (into the temporary folder); it adds one commit on top of the checkout's HEAD that holds
the current `check-tier.sh`, `lib.sh` and the test's `agent-kit.conf`, sets that clone's
`origin/main` to that commit, and does not change this working tree. It fails when the clone fails.
"""

import os
import re
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

ROOT = Path(__file__).resolve().parents[1]
KIT_SCRIPTS = ROOT / "_docs" / "agent-kit" / "scripts"
SCRIPT = "_docs/agent-kit/scripts/check-tier.sh"
OLD_SCRIPT = "_docs/agent-kit/scripts/check_tier_old.sh"
# The commit that holds the script as it was before #404.
BEFORE_COMMIT = "cf1e16d3453e72ff294dec8e41671d6c0943e164"
ZERO = "0" * 40

CONF = "LIGHT_ALLOWED=( 'docs/*' )\n"

ESCALATE_MSG = "tier-check: these paths are always at least Standard:"
FAIL_MSG = "tier-check: FAIL."
FETCH_HINT = "git fetch origin main"
BASE_HINT = "BASE=<commit>"


def git(cwd, *args, check=True):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(cwd), GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=check, capture_output=True, text=True
    )


def sha(repo, rev="HEAD"):
    return git(repo, "rev-parse", rev).stdout.strip()


def commit_all(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return sha(repo)


def init_repo(path):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "user.name", "Test")
    git(path, "config", "commit.gpgsign", "false")
    scripts = path / "_docs" / "agent-kit" / "scripts"
    scripts.mkdir(parents=True)
    for name in ("check-tier.sh", "lib.sh"):
        (scripts / name).write_bytes((KIT_SCRIPTS / name).read_bytes())
    (path / "agent-kit.conf").write_text(CONF)
    (path / "docs").mkdir()
    (path / "docs" / "a.md").write_text("a\n")
    (path / "Makefile").write_text("all:\n")


@pytest.fixture
def repo(tmp_path):
    """A repository on `main`, level with `origin/main`, with `origin` a local bare repository."""
    origin = tmp_path / "origin.git"
    origin.mkdir()
    git(origin, "init", "-q", "--bare", "-b", "main")
    work = tmp_path / "work"
    init_repo(work)
    git(work, "remote", "add", "origin", str(origin))
    commit_all(work, "initial")
    git(work, "push", "-q", "-u", "origin", "main")
    return work


def run_check(repo, *args, script=SCRIPT, tier="light"):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = str(repo)
    p = subprocess.run(
        ["bash", script, tier, *args],
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        capture_output=True,
        text=True,
    )
    return SimpleNamespace(code=p.returncode, out=p.stdout, err=p.stderr, both=p.stdout + p.stderr)


def old_script_text():
    """The script before #404, or None when the history here does not hold that commit."""
    p = subprocess.run(
        ["git", "show", f"{BEFORE_COMMIT}:{SCRIPT}"], cwd=ROOT, capture_output=True, text=True
    )
    return p.stdout if p.returncode == 0 else None


def run_old(repo, *args):
    text = old_script_text()
    if text is None:
        return None
    (repo / OLD_SCRIPT).write_text(text)
    with open(repo / ".git" / "info" / "exclude", "a") as f:
        f.write("check_tier_old.sh\n")
    return run_check(repo, *args, script=OLD_SCRIPT)


def lines_of(n):
    return "".join(f"line {i}\n" for i in range(n))


def commit_docs(repo, name, n):
    (repo / "docs" / name).write_text(lines_of(n))
    return commit_all(repo, f"add {n} lines")


def commit_makefile(repo):
    (repo / "Makefile").write_text("all:\n\ttrue\n")
    return commit_all(repo, "change the Makefile")


def feature_branch(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    assert git(repo, "rev-parse", "--abbrev-ref", "@{upstream}", check=False).returncode != 0


def pass_line(n, base):
    return f"tier-check: PASS for light ({n} changed lines since {base})."


def base_line(base):
    return f"BASE={base} (merge base with origin/main)"


def assert_no_pass(res):
    assert not any(line.startswith("tier-check: PASS") for line in res.both.splitlines())


def test_new_branch_makefile_commit(repo):
    feature_branch(repo)
    commit_makefile(repo)
    res = run_check(repo)
    assert res.code == 1
    assert f"{ESCALATE_MSG}\n  Makefile\n" in res.out
    assert FAIL_MSG in res.out
    assert_no_pass(res)
    old = run_old(repo)
    if old is not None:
        assert old.code == 0
        assert "tier-check: PASS for light (0 changed lines since HEAD)." in old.out


@pytest.mark.parametrize(
    "n, code",
    [(21, 1), (20, 0), (3, 0)],
)
def test_new_branch_docs_lines(repo, n, code):
    base = sha(repo)
    feature_branch(repo)
    commit_docs(repo, "b.md", n)
    res = run_check(repo)
    assert res.code == code
    if code:
        assert f"tier-check: {n} changed lines; Light allows at most 20." in res.out
        assert_no_pass(res)
    else:
        assert pass_line(n, base) in res.out.splitlines()
    assert res.out.splitlines()[0] == base_line(base)


def test_pushed_branch_makefile_commit(repo):
    feature_branch(repo)
    commit_makefile(repo)
    git(repo, "push", "-q", "-u", "origin", "feature")
    res = run_check(repo)
    assert res.code == 1
    assert f"{ESCALATE_MSG}\n  Makefile\n" in res.out
    old = run_old(repo)
    if old is not None:
        assert old.code == 0
        assert "since origin/feature)." in old.out


def test_pushed_branch_21_lines(repo):
    feature_branch(repo)
    commit_docs(repo, "b.md", 21)
    git(repo, "push", "-q", "-u", "origin", "feature")
    res = run_check(repo)
    assert res.code == 1
    assert "tier-check: 21 changed lines; Light allows at most 20." in res.out
    old = run_old(repo)
    if old is not None:
        assert old.code == 0
        assert "since origin/feature)." in old.out


def test_pushed_branch_with_unpushed_second_commit(repo):
    base = sha(repo)
    feature_branch(repo)
    commit_docs(repo, "b.md", 3)
    git(repo, "push", "-q", "-u", "origin", "feature")
    commit_docs(repo, "c.md", 4)
    res = run_check(repo)
    assert res.code == 0
    assert pass_line(7, base) in res.out.splitlines()


def commit_main_changes(repo):
    commit_docs(repo, "b.md", 3)
    commit_makefile(repo)


def commit_main_docs_only(repo):
    commit_docs(repo, "b.md", 3)
    commit_docs(repo, "c.md", 2)


@pytest.mark.parametrize("change, code", [(commit_main_changes, 1), (commit_main_docs_only, 0)])
def test_main_ahead_of_origin_main(repo, change, code):
    origin_main = sha(repo, "origin/main")
    change(repo)
    res = run_check(repo)
    assert res.code == code
    assert res.out.splitlines()[0] == base_line(origin_main)
    old = run_old(repo)
    if old is not None:
        assert old.code == res.code
        normal = res.out.split("\n", 1)[1].replace(origin_main, "origin/main")
        assert normal == old.out


def test_main_level_with_origin_main(repo):
    head = sha(repo)
    res = run_check(repo)
    assert res.code == 0
    assert res.out.splitlines()[0] == base_line(head)
    assert pass_line(0, head) in res.out.splitlines()


def test_main_behind_origin_main(repo, tmp_path):
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
    git(other, "config", "user.email", "test@example.invalid")
    git(other, "config", "user.name", "Test")
    git(other, "config", "commit.gpgsign", "false")
    commit_makefile(other)
    commit_docs(other, "b.md", 30)
    git(other, "push", "-q", "origin", "main")
    git(repo, "fetch", "-q", "origin")
    head = sha(repo)
    assert sha(repo, "origin/main") != head
    res = run_check(repo)
    assert res.code == 0
    assert res.out.splitlines()[0] == base_line(head)
    assert pass_line(0, head) in res.out.splitlines()


def test_uncommitted_and_untracked_are_counted_on_top(repo):
    base = sha(repo)
    feature_branch(repo)
    commit_docs(repo, "b.md", 3)
    with open(repo / "docs" / "a.md", "a") as f:
        f.write("x\ny\n")
    (repo / "docs" / "new.md").write_text(lines_of(4))
    res = run_check(repo)
    assert res.code == 0
    assert pass_line(9, base) in res.out.splitlines()


def test_committed_docs_and_uncommitted_makefile(repo):
    feature_branch(repo)
    commit_docs(repo, "b.md", 3)
    (repo / "Makefile").write_text("all:\n\ttrue\n")
    res = run_check(repo)
    assert res.code == 1
    assert f"{ESCALATE_MSG}\n  Makefile\n" in res.out
    assert_no_pass(res)


def assert_refused(res, what):
    assert res.code == 1
    assert "origin/main" in res.err and FETCH_HINT in res.err and BASE_HINT in res.err
    assert what in res.err
    assert FAIL_MSG in res.err
    assert res.out == ""
    assert_no_pass(res)
    assert "BASE=" not in res.both.replace(BASE_HINT, "")


def test_origin_main_ref_missing(repo):
    feature_branch(repo)
    commit_makefile(repo)
    fixed = sha(repo, "origin/main")
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    assert_refused(run_check(repo), "origin/main not found")
    git(repo, "fetch", "-q", "origin", "main")
    res = run_check(repo)
    assert res.code == 1
    assert res.out.splitlines()[0] == base_line(fixed)
    assert f"{ESCALATE_MSG}\n  Makefile\n" in res.out


def test_origin_main_ref_missing_with_given_base(repo):
    feature_branch(repo)
    commit_makefile(repo)
    given = sha(repo, "origin/main")
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    res = run_check(repo, given)
    assert res.code == 1
    assert res.out.splitlines()[0] == f"BASE={given} (given by BASE)"
    assert f"{ESCALATE_MSG}\n  Makefile\n" in res.out


def test_no_remote(tmp_path):
    work = tmp_path / "solo"
    init_repo(work)
    commit_all(work, "initial")
    assert_refused(run_check(work), "origin/main not found")
    # BASE=<commit> works without any origin/main.
    res = run_check(work, sha(work))
    assert res.code == 0
    assert res.out.splitlines()[0] == f"BASE={sha(work)} (given by BASE)"


def test_no_shared_history(repo):
    git(repo, "checkout", "-q", "--orphan", "unrelated")
    commit_all(repo, "unrelated root")
    assert_refused(run_check(repo), "no merge base")
    # The hint also works: BASE=<commit> compares with the given commit.
    res = run_check(repo, sha(repo, "origin/main"))
    assert res.code == 0
    assert res.out.splitlines()[0] == f"BASE={sha(repo, 'origin/main')} (given by BASE)"


def test_no_shared_history_prints_nothing_on_stdout(repo):
    git(repo, "checkout", "-q", "--orphan", "unrelated")
    commit_all(repo, "unrelated root")
    res = run_check(repo)
    assert res.code == 1
    assert "BASE=" not in res.out
    assert "tier-check: PASS" not in res.out


def test_shallow_clone_without_merge_base(repo, tmp_path):
    commit_docs(repo, "b.md", 3)
    git(repo, "push", "-q", "origin", "main")
    feature_branch(repo)
    commit_docs(repo, "c.md", 3)
    git(repo, "push", "-q", "-u", "origin", "feature")
    shallow = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "1", "--no-single-branch",
        (tmp_path / "origin.git").as_uri(), str(shallow))
    git(shallow, "checkout", "-q", "-b", "work", "origin/feature")
    assert git(shallow, "merge-base", "HEAD", "origin/main", check=False).returncode != 0
    assert_refused(run_check(shallow), "no merge base")


def test_make_target_with_empty_base(repo):
    (repo / "Makefile").write_bytes((ROOT / "Makefile").read_bytes())
    commit_all(repo, "real Makefile")
    git(repo, "push", "-q", "origin", "main")
    head = sha(repo)
    env = {k: v for k, v in os.environ.items() if not k.startswith(("GIT_", "MAKE"))}
    env["HOME"] = str(repo)
    p = subprocess.run(
        ["make", "tier-check", "TIER=light", "BASE="],
        cwd=repo, env=env, stdin=subprocess.DEVNULL, capture_output=True, text=True,
    )
    assert p.returncode == 0, p.stdout + p.stderr
    assert p.stdout.splitlines()[0] == base_line(head)
    assert pass_line(0, head) in p.stdout.splitlines()


def test_given_base_is_used_as_given(repo):
    before = sha(repo)
    feature_branch(repo)
    commit_makefile(repo)
    res = run_check(repo, before)
    assert res.code == 1
    assert res.out.splitlines()[0] == f"BASE={before} (given by BASE)"
    old = run_old(repo, before)
    if old is not None:
        assert (res.code, res.out.split("\n", 1)[1]) == (old.code, old.out)


def test_given_base_may_be_a_ref(repo):
    feature_branch(repo)
    commit_docs(repo, "b.md", 3)
    res = run_check(repo, "origin/main")
    assert res.code == 0
    assert res.out.splitlines()[0] == "BASE=origin/main (given by BASE)"
    assert "tier-check: PASS for light (3 changed lines since origin/main)." in res.out
    old = run_old(repo, "origin/main")
    if old is not None:
        assert (res.code, res.out.split("\n", 1)[1]) == (old.code, old.out)


@pytest.mark.parametrize("value", ["", ZERO])
def test_empty_and_all_zero_base_count_as_not_given(repo, value):
    base = sha(repo)
    feature_branch(repo)
    commit_makefile(repo)
    res = run_check(repo, value)
    assert res.code == 1
    assert res.out.splitlines()[0] == base_line(base)
    assert re.fullmatch(r"BASE=[0-9a-f]{40} \(merge base with origin/main\)", res.out.splitlines()[0])


def test_bad_base_is_a_usage_error(repo):
    res = run_check(repo, "-x")
    assert res.code == 2
    assert "tier-check: BASE must not start with '-'" in res.err
    assert "BASE=" not in res.out
    assert_no_pass(res)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    res = run_check(repo, "origin/main")
    assert res.code == 2
    assert "tier-check: BASE is not a commit in this repository" in res.err
    assert "BASE=" not in res.out
    assert_no_pass(res)


@pytest.mark.parametrize("tier", ["standard", "heavy"])
def test_standard_and_heavy_are_unchanged(tmp_path, tier):
    work = tmp_path / "solo"
    init_repo(work)
    commit_all(work, "initial")
    res = run_check(work, tier=tier)
    assert res.code == 0
    assert res.out == f"tier-check: TIER={tier} has no path limit; nothing to check.\n"
    assert res.err == ""


def test_bad_tier_is_a_usage_error(repo):
    res = run_check(repo, tier="medium")
    assert res.code == 2
    assert "Usage: make tier-check TIER=<light|standard|heavy> [BASE=<commit>]" in res.err


def test_this_repository_clone(tmp_path):
    """A clone of this checkout compares, with `origin/main` set to a new commit on top of HEAD.

    That commit holds the current `check-tier.sh` and `lib.sh` and this test's `agent-kit.conf`
    (`LIGHT_ALLOWED` is `docs/*`), so the result does not depend on the real `agent-kit.conf`.
    """
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", "--no-hardlinks", str(ROOT), str(clone))
    git(clone, "config", "user.email", "test@example.invalid")
    git(clone, "config", "user.name", "Test")
    git(clone, "config", "commit.gpgsign", "false")
    head = sha(ROOT)
    git(clone, "checkout", "-q", "--detach", head)
    scripts = clone / "_docs" / "agent-kit" / "scripts"
    for name in ("check-tier.sh", "lib.sh"):
        (scripts / name).write_bytes((KIT_SCRIPTS / name).read_bytes())
    (clone / "agent-kit.conf").write_text(CONF)
    git(clone, "add", "-A")
    git(clone, "commit", "-q", "--allow-empty", "-m", "scripts under test")
    tip = sha(clone)
    git(clone, "update-ref", "refs/remotes/origin/main", tip)
    assert sha(clone, "origin/main") == tip
    assert git(clone, "status", "--porcelain").stdout == ""
    for untracked in (False, True):
        if untracked:
            # Outside the `docs/*` of CONF, so Light refuses it.
            (clone / "other").mkdir(exist_ok=True)
            (clone / "other" / "untracked-test-file.md").write_text("one\n")
        default = run_check(clone)
        given = run_check(clone, "origin/main")
        assert default.out.splitlines()[0] == base_line(tip)
        assert given.out.splitlines()[0] == "BASE=origin/main (given by BASE)"
        assert default.code == given.code
        assert default.out.split("\n", 1)[1] == given.out.split("\n", 1)[1].replace(
            "since origin/main", f"since {tip}"
        )
        if untracked:
            assert default.code == 1
            assert "other/untracked-test-file.md" in default.out
        else:
            assert default.code == 0
            assert pass_line(0, tip) in default.out.splitlines()
