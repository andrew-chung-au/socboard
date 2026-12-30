"""Tests for scripts/check_observability_links.py (#416), over throwaway git repositories and the real one."""

import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
SCRIPT = ROOT / "scripts" / "check_observability_links.py"
OPS = "_docs/reference/operations.md"
WORKFLOW = ".github/workflows/w.yml"
NO_REFUSAL = "checked: {r} relative links, {f} fragment-only links skipped, {c} CI run links, {s} retention statements\n"

UPLOAD = """name: w
jobs:
  j:
    steps:
      - name: first
        run: echo hi
      - name: keep
        uses: actions/upload-artifact@v4
        with:
          name: {name}
          path: |
            out/a
            retention-days: 999
{retention}      - name: last
        run: echo bye
"""


def upload(name="x", retention="          retention-days: 7\n"):
    return UPLOAD.format(name=name, retention=retention)


def make_repo(tmp_path, readme="", ops="", workflow=None, files=(), ignored=()):
    """A git repository holding the two docs, one workflow and the extra files, all added to the index."""
    repo = tmp_path / "repo"
    repo.mkdir()
    texts = {"README.md": readme, OPS: ops, WORKFLOW: upload() if workflow is None else workflow}
    texts.update({name: "x\n" for name in files})
    texts[".gitignore"] = "ignored.png\n"
    for name, text in texts.items():
        (repo / name).parent.mkdir(parents=True, exist_ok=True)
        (repo / name).write_text(text, encoding="utf-8")
    for name in ignored:
        (repo / name).write_text("x\n", encoding="utf-8")
        assert (repo / name).exists()
    subprocess.run(["git", "init", "-q"], cwd=repo, check=True)
    subprocess.run(["git", "add", *texts], cwd=repo, check=True)
    listed = subprocess.run(["git", "ls-files"], cwd=repo, check=True, capture_output=True, text=True).stdout.split()
    assert set(listed) == set(texts), listed
    return repo


def run(repo):
    done = subprocess.run([sys.executable, "-B", str(SCRIPT), "--root", str(repo)], capture_output=True, text=True)
    return done.returncode, done.stdout, done.stderr


def refused(repo, expected_line):
    code, out, err = run(repo)
    assert (code, err) == (1, "")
    assert out.splitlines() == [expected_line]


def passes(repo, **counts):
    counts = {"r": 0, "f": 0, "c": 0, "s": 0, **counts}
    assert run(repo) == (0, NO_REFUSAL.format(**counts), "")


# Links refused

def test_link_to_a_missing_file_is_refused_with_file_and_line(tmp_path):
    repo = make_repo(tmp_path, readme="a\n\n[x](_docs/evidence/observability/no-such-file.png)\n")
    refused(repo, "README.md:3: link target is not a tracked file or folder: _docs/evidence/observability/no-such-file.png")


def test_link_to_a_git_ignored_file_that_exists_is_refused(tmp_path):
    repo = make_repo(tmp_path, readme="[x](ignored.png)\n", ignored=["ignored.png"])
    refused(repo, "README.md:1: link target is not a tracked file or folder: ignored.png")


def test_link_starting_with_a_slash_is_refused(tmp_path):
    repo = make_repo(tmp_path, readme="[x](/README.md)\n")
    refused(repo, "README.md:1: link starts with /: /README.md")


def test_link_leaving_the_root_is_refused(tmp_path):
    repo = make_repo(tmp_path, readme="[x](../../../x)\n")
    refused(repo, "README.md:1: link leaves the repository: ../../../x")


def test_relative_link_in_the_operations_file_is_read_from_its_own_folder(tmp_path):
    repo = make_repo(tmp_path, ops="[x](README.md)\n")
    refused(repo, f"{OPS}:1: link target is not a tracked file or folder: README.md")


def test_ci_run_link_without_the_word_run_is_refused(tmp_path):
    repo = make_repo(tmp_path, readme="[CI proof](https://github.com/o/r/actions/runs/1)\n")
    refused(repo, "README.md:1: CI run link text lacks the word run: https://github.com/o/r/actions/runs/1")


def test_the_word_run_must_be_a_whole_word(tmp_path):
    repo = make_repo(tmp_path, readme="[runs](https://github.com/o/r/actions/runs/1)\n")
    refused(repo, "README.md:1: CI run link text lacks the word run: https://github.com/o/r/actions/runs/1")


def test_artifact_download_link_is_refused_even_with_run_in_its_text(tmp_path):
    repo = make_repo(tmp_path, readme="[the run artifact](https://github.com/o/r/actions/runs/1/artifacts/2)\n")
    refused(repo, "README.md:1: artifact download link: https://github.com/o/r/actions/runs/1/artifacts/2")


def test_target_with_a_space_is_refused_as_unreadable(tmp_path):
    repo = make_repo(tmp_path, readme="[x](a b)\n")
    refused(repo, "README.md:1: unreadable link: ](a b)")


def test_target_with_a_title_or_angle_brackets_is_refused_as_unreadable(tmp_path):
    repo = make_repo(tmp_path, readme='[x](README.md "t")\n[y](<README.md>)\n')
    code, out, _ = run(repo)
    assert code == 1
    assert [line.split(": ")[:2] for line in out.splitlines()] == [["README.md:1", "unreadable link"], ["README.md:2", "unreadable link"]]


def test_closing_bracket_without_an_opening_one_is_refused_as_unreadable(tmp_path):
    repo = make_repo(tmp_path, readme="text](README.md)\n")
    refused(repo, "README.md:1: unreadable link: ](README.md)")


# Links accepted

def test_ci_run_link_with_the_word_run_passes(tmp_path):
    repo = make_repo(tmp_path, readme="[run 1](https://github.com/o/r/actions/runs/1) and [that run](https://github.com/o/r/actions/runs/2?x=1#y)\n")
    passes(repo, c=2)


def test_the_word_run_is_matched_in_any_case(tmp_path):
    repo = make_repo(tmp_path, readme="[Run 1](https://github.com/o/r/actions/runs/1) [A RUN](https://github.com/o/r/actions/runs/2)\n")
    passes(repo, c=2)


def test_link_to_a_tracked_file_with_a_fragment_passes(tmp_path):
    repo = make_repo(tmp_path, readme="[x](docs/a.md#heading)\n", files=["docs/a.md"])
    passes(repo, r=1)


def test_link_to_a_tracked_folder_passes(tmp_path):
    repo = make_repo(tmp_path, readme="[a](docs/) [b](docs) [c](.github/workflows/)\n", files=["docs/a.md"])
    passes(repo, r=3)


def test_dot_dot_inside_the_repository_passes(tmp_path):
    repo = make_repo(tmp_path, ops="[x](../../README.md) [y](./../reference/../../README.md)\n")
    passes(repo, r=2)


def test_links_in_a_code_span_or_a_fenced_block_are_not_read(tmp_path):
    repo = make_repo(tmp_path, readme="`[x](missing.md)` and ``a ` [y](missing.md)``\n\n```\n[z](missing.md)\n[bad](a b)\n```\n~~~\n[w](missing.md)\n~~~\n")
    passes(repo)


def test_a_link_after_a_fenced_block_is_read_again(tmp_path):
    repo = make_repo(tmp_path, readme="```\n[z](missing.md)\n```\n[x](missing.md)\n")
    refused(repo, "README.md:4: link target is not a tracked file or folder: missing.md")


def test_fragment_only_link_is_skipped(tmp_path):
    repo = make_repo(tmp_path, readme="[x](#top)\n")
    passes(repo, f=1)


def test_external_links_other_than_runs_are_not_judged(tmp_path):
    readme = "[a](https://example.org/x) [b](mailto:a@b.c) [c](https://github.com/o/r/actions) [d](https://github.com/o/r/pull/1)\n"
    passes(make_repo(tmp_path, readme=readme))


def test_both_targets_of_a_badge_count(tmp_path):
    readme = "[![v](https://github.com/o/r/actions/workflows/v.yml/badge.svg)](https://github.com/o/r/actions/workflows/v.yml)\n"
    passes(make_repo(tmp_path, readme=readme))
    repo = tmp_path / "second"
    repo.mkdir()
    repo = make_repo(repo, readme="[![v](missing.png)](missing.md)\n")
    code, out, _ = run(repo)
    assert code == 1
    assert [line.rsplit(": ", 1)[1] for line in out.splitlines()] == ["missing.png", "missing.md"]


# Retention statements

def test_retention_longer_than_the_workflow_is_refused(tmp_path):
    line = "the artifact `x` is kept 30 days"
    repo = make_repo(tmp_path, ops=f"{line}\n")
    refused(repo, f"{OPS}:1: retention longer than the workflow's 7 days: {line}")


def test_retention_equal_to_the_workflow_passes(tmp_path):
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n")
    passes(repo, s=1)


def test_artifact_no_workflow_uploads_is_refused(tmp_path):
    line = "the artifact `y` is kept 7 days"
    repo = make_repo(tmp_path, readme=f"{line}\n")
    refused(repo, f"README.md:1: artifact not uploaded by any workflow: {line}")


def test_a_line_with_two_numbers_is_refused_when_one_is_too_long(tmp_path):
    line = "the artifact `x` is kept 7 days (30 days for the others)"
    repo = make_repo(tmp_path, ops=f"{line}\n")
    refused(repo, f"{OPS}:1: retention longer than the workflow's 7 days: {line}")


def test_the_smallest_retention_of_several_uploading_steps_counts(tmp_path):
    workflow = upload(retention="          retention-days: 30\n") + upload(retention="          retention-days: 5\n")
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n", workflow=workflow)
    refused(repo, f"{OPS}:1: retention longer than the workflow's 5 days: the artifact `x` is kept 7 days")


def test_upload_step_without_retention_days_is_refused(tmp_path):
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n", workflow=upload(retention=""))
    refused(repo, f"{OPS}:1: workflow retention-days missing or not a plain number: the artifact `x` is kept 7 days")


def test_upload_step_with_a_retention_that_is_not_a_number_is_refused(tmp_path):
    workflow = upload(retention="          retention-days: ${{ vars.DAYS }}\n")
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n", workflow=workflow)
    refused(repo, f"{OPS}:1: workflow retention-days missing or not a plain number: the artifact `x` is kept 7 days")


def test_retention_days_outside_the_with_block_of_the_step_is_not_used(tmp_path):
    # the fixture's `path: |` text holds a `retention-days: 999` line and a later step sets 90; neither belongs to the step that uploads `x`
    workflow = upload(retention="") + "      - name: other\n        with:\n          retention-days: 90\n"
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n", workflow=workflow)
    refused(repo, f"{OPS}:1: workflow retention-days missing or not a plain number: the artifact `x` is kept 7 days")


def test_a_line_with_days_and_no_artifact_name_is_left_out(tmp_path):
    ops = "kept 30 days\nthe artifact is kept 30 days\nthe `x` artifact is kept 30 days\nthe artifacts `x` are kept 30 days\nthe artifact `x` is kept\n"
    passes(make_repo(tmp_path, ops=ops))


def test_a_workflow_step_that_is_not_upload_artifact_does_not_count(tmp_path):
    workflow = upload().replace("actions/upload-artifact@v4", "actions/download-artifact@v4")
    repo = make_repo(tmp_path, ops="the artifact `x` is kept 7 days\n", workflow=workflow)
    refused(repo, f"{OPS}:1: artifact not uploaded by any workflow: the artifact `x` is kept 7 days")


# Exit 2 and options

@pytest.mark.parametrize("missing", ["README.md", OPS, ".github/workflows"])
def test_missing_input_exits_2_naming_the_path(tmp_path, missing):
    repo = make_repo(tmp_path)
    target = repo / missing
    if target.is_dir():
        for child in target.iterdir():
            child.unlink()
        target.rmdir()
    else:
        target.unlink()
    assert not target.exists()
    code, out, err = run(repo)
    assert (code, out) == (2, "")
    assert err.startswith(f"{missing}: not found")


def exits_2_with_one_line(repo, name, reason):
    code, out, err = run(repo)
    assert (code, out) == (2, "")
    assert err == f"{name}: cannot be read: {reason}\n"


def test_a_non_utf8_doc_exits_2_naming_the_file(tmp_path):
    repo = make_repo(tmp_path)
    (repo / OPS).write_bytes(b"caf\xe9 \xff\n")
    exits_2_with_one_line(repo, OPS, "not UTF-8 text")


def test_a_non_utf8_workflow_exits_2_naming_the_file(tmp_path):
    repo = make_repo(tmp_path)
    (repo / WORKFLOW).write_bytes(b"name: \xff\xfe\n")
    exits_2_with_one_line(repo, WORKFLOW, "not UTF-8 text")


def test_a_doc_path_that_is_a_folder_exits_2_naming_the_file(tmp_path):
    repo = make_repo(tmp_path)
    (repo / "README.md").unlink()
    (repo / "README.md").mkdir()
    assert (repo / "README.md").is_dir()
    exits_2_with_one_line(repo, "README.md", "is a folder")


def test_a_workflow_path_that_is_a_folder_exits_2_naming_the_file(tmp_path):
    repo = make_repo(tmp_path)
    (repo / ".github" / "workflows" / "x.yml").mkdir()
    exits_2_with_one_line(repo, ".github/workflows/x.yml", "is a folder")


def test_folder_that_is_not_a_git_repository_exits_2(tmp_path):
    repo = make_repo(tmp_path)
    for child in (repo / ".git").iterdir():
        if child.is_file():
            child.unlink()
    code, out, err = run(repo)
    assert (code, out) == (2, "")
    assert "git ls-files failed" in err


def test_the_checker_writes_no_file(tmp_path):
    repo = make_repo(tmp_path, readme="[x](README.md)\n")
    before = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if ".git/" not in p.as_posix() + "/")
    passes(repo, r=1)
    after = sorted(p.relative_to(repo).as_posix() for p in repo.rglob("*") if ".git/" not in p.as_posix() + "/")
    assert before == after and "README.md" in before


# The real repository

def test_the_committed_docs_pass_with_the_counts_of_the_replay():
    done = subprocess.run([sys.executable, "-B", str(SCRIPT)], cwd=ROOT, capture_output=True, text=True)
    assert (done.returncode, done.stdout, done.stderr) == (0, NO_REFUSAL.format(r=71, f=3, c=7, s=2), "")
