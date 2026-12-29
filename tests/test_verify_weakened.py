"""The weakened-test and test-configuration checks of `_docs/agent-kit/scripts/verify.sh` (#49).

Each test builds a throwaway git repository with the harness of `test_verify_base.py` (a local bare
repository as `origin`, the real `verify.sh` and `lib.sh` copied in, no network, `TEST_CMD` set to
`true`), commits one change on a branch, and runs the script on it. The `wrepo` fixture runs the
script on the unchanged baseline first and fails when it does not print `VERIFY: PASS`, so a
broken setup fails every test instead of passing it.

Marker text is built from parts, so this file does not match the gate's own patterns.
"""

import re

import pytest

# `repo` is the fixture of test_verify_base.py; `wrepo` below extends it.
from test_verify_base import (  # noqa: F401
    DELETE_MSG,
    NO_TESTS_MSG,
    ROOT,
    SKIP_MSG,
    commit_all,
    git,
    repo,
    run_verify,
)

# The entries of `TEST_FILES` in agent-kit.conf that these checks rely on
# (`test_conf_holds_the_entries_the_tests_assume` compares them with the real file).
CONF = """TEST_CMD="true"
TEST_FILES=( 'tests/*' '*.test.*' 'frontend/src/test/*' '*vitest.config.*' )
"""
VITEST = "frontend/vitest.config.ts"
SETUP = "frontend/src/test/setup.ts"
PACKAGE = "frontend/package.json"
TEST_FILE = "frontend/src/a.test.ts"
SUPPORT_FILE = "frontend/src/test/query.ts"

BASE_FILES = {
    VITEST: 'export default { test: { globals: true } };\n',
    SETUP: 'import "x";\n',
    PACKAGE: '{\n  "scripts": {\n    "test": "vitest run",\n    "test:watch": "vitest"\n  }\n}\n',
    TEST_FILE: 'it("a", () => {\n  expect(1).toBe(1);\n});\n',
    SUPPORT_FILE: "export const q = 1;\n",
}

WARN_CONFIG = "WARN: frontend/vitest.config.* has an added line naming '{}'"
WARN_SETUP = "WARN: frontend/src/test/setup.ts changed"
WARN_SCRIPT = 'WARN: the "test" line of frontend/package.json was added or removed'
WARNINGS = "VERIFY: PASS WITH WARNINGS"
SECTION = "== Test configuration =="  # printed only with a warning
WARNED_WORDS = re.compile(r"WARN: frontend/vitest\.config\.\* has an added line naming '(\w+)'")


@pytest.fixture
def wrepo(repo):
    """`repo` with the frontend files above on `main` (pushed), and a `feature` branch checked out."""
    (repo / "agent-kit.conf").write_text(CONF)
    for name, text in BASE_FILES.items():
        path = repo / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    commit_all(repo, "frontend baseline")
    git(repo, "push", "-q", "origin", "main")
    code, out = run_verify(repo)
    assert code == 0 and "VERIFY: PASS" in out and WARNINGS not in out, out
    assert NO_TESTS_MSG in out and SECTION not in out, out
    git(repo, "checkout", "-q", "-b", "feature")
    return repo


def append(repo, name, line):
    with open(repo / name, "a") as f:
        f.write(line + "\n")
    return commit_all(repo, f"change {name}")


def replace(repo, name, old, new):
    text = (repo / name).read_text()
    assert old in text
    (repo / name).write_text(text.replace(old, new))
    return commit_all(repo, f"change {name}")


def on_main(repo, change):
    """Commit `change()` on `main`, push it, and start a new branch from it."""
    git(repo, "checkout", "-q", "main")
    change()
    git(repo, "push", "-q", "origin", "main")
    git(repo, "checkout", "-q", "-b", "second")


def test_conf_holds_the_entries_the_tests_assume():
    conf = (ROOT / "agent-kit.conf").read_text()
    for entry in ("'tests/*'", "'*.test.*'", "'frontend/src/test/*'", "'*vitest.config.*'"):
        assert entry in conf


# --- markers -----------------------------------------------------------------------------------

# name -> the added line, in parts
FAILING_MARKERS = {
    "skip": ("it", ".sk", 'ip("a", () => {});'),
    "only": ("it", ".on", 'ly("a", () => {});'),
    "todo": ("it", ".to", 'do("a");'),
    "xit": ("x", "it", '("a", () => {});'),
    "xdescribe": ("x", "describe", '("a", () => {});'),
    "skipIf": ("it", ".skip", 'If(true)("a", () => {});'),
    "runIf": ("it", ".run", 'If(false)("a", () => {});'),
    "it_fails": ("it", ".fa", 'ils("a", () => {});'),
    "test_fails": ("test", ".fa", 'ils("a", () => {});'),
    "xtest": ("x", "test", '("a", () => {});'),
    "fit": ("f", "it", '("a", () => {});'),
    "fdescribe": ("f", "describe", '("a", () => {});'),
    "skip_each": ("it", ".sk", 'ip.each([1])("a", () => {});'),
    "only_each": ("describe", ".on", 'ly.each([1])("a", () => {});'),
}


@pytest.mark.parametrize("name", FAILING_MARKERS)
def test_marker_added_to_a_test_file_fails(wrepo, name):
    line = "".join(FAILING_MARKERS[name])
    append(wrepo, TEST_FILE, line)
    code, out = run_verify(wrepo)
    assert code == 1, out
    assert SKIP_MSG in out
    assert out.split(SKIP_MSG, 1)[1].split("\n\n", 1)[0].count(line) == 1, out
    assert "VERIFY: FAIL" in out


# name -> an added line that is not a marker
NOT_MARKERS = {
    "chart_fit": ("chart.f", "it(container);"),
    "benefit": ("const b = bene", "f", "it(3);"),
    "prefit": ("const prefit", "(1);"),
}


@pytest.mark.parametrize("name", NOT_MARKERS)
def test_line_that_only_looks_like_a_marker_does_not_fail(wrepo, name):
    line = "".join(NOT_MARKERS[name])
    append(wrepo, TEST_FILE, line)
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert SKIP_MSG not in out
    # the change was read: the diff section of the output lists the file
    assert TEST_FILE in out and "Assertion lines: 0 added, 0 removed" in out
    assert "VERIFY: PASS" in out


# --- vitest config -----------------------------------------------------------------------------

CONFIG_LINES = {
    "passWithNoTests": "  passWithNoTests: true,",
    "exclude": '  exclude: ["src/**/*.test.ts"],',
    "include": '  include: ["nothing/**"],',
    "retry": "  retry: 2,",
    "bail": "  bail: 1,",
}


@pytest.mark.parametrize("word", CONFIG_LINES)
def test_vitest_config_line_warns(wrepo, word):
    append(wrepo, VITEST, CONFIG_LINES[word])
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARNED_WORDS.findall(out) == [word], out
    assert out.count(SECTION) == 1
    assert CONFIG_LINES[word] in out
    assert WARNINGS in out
    assert (word == "include") == ("does not expand globs" in out)


@pytest.mark.parametrize("line", ["  retryable: true,", "  bailout();", "  const excluded = 1;"])
def test_vitest_config_line_with_the_word_inside_another_name_does_not_warn(wrepo, line):
    append(wrepo, VITEST, line)
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert VITEST in out and "Assertion lines: 0 added, 0 removed" in out
    assert WARNED_WORDS.findall(out) == []
    assert SECTION not in out
    assert "VERIFY: PASS" in out and WARNINGS not in out


def test_retry_false_outside_the_vitest_config_does_not_warn(wrepo):
    append(wrepo, SUPPORT_FILE, "export const o = { retry: false };")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert SUPPORT_FILE in out and "Assertion lines: 0 added, 0 removed" in out
    assert WARNED_WORDS.findall(out) == []
    assert SECTION not in out
    assert "VERIFY: PASS" in out and WARNINGS not in out


def test_removed_vitest_config_line_does_not_warn(wrepo):
    # only added lines are read; `main` gets a line that names a word, and the branch removes it
    on_main(wrepo, lambda: append(wrepo, VITEST, "  retry: 2,"))
    replace(wrepo, VITEST, "  retry: 2,\n", "")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert VITEST in out
    assert WARNED_WORDS.findall(out) == []
    assert SECTION not in out


def test_several_configuration_warnings_share_one_section(wrepo):
    append(wrepo, VITEST, "  retry: 2,")
    append(wrepo, VITEST, "  bail: 1,")
    append(wrepo, SETUP, "// changed")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARNED_WORDS.findall(out) == ["retry", "bail"]
    assert WARN_SETUP in out
    assert out.count(SECTION) == 1


# --- setup file --------------------------------------------------------------------------------


def test_setup_file_change_warns(wrepo):
    append(wrepo, SETUP, "// a harmless-looking line")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARN_SETUP in out
    assert out.count(SECTION) == 1
    assert WARNINGS in out


def test_other_support_file_change_does_not_warn_about_setup(wrepo):
    append(wrepo, SUPPORT_FILE, "export const r = 2;")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert SUPPORT_FILE in out and "Assertion lines: 0 added, 0 removed" in out
    assert WARN_SETUP not in out
    assert SECTION not in out


# --- package.json ------------------------------------------------------------------------------


def test_test_script_change_warns(wrepo):
    replace(wrepo, PACKAGE, '"vitest run"', '"vitest run --passWithNoTests"')
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARN_SCRIPT in out
    assert out.count(SECTION) == 1
    assert '"test": "vitest run --passWithNoTests"' in out and '-    "test": "vitest run"' in out
    assert WARNINGS in out
    # package.json is not a test file for this configuration
    assert NO_TESTS_MSG in out


def test_test_script_removal_warns(wrepo):
    replace(wrepo, PACKAGE, '    "test": "vitest run",\n', "")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARN_SCRIPT in out
    assert WARNINGS in out


def test_test_script_added_warns(wrepo):
    on_main(wrepo, lambda: replace(wrepo, PACKAGE, '    "test": "vitest run",\n', ""))
    replace(wrepo, PACKAGE, '    "test:watch"', '    "test": "vitest run",\n    "test:watch"')
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert WARN_SCRIPT in out


def test_other_package_entry_does_not_warn(wrepo):
    replace(wrepo, PACKAGE, '"test:watch": "vitest"', '"test:watch": "vitest --ui"')
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert '"test:watch"' not in out
    assert WARN_SCRIPT not in out
    assert SECTION not in out
    assert "VERIFY: PASS" in out and WARNINGS not in out
    assert NO_TESTS_MSG in out


# --- behaviour that stays the same ---------------------------------------------------------------


def test_deleting_a_test_file_still_fails(wrepo):
    git(wrepo, "rm", "-q", TEST_FILE)
    commit_all(wrepo, "delete a test file")
    code, out = run_verify(wrepo)
    assert code == 1, out
    assert DELETE_MSG in out and TEST_FILE in out


def test_removing_an_expect_line_still_warns(wrepo):
    replace(wrepo, TEST_FILE, "  expect(1).toBe(1);\n", "")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert "WARN: assertions removed or rewritten" in out
    assert "Assertion lines: 0 added, 1 removed" in out
    assert WARNINGS in out


def test_change_with_no_test_file_reports_no_test_files_changed(wrepo):
    (wrepo / "notes.txt").write_text("changed\n")
    commit_all(wrepo, "change notes")
    code, out = run_verify(wrepo)
    assert code == 0, out
    assert NO_TESTS_MSG in out and SECTION not in out
    assert "notes.txt" in out
    assert "VERIFY: PASS" in out and WARNINGS not in out
