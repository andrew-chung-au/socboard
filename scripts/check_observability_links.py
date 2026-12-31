"""Check the links and the artifact retention statements in two docs (#416).

    python3 -B scripts/check_observability_links.py [--root <folder>]

Reads `README.md`, `_docs/reference/operations.md` and `.github/workflows/*.yml` under the root
(default: the repository root) and `git ls-files` run there. It makes no network call and writes no file.

Refused, one line each, `<file>:<line>: <reason>: <link or statement>`, then exit 1:
- a relative link to a path that is not listed by `git ls-files` (and is not a folder with a listed file
  under it), that starts with `/`, or whose `..` leaves the root;
- a link to a CI run on `https://github.com/` whose text lacks the word `run`;
- a link to an artifact download on github.com (`/actions/` then `/artifacts/`);
- a `](` outside a code span that does not start `[text](target)` with a one-word target;
- a retention statement (a line with the word `artifact`, a backticked name after it and `<n> days`) naming
  an artifact no workflow uploads, naming one whose upload step has no `retention-days` or one that is not a
  plain number, or giving more days than the workflow's `retention-days`.

With no refusal it prints `checked: <r> relative links, <f> fragment-only links skipped, <c> CI run links,
<s> retention statements` and exits 0. It exits 2 with one line, naming the path, when a doc file or the
workflows folder is missing, a doc or workflow file cannot be read (a folder, or not UTF-8 text), or
`git ls-files` fails. Other external links are not fetched or judged.
"""

import argparse
import posixpath
import re
import subprocess
import sys
from pathlib import Path

DOCS = ("README.md", "_docs/reference/operations.md")
WORKFLOWS = ".github/workflows"

TARGET = re.compile(r"[^\s()<>]+\)")
SCHEME = re.compile(r"[A-Za-z]+:")
RUN_LINK = re.compile(r"https://github\.com/[^/]+/[^/]+/actions/runs/\d+(?:[/?#]|$)")
ARTIFACT_LINK = re.compile(r"https?://github\.com/.*/actions/.*/artifacts/")
RUN_WORD = re.compile(r"\brun\b", re.IGNORECASE)
CODE_SPAN = re.compile(r"(?<!`)(`+)(?!`).+?(?<!`)\1(?!`)")
FENCE = re.compile(r"\s*(`{3,}|~{3,})")
STATEMENT = re.compile(r"\bartifact\b[^`]*`([^`]+)`")
DAYS = re.compile(r"(\d+) days")
UPLOAD = re.compile(r"(\s*)(- )?uses:\s*actions/upload-artifact(?:@\S+)?\s*(?:#.*)?")
KEY = re.compile(r"(name|retention-days):\s*(.*?)\s*(?:\s#.*)?")


class Missing(Exception):
    """A required input is absent or cannot be read; the message names it."""


def read_lines(path: Path, name: str) -> list[str]:
    """The lines of a UTF-8 text file; a file that cannot be read raises Missing naming it."""
    try:
        return path.read_text(encoding="utf-8").splitlines()
    except UnicodeDecodeError:
        raise Missing(f"{name}: cannot be read: not UTF-8 text")
    except IsADirectoryError:
        raise Missing(f"{name}: cannot be read: is a folder")
    except OSError as error:
        raise Missing(f"{name}: cannot be read: {error.strerror or type(error).__name__}")


def indent(line: str) -> int:
    return len(line) - len(line.lstrip())


def links(line: str):
    """Yield (target, text) for each link on a line, or (None, snippet) for an unreadable `](`."""
    # shortcut: spans and link text are matched within one line and indented code blocks are not recognised, so a
    # link whose text starts on an earlier line is refused as unreadable and a `](` in a multi-line span or an
    # indented block is read as a link; upgrade when a doc needs either.
    masked = CODE_SPAN.sub(lambda m: " " * len(m[0]), line)
    for m in re.finditer(r"\]\(", masked):
        target = TARGET.match(masked, m.end())
        depth, i = 1, m.start()
        while depth and i > 0:
            i -= 1
            depth += {"]": 1, "[": -1}.get(masked[i], 0)
        if target is None or depth:
            yield None, line[m.start():].split(")")[0] + ")" if ")" in line[m.start():] else line[m.start():]
        else:
            yield target[0][:-1], line[i + 1:m.start()]


def listed_paths(root: Path) -> tuple[set[str], set[str]]:
    """The files `git ls-files` lists in root, and every folder above them."""
    try:
        out = subprocess.run(["git", "ls-files", "-z"], cwd=root, check=True, capture_output=True, text=True).stdout
    except (OSError, subprocess.CalledProcessError) as error:
        raise Missing(f"{root}: git ls-files failed ({type(error).__name__})")
    files = set(filter(None, out.split("\0")))
    return files, {str(parent) for f in files for parent in Path(f).parents}


def retentions(root: Path) -> dict[str, list[int | None]]:
    """Per artifact name, the `retention-days` of each upload-artifact step (None when absent or not a plain number)."""
    found: dict[str, list[int | None]] = {}
    for workflow in sorted((root / WORKFLOWS).glob("*.yml")):
        lines = read_lines(workflow, workflow.relative_to(root).as_posix())
        for i, line in enumerate(lines):
            uses = UPLOAD.fullmatch(line)
            if not uses:
                continue
            key = len(uses[1]) + (2 if uses[2] else 0)
            start = i
            while start > 0 and not (lines[start].lstrip().startswith("- ") and indent(lines[start]) == key - 2):
                start -= 1
            end = i + 1
            while end < len(lines) and (not lines[end].strip() or indent(lines[end]) >= key):
                end += 1
            block = lines[start:end]
            with_at = next((n for n, text in enumerate(block) if text.strip() == "with:" and indent(text) == key), None)
            if with_at is None:
                continue
            body = [text for text in block[with_at + 1:] if text.strip()]
            values = {}
            for text in body:
                if indent(text) == indent(body[0]) and (kv := KEY.fullmatch(text.strip())):
                    values[kv[1]] = kv[2].strip("'\"")
            if "name" in values:
                days = values.get("retention-days", "")
                found.setdefault(values["name"], []).append(int(days) if days.isdecimal() else None)
    return found


def check(root: Path) -> tuple[list[str], tuple[int, int, int, int]]:
    for needed in (*DOCS, WORKFLOWS):
        if not (root / needed).exists():
            raise Missing(f"{needed}: not found under {root}")
    files, folders = listed_paths(root)
    uploads = retentions(root)
    refusals: list[str] = []
    relative = fragments = runs = statements = 0
    for doc in DOCS:
        fence = None
        for number, line in enumerate(read_lines(root / doc, doc), 1):
            def refuse(reason, shown):
                refusals.append(f"{doc}:{number}: {reason}: {shown}")

            statement = STATEMENT.search(line)
            if statement and DAYS.search(line):
                statements += 1
                kept = uploads.get(statement[1])
                if kept is None:
                    refuse("artifact not uploaded by any workflow", line.strip())
                elif None in kept:
                    refuse("workflow retention-days missing or not a plain number", line.strip())
                elif any(int(days) > min(kept) for days in DAYS.findall(line)):
                    refuse(f"retention longer than the workflow's {min(kept)} days", line.strip())
            fenced = FENCE.match(line)
            if fence:
                if fenced and fenced[1][0] == fence[0] and len(fenced[1]) >= len(fence):
                    fence = None
                continue
            if fenced:
                fence = fenced[1]
                continue
            for target, text in links(line):
                if target is None:
                    refuse("unreadable link", text)
                elif target.startswith("#"):
                    fragments += 1
                elif SCHEME.match(target):
                    if ARTIFACT_LINK.match(target):
                        refuse("artifact download link", target)
                    elif RUN_LINK.match(target):
                        runs += 1
                        if not RUN_WORD.search(text):
                            refuse("CI run link text lacks the word run", target)
                else:
                    relative += 1
                    path = target.split("#")[0]
                    joined = posixpath.normpath(posixpath.join(posixpath.dirname(doc), path))
                    if path.startswith("/"):
                        refuse("link starts with /", target)
                    elif joined == ".." or joined.startswith("../"):
                        refuse("link leaves the repository", target)
                    elif joined not in files and joined not in folders and not (joined == "." and files):
                        refuse("link target is not a tracked file or folder", target)
    return refusals, (relative, fragments, runs, statements)


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description="Check the links and retention statements in README.md and operations.md.")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    root = parser.parse_args(argv).root
    try:
        refusals, (relative, fragments, runs, statements) = check(root)
    except Missing as error:
        print(error, file=sys.stderr)
        return 2
    if refusals:
        print("\n".join(refusals))
        return 1
    print(f"checked: {relative} relative links, {fragments} fragment-only links skipped, "
          f"{runs} CI run links, {statements} retention statements")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
