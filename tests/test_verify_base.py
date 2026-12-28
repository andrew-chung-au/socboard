"""The BASE default of `_docs/agent-kit/scripts/verify.sh` (#402).

Each test builds a throwaway git repository in a temporary folder, with a local bare repository as
`origin`, copies the real `verify.sh` and `lib.sh` into it, and runs the script. Nothing here needs
the network or Docker. `TEST_CMD` is `true`, so only the BASE rule, the whitespace check and the
weakened-test check are exercised.
"""

import os
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KIT_SCRIPTS = ROOT / "_docs" / "agent-kit" / "scripts"
SCRIPT = "_docs/agent-kit/scripts/verify.sh"
OLD_SCRIPT = "_docs/agent-kit/scripts/verify_old.sh"
# The commit that holds the script as it was before #402.
BEFORE_COMMIT = "8286d1fb06c3c34a08c3df389cb0765cf5fe9236"
ZERO = "0" * 40
# Built in two parts so this file does not itself match the gate's skip-marker pattern.
SKIP_MARKER = "@pytest.mark." + "skip"

CONF = """TEST_CMD="true"
TEST_FILES=( 'tests/*' )
"""

SKIP_MSG = "FAIL: skip, xfail or focus markers added"
DELETE_MSG = "FAIL: test files deleted"
WHITESPACE_MSG = "FAIL: whitespace errors"
NO_TESTS_MSG = "No test files changed"
FETCH_HINT = "git fetch origin main"
BASE_HINT = "BASE=<commit>"


def git(cwd, *args, check=True):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env.update(HOME=str(cwd), GIT_CONFIG_NOSYSTEM="1")
    return subprocess.run(
        ["git", *args], cwd=cwd, env=env, check=check, capture_output=True, text=True
    )


def commit_all(repo, message):
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", message)
    return git(repo, "rev-parse", "HEAD").stdout.strip()


def init_repo(path):
    path.mkdir(parents=True)
    git(path, "init", "-q", "-b", "main")
    git(path, "config", "user.email", "test@example.invalid")
    git(path, "config", "user.name", "Test")
    git(path, "config", "commit.gpgsign", "false")
    scripts = path / "_docs" / "agent-kit" / "scripts"
    scripts.mkdir(parents=True)
    for name in ("verify.sh", "lib.sh"):
        (scripts / name).write_bytes((KIT_SCRIPTS / name).read_bytes())
    (path / "agent-kit.conf").write_text(CONF)
    (path / "tests").mkdir()
    (path / "tests" / "test_a.py").write_text("def test_a():\n    assert 1 == 1\n")
    (path / "tests" / "test_b.py").write_text("def test_b():\n    assert 2 == 2\n")
    (path / "notes.txt").write_text("notes\n")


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


def run_verify(repo, *args, script=SCRIPT):
    env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
    env["HOME"] = str(repo)
    p = subprocess.run(
        ["bash", script, *args],
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return p.returncode, p.stdout


def old_script_text():
    """The script before #402, or None when the history here does not hold that commit."""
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
        f.write("verify_old.sh\n")
    return run_verify(repo, *args, script=OLD_SCRIPT)


def change_skip(repo):
    with open(repo / "tests" / "test_a.py", "a") as f:
        f.write(f"\n\n{SKIP_MARKER}\ndef test_c():\n    pass\n")
    return commit_all(repo, "add a skip marker")


def change_delete(repo):
    git(repo, "rm", "-q", "tests/test_b.py")
    return commit_all(repo, "delete a test file")


def change_whitespace(repo):
    (repo / "notes.txt").write_text("notes \n")
    return commit_all(repo, "add a trailing space")


# name -> (change, expected lines, extra expected text)
CHANGES = {
    "skip": (change_skip, SKIP_MSG, None),
    "delete": (change_delete, DELETE_MSG, "tests/test_b.py"),
    "whitespace": (change_whitespace, WHITESPACE_MSG, None),
}


def assert_reported(out, name):
    _, message, extra = CHANGES[name]
    assert message in out
    if extra:
        assert extra in out
    if name == "skip":
        assert NO_TESTS_MSG not in out


def assert_no_upstream(repo):
    assert git(repo, "rev-parse", "--abbrev-ref", "@{upstream}", check=False).returncode != 0


@pytest.mark.parametrize("name", CHANGES)
def test_new_branch_without_upstream(repo, name):
    git(repo, "checkout", "-q", "-b", "feature")
    assert_no_upstream(repo)
    CHANGES[name][0](repo)
    code, out = run_verify(repo)
    assert code == 1
    assert_reported(out, name)
    old = run_old(repo)
    if old is not None and name == "skip":
        assert old[0] == 0 and NO_TESTS_MSG in old[1]


@pytest.mark.parametrize("name", CHANGES)
def test_pushed_branch(repo, name):
    git(repo, "checkout", "-q", "-b", "feature")
    CHANGES[name][0](repo)
    git(repo, "push", "-q", "-u", "origin", "feature")
    git(repo, "rev-parse", "--abbrev-ref", "@{upstream}")
    code, out = run_verify(repo)
    assert code == 1
    assert_reported(out, name)


def test_pushed_branch_with_unpushed_second_commit(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    git(repo, "push", "-q", "-u", "origin", "feature")
    change_delete(repo)
    code, out = run_verify(repo)
    assert code == 1
    assert SKIP_MSG in out
    assert DELETE_MSG in out and "tests/test_b.py" in out


def test_main_ahead_of_origin_main_is_unchanged(repo):
    origin_main = git(repo, "rev-parse", "origin/main").stdout.strip()
    change_skip(repo)
    change_delete(repo)
    change_whitespace(repo)
    code, out = run_verify(repo)
    assert code == 1
    assert out.splitlines()[0] == f"BASE={origin_main} (merge base with origin/main)"
    assert SKIP_MSG in out and DELETE_MSG in out and WHITESPACE_MSG in out
    old = run_old(repo)
    if old is not None:
        normal = out.split("\n", 1)[1].replace(origin_main, "origin/main")
        assert (code, normal) == old


def test_main_level_with_origin_main(repo):
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    code, out = run_verify(repo)
    assert code == 0
    assert out.splitlines()[0] == f"BASE={head} (merge base with origin/main)"
    assert NO_TESTS_MSG in out


def test_main_behind_origin_main(repo, tmp_path):
    other = tmp_path / "other"
    git(tmp_path, "clone", "-q", str(tmp_path / "origin.git"), str(other))
    git(other, "config", "user.email", "test@example.invalid")
    git(other, "config", "user.name", "Test")
    change_skip(other)
    change_delete(other)
    git(other, "push", "-q", "origin", "main")
    git(repo, "fetch", "-q", "origin")
    head = git(repo, "rev-parse", "HEAD").stdout.strip()
    assert git(repo, "rev-parse", "origin/main").stdout.strip() != head
    code, out = run_verify(repo)
    assert code == 0
    assert out.splitlines()[0] == f"BASE={head} (merge base with origin/main)"
    assert NO_TESTS_MSG in out
    assert "deleted" not in out and "FAIL" not in out


def assert_refused(code, out, what):
    assert code == 1
    assert "origin/main" in out and FETCH_HINT in out and BASE_HINT in out
    assert what in out
    assert "VERIFY: PASS" not in out and NO_TESTS_MSG not in out
    assert "BASE=" not in out.replace(BASE_HINT, "")


def test_origin_main_ref_never_fetched(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    git(repo, "update-ref", "-d", "refs/remotes/origin/main")
    code, out = run_verify(repo)
    assert_refused(code, out, "origin/main not found")


def test_no_remote(tmp_path):
    work = tmp_path / "solo"
    init_repo(work)
    commit_all(work, "initial")
    code, out = run_verify(work)
    assert_refused(code, out, "origin/main not found")


def test_no_shared_history(repo):
    git(repo, "checkout", "-q", "--orphan", "unrelated")
    commit_all(repo, "unrelated root")
    code, out = run_verify(repo)
    assert_refused(code, out, "merge base")


def test_given_base_is_used_as_given(repo):
    before = git(repo, "rev-parse", "HEAD").stdout.strip()
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    code, out = run_verify(repo, before)
    assert code == 1
    assert out.splitlines()[0] == f"BASE={before} (given by BASE)"
    assert SKIP_MSG in out
    old = run_old(repo, before)
    if old is not None:
        assert (code, out.split("\n", 1)[1]) == old


def test_given_base_may_be_a_ref(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_delete(repo)
    code, out = run_verify(repo, "origin/main")
    assert code == 1
    assert out.splitlines()[0] == "BASE=origin/main (given by BASE)"
    assert DELETE_MSG in out


def test_all_zero_base_counts_as_not_given(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    code, out = run_verify(repo, ZERO)
    assert code == 1
    assert re.fullmatch(r"BASE=[0-9a-f]{40} \(merge base with origin/main\)", out.splitlines()[0])
    assert SKIP_MSG in out


def test_base_line_comes_before_the_first_check(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    merge_base = git(repo, "rev-parse", "origin/main").stdout.strip()
    code, out = run_verify(repo)
    lines = out.splitlines()
    assert re.fullmatch(r"BASE=[0-9a-f]{7,} \(merge base with origin/main\)", lines[0])
    assert lines[0] == f"BASE={merge_base} (merge base with origin/main)"
    assert sum(line.startswith("BASE=") for line in lines) == 1
    assert out.index(lines[0]) < out.index("== ")
