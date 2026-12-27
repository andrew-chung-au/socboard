"""Print why a part of check.sh failed, as one line of at most 300 characters (#401).

    python3 observability/ci/reason.py <part> <exit code> <folder> <report>

`<folder>` is check.sh's own folder: `<part>` there holds the names that query.py wrote with `--failed-to`,
`stage` how far drift.sh came, and `junit.xml` pytest's result of the drift check. `<report>` is the report of
scripts/observability_check.py. A part that is not listed here, or whose file says nothing, gives `exit <n>`.

A reason holds only fixed text, known names, numbers and trace ids. A part's printed output is not read, and
neither is the text of a failed test: only its file and function, without the parameter. check.sh makes the
last check before it shows a reason. Standard library only, and run with the system's python3, so that a
broken `uv` does not hide the reason. Exit 0.
"""

import json
import re
import sys
import xml.etree.ElementTree as ElementTree
from collections.abc import Sequence
from pathlib import Path

import query

LIMIT = 300  # characters of a reason
MAX_TESTS = 10  # failed tests that are named
NAMES = {  # the names a part may give, for the parts that run query.py
    "readiness": tuple(query.READY_PATHS),
    "Grafana provisioning": (*(f"datasource {uid}" for uid in query.GRAFANA_DATASOURCES), "dashboard", "anonymous access"),
    "trace lookup and canary": tuple(query.CHECKS),
}
COLLECTOR_SIGNAL = "canary collector log"
SIGNALS = (  # the signals of observability_check.py's FAIL lines
    "tempo", "tempo search", "loki",
    "prometheus socboard_alert_time_to_queue_seconds_bucket", "prometheus socboard_probe_time_to_queue_seconds_bucket",
    "canary search", "canary tempo", "canary loki", "canary prometheus", COLLECTOR_SIGNAL,
)
FAIL_LINE = re.compile(rf"FAIL ({'|'.join(SIGNALS)}): (.*)", re.DOTALL)
# After the step's name this line holds what the app answered, so only the name is used.
TRAFFIC_LINE = re.compile(
    r"FAIL canary traffic: (sign-in|ingest of the canary alert|note|failed sign-in|ingest with a wrong key|queue with a wrong token): ", re.DOTALL
)
MISSING_ID = re.compile(r"^the trace id [0-9a-f]{32} is missing: ")


def fit(start: str, items: Sequence[str], separator: str) -> str:
    """`start` and as many whole items as LIMIT allows; "..." stands for the rest."""
    for count in range(len(items), 0, -1):
        text = start + separator.join([*items[:count], *(["..."] if count < len(items) else [])])
        if len(text) <= LIMIT:
            return text
    return (start + separator.join(items))[: LIMIT - 3] + "..."


def named(part: str, folder: Path) -> str | None:
    try:
        written = (folder / part).read_text(encoding="utf-8").splitlines()
    except (OSError, ValueError):
        return None
    return ", ".join(name for name in NAMES[part] if name in written) or None


def proof(part: str, report: Path, code: str) -> str | None:
    try:
        results = json.loads(report.read_text(encoding="utf-8"))["results"]
    except (OSError, ValueError, KeyError, TypeError):
        return f"exit {code}, no report"
    found = []
    for line in results if isinstance(results, list) else []:
        if traffic := TRAFFIC_LINE.match(str(line)):
            signal, why = "canary traffic", f"{traffic[1]} did not answer as expected"
        elif known := FAIL_LINE.fullmatch(str(line)):
            signal, why = known[1], MISSING_ID.sub("", known[2])
        else:
            continue
        if (signal == COLLECTOR_SIGNAL) == (part == "collector log"):
            found.append(f"{signal}: {why}")
    return fit("", found, "; ") if found else None


def name_of(case: ElementTree.Element) -> str:
    """`tests/test_x.py::test_y` from classname="tests.test_x" (or "tests.test_x.TestZ") and name="test_y[parameter]"."""
    path = re.fullmatch(r"((?:\w+\.)*?test_\w+)(?:\.\w+)*", case.get("classname", ""), re.ASCII)
    function = re.fullmatch(r"(\w+)(?:\[.*)?", case.get("name", ""), re.ASCII | re.DOTALL)
    return f"{path[1].replace('.', '/')}.py::{function[1]}" if path and function else "a test whose name cannot be shown"


def drift(folder: Path, code: str) -> str | None:
    try:
        stage = (folder / "stage").read_text(encoding="utf-8").strip()
    except (OSError, ValueError):
        return None
    if stage == "copy":
        return "the copy could not be prepared"
    if stage == "patch":
        return "the patch does not apply"
    if stage != "suite":
        return None
    try:
        cases = ElementTree.parse(folder / "junit.xml").getroot().iter("testcase")
        failed = [case for case in cases if case.find("failure") is not None or case.find("error") is not None]
    except (OSError, ElementTree.ParseError):
        failed = []
    if code != "1" or not failed:  # pytest exits 1 only when it ran the tests and some failed
        return f"the suite stopped with exit {code}"
    names = list(dict.fromkeys(name_of(case) for case in failed))
    return fit(f"{len(failed)} tests failed: ", names[:MAX_TESTS] + ["..."] * (len(names) > MAX_TESTS), ", ")


def reason(part: str, code: str, folder: Path, report: Path) -> str:
    if part in NAMES:
        found = named(part, folder)
    elif part in ("proof", "collector log"):
        found = proof(part, report, code)
    elif part == "drift check":
        found = drift(folder, code)
    else:
        found = None
    return found or f"exit {code}"


if __name__ == "__main__":
    print(reason(sys.argv[1], sys.argv[2], Path(sys.argv[3]), Path(sys.argv[4])))
