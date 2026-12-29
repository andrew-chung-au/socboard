"""The BASE that the Verify step of `.github/workflows/verify.yml` passes to `make verify` (#65).

The test reads the step's `run` line from the workflow file, evaluates the `${{ ... }}` expression
for each event case with a small evaluator, and runs the real `_docs/agent-kit/scripts/verify.sh`
with that BASE. The evaluator knows exactly the syntax the line uses: `==`, `&&`, `||`, `format`,
quoted strings and four `github.*` names. Any other syntax, name or function in the line fails
the test and names it; nothing here is skipped.

Each test that runs the script builds a throwaway git repository in a temporary folder, with a
local bare repository as `origin`, and copies the real `verify.sh`, `lib.sh` and `Makefile` into
it. Nothing here needs the network or Docker. `TEST_CMD` is `true`, so only the BASE rule, the
whitespace check and the weakened-test check are exercised.

`VERIFY_WORKFLOW_FILE` names another workflow file to read instead of the one in this checkout
(a make command-line variable reaches the test as an environment variable).
"""

import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
KIT_SCRIPTS = ROOT / "_docs" / "agent-kit" / "scripts"
SCRIPT = "_docs/agent-kit/scripts/verify.sh"
WORKFLOW = Path(os.environ.get("VERIFY_WORKFLOW_FILE") or ROOT / ".github" / "workflows" / "verify.yml")
RECORD = "_docs/decisions/2026-12-29T0000Z-ci-verify-base.md"
ZERO = "0" * 40
# A commit id that no throwaway repository holds (a force-pushed branch's old tip).
ABSENT = "deadbeef" * 5
# Built in two parts so this file does not itself match the gate's skip-marker pattern.
SKIP_MARKER = "@pytest.mark." + "skip"

CONF = """TEST_CMD="true"
TEST_FILES=( 'tests/*' )
"""

SKIP_MSG = "FAIL: skip, xfail or focus markers added"
DELETE_MSG = "FAIL: test files deleted"
NO_TESTS_MSG = "No test files changed"
MERGE_BASE = "(merge base with origin/main)"
GIVEN = "(given by BASE)"

# ----------------------------------------------------------------------------------------------
# The workflow file and the evaluator

TOKEN = re.compile(
    r"""\s*(?:
        (?P<string>'(?:[^']|'')*')
      | (?P<op>==|&&|\|\||\(|\)|,)
      | (?P<name>[A-Za-z_][A-Za-z0-9_-]*(?:\.[A-Za-z_][A-Za-z0-9_-]*)*)
    )""",
    re.VERBOSE,
)
NAMES = ("github.event_name", "github.ref", "github.base_ref", "github.event.before")


def unsupported(what, expr):
    pytest.fail(f"unsupported syntax in the Verify step's BASE expression: {what} (in: {expr})")


def tokenize(expr):
    tokens, pos = [], 0
    while expr[pos:].strip():
        m = TOKEN.match(expr, pos)
        if not m:
            unsupported(repr(expr[pos:].strip()[:12]), expr)
        kind = m.lastgroup
        tokens.append((kind, m.group(kind)))
        pos = m.end()
    return tokens


def truthy(value):
    """GitHub's falsy values are false, null, 0, -0, NaN and the empty string."""
    return not (value is None or value is False or value == "" or value == 0 or value != value)


def stringify(value):
    """How `${{ }}` prints a value: false and true as text, null as an empty string."""
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    return str(value)


class Evaluator:
    """Grammar: or := and ('||' and)*; and := eq ('&&' eq)*; eq := atom ('==' atom)*;
    atom := string | github-name | 'format' '(' or (',' or)* ')'.

    Values follow GitHub's expression language: strings, booleans and null (None). `&&` gives
    the first falsy operand or the last one, `||` the first truthy operand or the last one, `==`
    gives a boolean. `run()` returns the final value as text, as `${{ }}` prints it."""

    def __init__(self, expr, context):
        self.expr, self.context = expr, context
        self.tokens, self.i = tokenize(expr), 0

    def peek(self):
        return self.tokens[self.i] if self.i < len(self.tokens) else (None, None)

    def take(self, value=None):
        kind, text = self.peek()
        if kind is None or (value is not None and text != value):
            unsupported(f"expected {value!r}, found {text!r}", self.expr)
        self.i += 1
        return kind, text

    def run(self):
        value = self.or_()
        if self.i != len(self.tokens):
            unsupported(repr(self.peek()[1]), self.expr)
        return stringify(value)

    def or_(self):
        value = self.and_()
        while self.peek()[1] == "||":
            self.take()
            if truthy(value):
                self.and_()  # parsed, not used
            else:
                value = self.and_()
        return value

    def and_(self):
        value = self.eq()
        while self.peek()[1] == "&&":
            self.take()
            if truthy(value):
                value = self.eq()
            else:
                self.eq()  # parsed, not used
        return value

    def eq(self):
        value = self.atom()
        while self.peek()[1] == "==":
            self.take()
            # GitHub compares strings without regard to case; null equals the empty string.
            left, right = stringify(value).lower(), stringify(self.atom()).lower()
            value = left == right
        return value

    def atom(self):
        kind, text = self.take()
        if kind == "string":
            return text[1:-1].replace("''", "'")
        if kind == "name" and text == "format":
            self.take("(")
            args = [self.or_()]
            while self.peek()[1] == ",":
                self.take()
                args.append(self.or_())
            self.take(")")
            return self.format(args)
        if kind == "name" and text in NAMES:
            return self.context[text]
        if kind == "name" and self.peek()[1] == "(":
            unsupported(f"function {text}", self.expr)
        unsupported(f"{text!r}", self.expr)

    def format(self, args):
        template, values = stringify(args[0]), args[1:]
        if re.search(r"\{\{|\}\}", template):
            unsupported(f"format template {template!r}", self.expr)
        for number in re.findall(r"\{(\d+)\}", template):
            if int(number) >= len(values):
                unsupported(f"format placeholder {{{number}}} without an argument", self.expr)
        return re.sub(r"\{(\d+)\}", lambda m: stringify(values[int(m.group(1))]), template)


def verify_step_lines():
    """The lines of the step named Verify, from its `- name: Verify` line to the next step."""
    lines = WORKFLOW.read_text().splitlines()
    start = [i for i, line in enumerate(lines) if line.strip() == "- name: Verify"]
    assert len(start) == 1, f"expected one step named Verify in {WORKFLOW}, found {len(start)}"
    end = start[0] + 1
    while end < len(lines) and not lines[end].lstrip().startswith("- "):
        end += 1
    return lines[start[0] + 1 : end]


def verify_run_line():
    runs = [line.strip() for line in verify_step_lines() if line.strip().startswith("run:")]
    assert len(runs) == 1, f"expected one run line in the Verify step, found {len(runs)}"
    return runs[0].removeprefix("run:").strip()


def base_expression():
    m = re.fullmatch(r'make verify BASE="\$\{\{ (.+) \}\}"', verify_run_line())
    assert m, f"the Verify step's run line is not 'make verify BASE=\"${{{{ ... }}}}\"': {verify_run_line()}"
    return m.group(1)


def context(event_name, ref, before, base_ref=""):
    return {
        "github.event_name": event_name,
        "github.ref": ref,
        "github.event.before": before,
        "github.base_ref": base_ref,
    }


def evaluate(ctx):
    base = Evaluator(base_expression(), ctx).run()
    assert base not in ("false", "true"), f"BASE would be the text {base!r}"
    assert re.fullmatch(r"[A-Za-z0-9/._-]*", base), f"BASE value is not a plain word: {base!r}"
    return base


# ----------------------------------------------------------------------------------------------
# Throwaway repositories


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


def run_cmd(repo, command):
    # The make flags of the run that started pytest would add "Entering directory" lines.
    drop = ("GIT_", "MAKE", "MFLAGS")
    env = {k: v for k, v in os.environ.items() if not k.startswith(drop)}
    env["HOME"] = str(repo)
    p = subprocess.run(
        command,
        cwd=repo,
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
    )
    return p.returncode, p.stdout


def run_verify(repo, base):
    """The real verify.sh with the BASE the step passes (make hands it over as one argument)."""
    return run_cmd(repo, ["bash", SCRIPT, base])


def change_skip(repo):
    with open(repo / "tests" / "test_a.py", "a") as f:
        f.write(f"\n\n{SKIP_MARKER}\ndef test_c():\n    pass\n")
    return commit_all(repo, "add a skip marker")


def change_delete(repo):
    git(repo, "rm", "-q", "tests/test_b.py")
    return commit_all(repo, "delete a test file")


def change_notes(repo):
    with open(repo / "notes.txt", "a") as f:
        f.write("more notes\n")
    return commit_all(repo, "change a file that is not a test file")


@pytest.fixture
def repo(tmp_path):
    """A repository on `main`, level with `origin/main`, with `origin` a local bare repository."""
    origin = tmp_path / "origin.git"
    origin.mkdir()
    git(origin, "init", "-q", "--bare", "-b", "main")
    work = tmp_path / "work"
    work.mkdir()
    git(work, "init", "-q", "-b", "main")
    git(work, "config", "user.email", "test@example.invalid")
    git(work, "config", "user.name", "Test")
    git(work, "config", "commit.gpgsign", "false")
    scripts = work / "_docs" / "agent-kit" / "scripts"
    scripts.mkdir(parents=True)
    for name in ("verify.sh", "lib.sh"):
        (scripts / name).write_bytes((KIT_SCRIPTS / name).read_bytes())
    (work / "Makefile").write_bytes((ROOT / "Makefile").read_bytes())
    (work / "agent-kit.conf").write_text(CONF)
    (work / "tests").mkdir()
    (work / "tests" / "test_a.py").write_text("def test_a():\n    assert 1 == 1\n")
    (work / "tests" / "test_b.py").write_text("def test_b():\n    assert 2 == 2\n")
    (work / "notes.txt").write_text("notes\n")
    git(work, "remote", "add", "origin", str(origin))
    commit_all(work, "initial")
    git(work, "push", "-q", "-u", "origin", "main")
    return work


def assert_base_first(out, expected_line):
    """The BASE line is the first line and comes before the first check section."""
    lines = out.splitlines()
    assert lines[0] == expected_line, f"first line {lines[0]!r}, expected {expected_line!r}"
    assert sum(line.startswith("BASE=") for line in lines) == 1
    assert out.index(lines[0]) < out.index("== ")


# ----------------------------------------------------------------------------------------------
# The step and the evaluator


def test_step_names_the_decision_record():
    assert (ROOT / RECORD).is_file(), f"{RECORD} does not exist"
    comment = [line for line in verify_step_lines() if line.strip().startswith("#")]
    assert any(RECORD in line for line in comment), f"no comment in the Verify step names {RECORD}"


def test_checkout_fetches_the_whole_history():
    # The merge base with origin/main needs it.
    assert "fetch-depth: 0" in WORKFLOW.read_text()


# case -> (context, BASE the step passes)
EVENTS = {
    "pull request": (context("pull_request", "refs/pull/7/merge", ZERO, "main"), "origin/main"),
    "pull request to another base": (
        context("pull_request", "refs/pull/7/merge", ZERO, "release"),
        "origin/release",
    ),
    "push to main": (context("push", "refs/heads/main", "a" * 40), "a" * 40),
    "first push of a branch": (context("push", "refs/heads/feature", ZERO), ""),
    "later push of a branch": (context("push", "refs/heads/feature", "b" * 40), ""),
    "force-push of a branch": (context("push", "refs/heads/feature", ABSENT), ""),
    "branch named like main": (context("push", "refs/heads/main-2", "c" * 40), ""),
    "tag push": (context("push", "refs/tags/v1", ZERO), ""),
}


@pytest.mark.parametrize("name", EVENTS)
def test_expression_value(name):
    ctx, expected = EVENTS[name]
    assert evaluate(ctx) == expected


@pytest.mark.parametrize(
    "expr, ctx, expected",
    [
        ("github.ref == 'x' && 'a'", context("push", "X", ZERO), "a"),
        ("github.ref == 'x' && 'a'", context("push", "y", ZERO), "false"),
        ("github.ref == 'x'", context("push", "x", ZERO), "true"),
        ("github.base_ref && 'a'", context("push", "x", ZERO, None), ""),
        ("github.base_ref && 'a' || 'b'", context("push", "x", ZERO, ""), "b"),
        ("'' || github.ref == 'y'", context("push", "x", ZERO), "false"),
        ("'a' || 'b'", context("push", "x", ZERO), "a"),
        ("github.ref == 'y' || github.ref == 'z' || ''", context("push", "x", ZERO), ""),
    ],
)
def test_evaluator_follows_github_values(expr, ctx, expected):
    assert Evaluator(expr, ctx).run() == expected


def test_expression_without_the_empty_fallback_prints_false():
    """Without `|| ''`, every event that is not a pull request or a push to main gets the text
    `false` as BASE; the committed expression never prints `false` or `true`."""
    suffix = " || ''"
    committed = base_expression()
    assert committed.endswith(suffix), f"the expression does not end with {suffix!r}: {committed}"
    mutant = committed.removesuffix(suffix)
    for name in ("first push of a branch", "later push of a branch", "force-push of a branch", "tag push"):
        ctx, _ = EVENTS[name]
        assert Evaluator(mutant, ctx).run() == "false", name
        assert Evaluator(committed, ctx).run() not in ("false", "true"), name


def test_a_workflow_without_the_empty_fallback_fails_this_file():
    """A copy of the workflow with `|| ''` removed fails this file (run in `.scratch/`)."""
    text = WORKFLOW.read_text()
    assert text.count(" || '' }}") == 1, "expected one ` || ''` at the end of the BASE expression"
    scratch = ROOT / ".scratch"
    scratch.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as folder:
        copy = Path(folder) / "verify-without-fallback.yml"
        copy.write_text(text.replace(" || '' }}", " }}"))
        env = {**os.environ, "VERIFY_WORKFLOW_FILE": str(copy)}
        p = subprocess.run(
            [sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider", str(Path(__file__))],
            cwd=ROOT,
            env=env,
            stdin=subprocess.DEVNULL,
            capture_output=True,
            text=True,
        )
    assert p.returncode == 1, p.stdout + p.stderr
    assert "test_expression_value" in p.stdout and "BASE would be the text 'false'" in p.stdout, p.stdout


@pytest.mark.parametrize(
    "expr, what",
    [
        ("github.sha", "'github.sha'"),
        ("github.event_name != 'push'", "!= 'push'"),
        ("contains(github.ref, 'main')", "function contains"),
        ("!github.ref", "'!github.ref'"),
        ("(github.ref)", "'('"),
        ("format('{0}', github.ref) 'x'", "'x'"),
        ("format('{1}', github.ref)", "format placeholder {1}"),
        ("github.ref ||", "expected"),
    ],
)
def test_evaluator_fails_by_name_on_other_syntax(expr, what):
    with pytest.raises(pytest.fail.Exception) as e:
        Evaluator(expr, context("push", "refs/heads/x", ZERO)).run()
    assert "unsupported syntax" in str(e.value) and what in str(e.value)


# ----------------------------------------------------------------------------------------------
# The expression's BASE through the real verify.sh


def run_event(repo, ctx):
    base = evaluate(ctx)
    return base, *run_verify(repo, base)


def test_first_push_with_a_skip_marker(repo):
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    _, code, out = run_event(repo, context("push", "refs/heads/feature", ZERO))
    assert code == 1
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert SKIP_MSG in out and NO_TESTS_MSG not in out


def test_later_push_with_no_test_file_change(repo):
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    previous_tip = change_skip(repo)
    git(repo, "push", "-q", "-u", "origin", "feature")
    change_notes(repo)
    base, code, out = run_event(repo, context("push", "refs/heads/feature", previous_tip))
    assert base != previous_tip, f"BASE is the previous tip {previous_tip}"
    assert code == 1
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert SKIP_MSG in out and NO_TESTS_MSG not in out


def test_force_push_names_a_commit_the_repository_does_not_hold(repo):
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    change_delete(repo)
    assert git(repo, "cat-file", "-e", ABSENT, check=False).returncode != 0, "ABSENT exists here"
    base, code, out = run_event(repo, context("push", "refs/heads/feature", ABSENT))
    assert base != ABSENT, f"BASE is the old tip {ABSENT}"
    assert code == 1
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert "bad object" not in out and "fatal" not in out
    assert SKIP_MSG in out and DELETE_MSG in out and "tests/test_b.py" in out


def test_first_push_that_deletes_a_test_file(repo):
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    change_delete(repo)
    _, code, out = run_event(repo, context("push", "refs/heads/feature", ZERO))
    assert code == 1
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert DELETE_MSG in out and "tests/test_b.py" in out


def test_tag_push_uses_the_merge_base(repo):
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    _, code, out = run_event(repo, context("push", "refs/tags/v1", ZERO))
    assert code == 1
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert SKIP_MSG in out


def test_push_to_main_compares_only_that_push(repo):
    change_skip(repo)  # already on main before the push under test
    before = change_notes(repo)
    git(repo, "push", "-q", "origin", "main")
    change_notes(repo)
    git(repo, "push", "-q", "origin", "main")
    assert sha(repo, "origin/main") == sha(repo)
    base, code, out = run_event(repo, context("push", "refs/heads/main", before))
    assert base == before != sha(repo)
    assert code == 0
    assert_base_first(out, f"BASE={before} {GIVEN}")
    assert SKIP_MSG not in out and NO_TESTS_MSG in out


def test_push_to_main_that_adds_a_skip_marker(repo):
    before = sha(repo)
    change_skip(repo)
    git(repo, "push", "-q", "origin", "main")
    _, code, out = run_event(repo, context("push", "refs/heads/main", before))
    assert code == 1
    assert_base_first(out, f"BASE={before} {GIVEN}")
    assert SKIP_MSG in out


def test_pull_request_with_a_skip_marker(repo):
    git(repo, "checkout", "-q", "-b", "feature")
    change_skip(repo)
    base, code, out = run_event(repo, context("pull_request", "refs/pull/7/merge", ZERO, "main"))
    assert base == "origin/main"
    assert code == 1
    assert_base_first(out, f"BASE=origin/main {GIVEN}")
    assert SKIP_MSG in out


@pytest.mark.parametrize("event", ["first push", "pull request"])
def test_no_test_file_change(repo, event):
    git(repo, "checkout", "-q", "-b", "feature")
    change_notes(repo)
    if event == "first push":
        ctx, expected = context("push", "refs/heads/feature", ZERO), f"BASE={sha(repo, 'origin/main')} {MERGE_BASE}"
    else:
        ctx, expected = context("pull_request", "refs/pull/7/merge", ZERO, "main"), f"BASE=origin/main {GIVEN}"
    _, code, out = run_event(repo, ctx)
    assert code == 0
    assert_base_first(out, expected)
    assert NO_TESTS_MSG in out and "VERIFY: PASS" in out


def test_step_command_with_an_empty_base_through_make(repo):
    """The step's own command, with the real Makefile: `BASE=""` reaches verify.sh as empty."""
    origin_main = sha(repo, "origin/main")
    git(repo, "checkout", "-q", "-b", "feature")
    previous_tip = change_skip(repo)
    change_notes(repo)
    base = evaluate(context("push", "refs/heads/feature", previous_tip))
    assert base == ""
    code, out = run_cmd(repo, ["bash", "-c", f'make verify BASE="{base}"'])
    assert code != 0
    assert_base_first(out, f"BASE={origin_main} {MERGE_BASE}")
    assert SKIP_MSG in out
