"""Finish and check the hosted demo's files (#393), after Vite built them into a folder.

    python3 scripts/demo_site.py <folder> <base path>      (make demo-build runs it)

It puts the Content-Security-Policy at the top of index.html's head and copies index.html to 404.html,
which GitHub Pages serves for any address that is not a file. Then it checks the folder. Standard library
only.

Exit 0 when nothing is found. Exit 1 with one line per finding, naming the file and the reason, never a
matched value. Exit 2 when the arguments are wrong or a pattern in the secret list does not compile.

Refused: a missing index.html; a script, style or icon of index.html from outside the base path; no demo
accounts (the mock was off); a host other than ALLOWED_HOSTS in an HTML, script or style file; a line that
matches _docs/agent-kit/scripts/secret-patterns.txt; server or worker output.
"""

import fnmatch
import posixpath
import re
import sys
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote

from check_image_files import SERVER_OUTPUT_NAMES, load_secret_patterns

POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
    "img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'"
)
POLICY_TAG = f'<meta http-equiv="Content-Security-Policy" content="{POLICY}" />'
DEMO_ACCOUNTS = ("analyst-a-pass", "analyst-b-pass", "lead-pass")
# Fixed texts inside the libraries, never requested.
ALLOWED_HOSTS = {"localhost", "www.w3.org", "react.dev"}
# The part between the slashes, also where a script writes them as \/.
AUTHORITY = re.compile(r"""https?:(?:\\?/){2}([^/\\?#\s"'`<>)]*)""", re.IGNORECASE)
TEXT_SUFFIXES = (".html", ".js", ".css")


class LoadedAddresses(HTMLParser):
    """Every address the page loads by itself: each `src`, and the `href` of each link element."""

    def __init__(self) -> None:
        super().__init__()
        self.found: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.found += [value or "" for name, value in attrs if name == "src" or (tag == "link" and name == "href")]


def under_base(address: str, base: str) -> bool:
    return address.startswith(base) and posixpath.normpath(unquote(address)).startswith(base)


def host(authority: str) -> str:
    """The host of `user@host:port`, in lower case."""
    return authority.rpartition("@")[2].partition(":")[0].lower()


def check(site: Path, base: str) -> list[str]:
    """One line per finding; empty when the folder is clean. Raises re.error for a bad secret pattern."""
    secret_patterns = load_secret_patterns()
    findings = []
    accounts = set()
    for path in sorted(site.rglob("*")):
        relative = path.relative_to(site).as_posix()
        if any(fnmatch.fnmatchcase(path.name, pattern) for pattern in SERVER_OUTPUT_NAMES):
            findings.append(f"{relative}: server or worker output in the build")
        if not path.is_file():
            continue
        text = path.read_bytes().decode("latin-1")  # reads every byte, so nothing is skipped
        accounts.update(account for account in DEMO_ACCOUNTS if account in text)
        if path.suffix.lower() in TEXT_SUFFIXES and {host(a) for a in AUTHORITY.findall(text)} - ALLOWED_HOSTS:
            findings.append(f"{relative}: names a host that is not on the allowed list")
        for number, pattern in secret_patterns:
            if any(pattern.search(line) for line in text.splitlines()):
                findings.append(f"{relative}: matches secret-patterns.txt line {number}")
    page = LoadedAddresses()
    page.feed((site / "index.html").read_text(encoding="utf-8"))
    if not all(under_base(address.strip(), base) for address in page.found):
        findings.append("index.html: loads a script, style or icon from outside the base path")
    if accounts != set(DEMO_ACCOUNTS):
        findings.append("index.html and its scripts: the demo accounts are not in them, so the mock was off")
    return findings


def finish(site: Path) -> None:
    """Add the policy before anything index.html loads, and make 404.html the same page."""
    index = site / "index.html"
    page = index.read_text(encoding="utf-8")
    if "<head>" not in page:
        raise ValueError("index.html: has no <head> to hold the Content-Security-Policy")
    page = page.replace("<head>", f"<head>\n    {POLICY_TAG}", 1)
    for name in ("index.html", "404.html"):
        (site / name).write_text(page, encoding="utf-8")


def main(argv: list[str]) -> int:
    if len(argv) != 3 or not re.fullmatch(r"/([\w.-]+/)*", argv[2]):
        print("usage: demo_site.py <folder of the built demo> <base path, such as /socboard/>", file=sys.stderr)
        return 2
    site, base = Path(argv[1]), argv[2]
    try:
        finish(site)
        findings = check(site, base)
    except FileNotFoundError:
        findings = ["index.html: is missing"]
    except ValueError as error:
        findings = [str(error)]
    except re.error as error:
        print(f"demo_site: a pattern in the secret list does not compile ({error.msg}); nothing was checked", file=sys.stderr)
        return 2
    for line in findings:
        print(f"demo_site: {line}", file=sys.stderr)
    if findings:
        return 1
    print(f"demo_site: {site} has the policy, 404.html, the demo accounts and no finding")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
