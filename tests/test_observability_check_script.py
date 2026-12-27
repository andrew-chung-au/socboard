"""Tests for observability/ci/check.sh and its reasons (#401): the named parts, the annotations, the table, the limit.

No Docker, no network. Each run is a copy of check.sh in a folder of its own, with stand-ins on the PATH
for `docker`, `uv` and `node`: a stand-in does nothing and exits 0 unless the test gives it a few lines of
shell. drift.sh is the real one, on that small folder and with a small patch, so the project's own suite is never started from
here. Every run gets its own GITHUB_* variables, so nothing reaches the summary of a real CI run, also when
the drift check runs this file. Every value is synthetic.
"""

import importlib.util
import json
import os
import signal
import subprocess
import sys
import time
from pathlib import Path

import pytest
from observability_support import canaries as contract_canaries

ROOT = Path(__file__).resolve().parent.parent
PARTS = [
    "set-up", "rendered configuration", "stack start", "readiness", "Grafana provisioning", "memory report", "emitter",
    "trace lookup and canary", "proof", "collector log", "proof report", "screenshots", "drift check",
]
CANARY = contract_canaries()["token"]
PASSWORD, TITLE = "Zq7-synthetic-lead-secret", "SYNTHETIC made-up alert title"
NOISE = f"echo 'password {PASSWORD} title {TITLE} value {CANARY}'\necho 'the same on the other stream: {PASSWORD} {CANARY}' >&2\n"
TRACE = "4bf92f3577b34da6a3ce929d0e0e4736"

UV = """#!/bin/bash
case "$*" in
  "sync --locked") key=sync ;;
  *compose_secrets.py) key=stack-secrets ;;
  *observability_secrets.py) key=grafana-secrets ;;
  *rendered.py*) cat > /dev/null; key=rendered ;;
  *"query.py ready"*) key=ready ;;
  *"query.py grafana"*) key=grafana ;;
  *"query.py absent"*) key=absent ;;
  *"query.py find"*) key=find ;;
  *emitter.py*) key=emitter ;;
  *"observability_check.py run"*) key=proof ;;
  *"observability_check.py collector-log"*) key=collector-log ;;
  *"observability_check.py show"*) key=show ;;
  *observability_probe.py*) key=probe; echo "trace=TRACE case=1 delay=0.1" ;;
  *pytest*) key=pytest ;;
  *) echo "stand-in uv: unexpected: $*"; exit 99 ;;
esac
""".replace("TRACE", TRACE)
DOCKER = """#!/bin/bash
case "$*" in
  *" config "*) key=config; echo '{}' ;;
  *" up "*) key=up ;;
  *" logs --no-color otel-collector") key=collector-output ;;
  *" logs --no-color --tail=40") key=last-logs ;;
  *" down "*) key=down ;;
  "stats "*) key=stats ;;
  *) echo "stand-in docker: unexpected: $*"; exit 99 ;;
esac
"""
NODE = "#!/bin/bash\nkey=node\n"
# Every call is kept; the test's own lines for the call, when it gave some, run last and decide the exit code.
TAIL = 'echo "$key $*" >> "$STAND_IN/calls"\nif [ -f "$STAND_IN/$key.sh" ]; then . "$STAND_IN/$key.sh"; fi\n'

PATCH = "--- a/file.txt\n+++ b/file.txt\n@@ -1 +1 @@\n-as it is\n+with the defect\n"


def report(*lines):
    """The lines of a stand-in proof that leaves a report with these results."""
    return f"cat > .scratch/observability/check.json <<'END'\n{json.dumps({'results': list(lines)})}\nEND\n"


def junit(*tests):
    """The lines of a stand-in pytest that leaves a JUnit file: one passed test and these failed (classname, name)."""
    cases = "".join(f'<testcase classname="{c}" name="{n}"><failure message="{PASSWORD}">{CANARY}</failure></testcase>' for c, n in tests)
    return f"""last="${{@: -1}}"\ncat > "${{last#--junitxml=}}" <<'END'
<testsuites><testsuite><testcase classname="tests.test_a" name="test_passed"/>{cases}</testsuite></testsuites>\nEND\n"""


def names(*lines):
    """The lines of a stand-in query.py that writes these names to its --failed-to file (the last argument)."""
    return "".join(f'echo "{line}" >> "${{@: -1}}"\n' for line in lines)


class Script:
    """One copy of check.sh with its stand-ins."""

    def __init__(self, tmp_path):
        self.repo, self.stand_in, self.temp = tmp_path / "repo", tmp_path / "stand-in", tmp_path / "temp"
        self.summary, self.shots = tmp_path / "summary.md", tmp_path / "shots"
        for folder in (self.repo, self.stand_in / "bin", self.temp, self.shots):
            folder.mkdir(parents=True)
        for name in ("observability/ci/check.sh", "observability/ci/query.py", "observability/ci/reason.py", "observability/drill/drift.sh"):
            self.write(name, (ROOT / name).read_text(encoding="utf-8"))
        self.write("observability/drill/defect.patch", PATCH)
        self.write("file.txt", "as it is\n")
        self.replace("  sleep 15\n", "")
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        for name, text in (("uv", UV + TAIL), ("docker", DOCKER + TAIL), ("node", NODE + TAIL)):
            file = self.stand_in / "bin" / name
            file.write_text(text, encoding="utf-8")
            file.chmod(0o755)
        self.env = {
            "PATH": f"{self.stand_in / 'bin'}:{os.environ['PATH']}", "HOME": str(tmp_path), "TMPDIR": str(self.temp), "STAND_IN": str(self.stand_in),
            "GITHUB_ACTIONS": "true", "GITHUB_STEP_SUMMARY": str(self.summary), "SCREENSHOT_DIR": str(self.shots),
        }

    def write(self, name, text):
        (self.repo / name).parent.mkdir(parents=True, exist_ok=True)
        (self.repo / name).write_text(text, encoding="utf-8")

    def replace(self, old, new):
        file = self.repo / "observability" / "ci" / "check.sh"
        text = file.read_text(encoding="utf-8")
        assert text.count(old) == 1, old
        file.write_text(text.replace(old, new), encoding="utf-8")

    def on(self, key, lines):
        (self.stand_in / f"{key}.sh").write_text(lines, encoding="utf-8")
        return self

    def start(self):
        (self.stand_in / "calls").unlink(missing_ok=True)  # an earlier run's
        return subprocess.Popen(["bash", "observability/ci/check.sh"], cwd=self.repo, env=self.env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def finish(self, process):
        self.output = process.communicate(timeout=120)[0]
        self.code = process.returncode
        assert self.calls().count("down") == 1, self.output  # the stack is removed on every path, and only once
        assert list(self.temp.iterdir()) == []  # and nothing is left behind
        return self

    def run(self):
        return self.finish(self.start())

    def calls(self, key=None):
        lines = (self.stand_in / "calls").read_text(encoding="utf-8").splitlines()
        return [line.split(" ")[0] for line in lines] if key is None else [line for line in lines if line.split(" ")[0] == key]

    def annotations(self):
        """The error annotations as the runner reads the output: no command counts between a stop and its token."""
        found, token = [], None
        for line in self.output.splitlines():
            if token is not None:
                token = None if line == f"::{token}::" else token
            elif line.startswith("::stop-commands::"):
                token = line.removeprefix("::stop-commands::")
                assert len(token) == 32
            elif line.startswith("::"):
                assert line.startswith("::error title=Observability check::"), line
                found.append(line.removeprefix("::error title=Observability check::"))
        assert token is None  # commands are on again at the end
        return found

    def table(self):
        rows = [line.strip("| ").split(" | ", 1) for line in self.summary.read_text(encoding="utf-8").splitlines() if line.startswith("| ")]
        assert rows[:2] == [["Part", "Result"], ["---", "---"]]
        assert [part for part, _ in rows[2:]] == PARTS
        return dict(rows[2:])


@pytest.fixture
def script(tmp_path):
    return Script(tmp_path)


def test_every_part_passes_and_the_emitters_id_starts_with_0(script):
    script.run()
    assert script.code == 0, script.output
    assert script.annotations() == [] and script.table() == dict.fromkeys(PARTS, "passed")
    trace_id = script.calls("emitter")[0].split("--trace-id ")[1].split(" ")[0]
    assert len(trace_id) == 32 and trace_id.startswith("0") and trace_id.strip("0")
    assert f"--listed-id {trace_id} " in script.calls("proof")[0] and f"absent {trace_id} CANARY-" in script.calls("absent")[0]
    order = ["sync", "stack-secrets", "grafana-secrets", "config", "rendered", "up", "ready", "grafana", "stats", "emitter", "absent", "proof",
             "collector-output", "collector-log", "show", "probe", "find", "node", "pytest", "last-logs", "down"]
    assert list(dict.fromkeys(sorted(script.calls(), key=order.index))) == order  # every stand-in was used, and no other
    assert [call for call in dict.fromkeys(script.calls()) if call not in ("config", "rendered")] == [call for call in order if call not in ("config", "rendered")]


HARD = {  # part: (the call that fails, its lines, the exit code, the reason)
    "set-up": ("sync", "exit 3", 3, "exit 3"),
    "rendered configuration": ("rendered", "exit 1", 1, "exit 1"),
    "stack start": ("up", "exit 17", 17, "exit 17"),
    "readiness": ("ready", names("collector", "loki", TITLE) + "exit 1", 1, "loki, collector"),
    "Grafana provisioning": ("grafana", names("datasource tempo", "dashboard", "dashboard", "anonymous access", CANARY) + "exit 1", 1, "datasource tempo, dashboard, anonymous access"),
    "memory report": ("stats", "exit 1", 1, "exit 1"),
    "emitter": ("emitter", "exit 2", 2, "exit 2"),
    "trace lookup and canary": ("absent", names("tempo") + "exit 1", 1, "tempo"),
    "screenshots": ("node", "exit 4", 4, "exit 4"),
}
GOES_ON = {
    "proof": ("proof", report("tempo: found", f"FAIL loki: the trace id {TRACE} is missing: no log line with this trace id", "FAILED: loki") + "exit 1", 1, "loki: no log line with this trace id"),
    "collector log": ("collector-log", report("FAIL canary collector log: found canary kinds: token") + "exit 1", 1, "canary collector log: found canary kinds: token"),
    "proof report": ("show", "exit 2", 1, "exit 2"),
    "drift check": ("pytest", junit(("tests.test_b", f"test_c[{CANARY}]")) + "exit 1", 1, "1 tests failed: tests/test_b.py::test_c"),
}


@pytest.mark.parametrize("part", PARTS)
def test_a_part_that_fails_alone_is_named_and_what_it_printed_is_not_shown(script, part):
    key, lines, code, reason = {**HARD, **GOES_ON}[part]
    script.on(key, NOISE + lines).run()
    assert script.code == code, script.output
    assert script.annotations() == [f"{part}: {reason}"]
    after = "not run" if part in HARD else "passed"
    at = PARTS.index(part)
    assert script.table() == {**dict.fromkeys(PARTS[:at], "passed"), part: f"failed: {reason}", **dict.fromkeys(PARTS[at + 1 :], after)}
    shown = "\n".join(script.annotations()) + script.summary.read_text(encoding="utf-8")
    assert PASSWORD in script.output  # it was printed, inside the part's block
    for secret in (PASSWORD, TITLE, CANARY):
        assert secret not in shown


def test_a_failed_proof_and_a_failed_drift_check_are_both_named(script):
    script.on("proof", report("FAIL canary tempo: found canary kinds: token") + "exit 1").on("pytest", "exit 3").run()
    assert script.code == 3  # the larger code
    assert script.annotations() == ["proof: canary tempo: found canary kinds: token", "drift check: the suite stopped with exit 3"]
    assert script.table()["screenshots"] == "passed"


def test_a_failed_proof_is_named_when_the_screenshots_fail_after_it(script):
    script.on("proof", "exit 2").on("node", "exit 1").run()
    assert script.code == 1  # the part that ended the run gives the code
    assert script.annotations() == ["proof: exit 2, no report", "screenshots: exit 1"]
    assert script.table()["drift check"] == "not run" and "pytest" not in script.calls()


def test_a_report_of_an_earlier_run_does_not_stand_for_this_one(script):
    script.write(".scratch/observability/check.json", json.dumps({"results": ["FAIL loki: old"]}))
    script.on("proof", "exit 1").run()
    assert script.annotations() == ["proof: exit 1, no report"]


@pytest.mark.parametrize("limit", ["3", "0"])  # 0: the part is stopped while it starts
def test_a_part_that_never_ends_is_stopped_at_the_limit_and_the_stack_is_removed(script, limit):
    script.replace("LIMIT=1500 ", f"LIMIT={limit} ")
    script.replace("{1..50}", "{1..5}")  # the wait before a part that ignores the first signal is killed
    # The first part, so that the limit cannot fall into another one on a slow machine.
    script.on("sync", f"trap '' TERM\n{WRITE_PID}sleep 300").run()
    assert script.code == 124
    assert script.annotations() == ["set-up: stopped at the 25 minute limit"]
    assert script.table() == {**dict.fromkeys(PARTS, "not run"), "set-up": "failed: stopped at the 25 minute limit"}
    assert stopped(script)


WRITE_PID = 'echo $$ > "$STAND_IN/pid.new"\nmv "$STAND_IN/pid.new" "$STAND_IN/pid"\n'


def stopped(script):
    """Whether the stand-in that wrote its process id ends within 10 seconds, or was stopped before it wrote it."""
    if not (script.stand_in / "pid").exists():
        return True
    stat = Path("/proc") / (script.stand_in / "pid").read_text().strip() / "stat"
    end = time.monotonic() + 10
    while time.monotonic() < end:
        try:
            if stat.read_text().rsplit(")", 1)[1].split()[0] == "Z":  # it ended and waits to be collected
                return True
        except OSError:
            return True
        time.sleep(0.02)
    return False


def test_a_signal_names_the_part_that_ran_and_removes_the_stack(script):
    script.on("up", f"{WRITE_PID}exec sleep 300")
    process = script.start()
    end = time.monotonic() + 60
    while not (script.stand_in / "pid").exists() and time.monotonic() < end:
        time.sleep(0.02)
    process.send_signal(signal.SIGTERM)
    script.finish(process)
    assert script.code == 143 and script.annotations() == ["stack start: exit 143"]
    assert (script.stand_in / "pid").exists() and stopped(script)


def test_the_annotation_and_the_table_come_before_the_last_logs_and_the_removal(script):
    script.on("sync", "exit 1").on("last-logs", 'cp "$GITHUB_STEP_SUMMARY" "$STAND_IN/summary-then"').run()
    assert (script.stand_in / "summary-then").read_text(encoding="utf-8") == script.summary.read_text(encoding="utf-8")
    assert script.output.index("::error title=") < script.output.index("--- stopping the stack")


def test_a_part_and_the_last_logs_cannot_make_an_annotation(script):
    planted = "echo '::error::planted by a part'\necho '::error::planted on stderr' >&2\nprintf 'no line end'"
    script.on("sync", planted).on("last-logs", planted).on("ready", planted + "\nexit 1").run()
    assert script.output.count("\n::error::planted by a part\n") == 3
    assert script.annotations() == ["readiness: exit 1"]  # `annotations` reads the blocks as the runner does


@pytest.mark.parametrize("why", [f"holds {CANARY.lower()}", "a line\nbreak ::error::x", "caf\u00e9", "a tab\there"], ids=["a canary", "a line break", "not ASCII", "not printable"])
def test_the_last_check_withholds_a_reason(script, why):
    script.on("proof", report(f"FAIL loki: {why}") + "exit 1").run()
    assert script.annotations() == ["proof: reason withheld"] and script.table()["proof"] == "failed: reason withheld"


def test_a_percent_sign_is_escaped_and_a_long_reason_is_cut(script):
    script.on("proof", report("FAIL loki: %0A 50% | " + "x" * 400) + "exit 1").run()
    shown = script.annotations()[0]
    assert shown.startswith("proof: loki: %250A 50%25 | xxx") and script.table()["proof"].startswith("failed: loki: %0A 50% \\| xxx")
    assert len(shown.removeprefix("proof: ").replace("%25", "%")) == 300


def test_outside_github_actions_the_lines_are_plain_and_no_summary_is_written(script):
    del script.env["GITHUB_ACTIONS"]
    script.on("ready", names("loki") + "exit 1").on("show", 'echo "${GITHUB_STEP_SUMMARY-unset}" > "$STAND_IN/summary-variable"').run()
    assert script.code == 1 and "\nObservability check: readiness: loki\n" in script.output and "\nreadiness: failed: loki\n" in script.output
    assert "::" not in script.output and not script.summary.exists()
    (script.stand_in / "ready.sh").unlink()
    script.run()
    assert (script.stand_in / "summary-variable").read_text() == "unset\n"  # so the proof report writes none either


def test_without_a_screenshot_folder_the_part_is_not_run_and_the_check_passes(script):
    del script.env["SCREENSHOT_DIR"]
    script.run()
    assert script.code == 0 and script.table() == {**dict.fromkeys(PARTS, "passed"), "screenshots": "not run"}


def test_a_patch_that_does_not_apply_is_the_drift_checks_reason(script):
    script.write("file.txt", "changed\n")
    script.run()
    assert script.code == 1 and script.annotations() == ["drift check: the patch does not apply"]


def test_a_copy_that_cannot_be_prepared_is_the_drift_checks_reason(script):
    script.on("node", "rm -rf .git").run()  # without the repository, git cannot list the files to copy
    assert script.code != 0 and script.annotations() == ["drift check: the copy could not be prepared"]


def test_the_drift_check_runs_by_hand_without_a_folder(script):
    done = subprocess.run(["bash", "observability/drill/drift.sh"], cwd=script.repo, env=script.env, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout + done.stderr
    assert script.calls("pytest") == ["pytest run --locked pytest -q"] and list(script.temp.iterdir()) == []


def test_the_limit_is_25_minutes():
    assert "\nLIMIT=1500 " in (ROOT / "observability" / "ci" / "check.sh").read_text(encoding="utf-8")


# ---- reason.py on its own


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture(scope="module")
def reason():
    sys.path.insert(0, str(ROOT / "observability" / "ci"))  # as when the script is run: it imports query.py beside it
    try:
        return load("observability_reason", ROOT / "observability" / "ci" / "reason.py")
    finally:
        sys.path.pop(0)


def drift_reason(reason, folder, tests, code="1"):
    cases = "".join(f'<testcase classname="{c}" name="{n}"><{kind} message="x"/></testcase>' for c, n, kind in tests)
    (folder / "stage").write_text("suite\n")
    (folder / "junit.xml").write_text(f"<testsuites><testsuite>{cases}</testsuite></testsuites>")
    return reason.reason("drift check", code, folder, folder / "none")


def test_failed_tests_are_counted_and_named_once_without_a_parameter(reason, tmp_path):
    tests = [("tests.test_a", "test_x[1]", "failure"), ("tests.test_a", "test_x[a[b]]", "failure"), ("tests.sub.test_b.TestC", "test_y", "error"), ("odd-name", f"{TITLE}", "failure")]
    assert drift_reason(reason, tmp_path, tests) == "4 tests failed: tests/test_a.py::test_x, tests/sub/test_b.py::test_y, a test whose name cannot be shown"


def test_at_most_ten_tests_are_named_and_never_more_than_300_characters(reason, tmp_path):
    few = drift_reason(reason, tmp_path, [("tests.test_a", f"test_{i}", "failure") for i in range(12)])
    assert few.startswith("12 tests failed: ") and few.count("::") == 10 and few.endswith("test_9, ...")
    long = drift_reason(reason, tmp_path, [("tests.test_a", f"test_{i}_" + "x" * 60, "failure") for i in range(12)])
    assert len(long) <= 300 and long.endswith("x, ...")  # whole names only


@pytest.mark.parametrize("code", ["2", "3", "5"])
def test_a_suite_that_stopped_is_not_reported_as_failed_tests(reason, tmp_path, code):
    assert drift_reason(reason, tmp_path, [("", "tests.test_a", "error")], code) == f"the suite stopped with exit {code}"


def test_a_suite_without_a_readable_result_stopped(reason, tmp_path):
    assert drift_reason(reason, tmp_path, []) == "the suite stopped with exit 1"
    (tmp_path / "junit.xml").write_text("<cut")
    assert reason.reason("drift check", "1", tmp_path, tmp_path / "none") == "the suite stopped with exit 1"


def test_every_fail_line_of_the_proof_is_known(reason, tmp_path):
    """A signal or a step that the proof gains must be added to reason.py, or its failure would go without a name."""
    check = load("observability_check_for_reasons", ROOT / "scripts" / "observability_check.py")
    lines, now = [], [0.0]
    urls = {"tempo": "http://t", "loki": "http://l", "prometheus": "http://p"}

    def sleep(seconds):
        now[0] += seconds

    problems = ["failed sign-in: HTTP 200 code an_answer_of_the_app, expected HTTP 401"]
    check.check("a" * 32, "b" * 32, urls, contract_canaries(), 1.0, lines.append, lambda i: 0, lambda i: problems, lambda url, headers: (0, b""), sleep, lambda: now[0], lambda: now[0], listed_id="0" + "d" * 31)
    failed = [line for line in lines if line.startswith("FAIL ")]
    assert {line.split(":")[0].removeprefix("FAIL ") for line in failed} == {*reason.SIGNALS, "canary traffic"} - {reason.COLLECTOR_SIGNAL}
    for line in failed:
        (tmp_path / "check.json").write_text(json.dumps({"results": [line]}))
        shown = reason.reason("proof", "1", tmp_path, tmp_path / "check.json")
        assert shown.startswith(line.split(":")[0].removeprefix("FAIL ") + ": ") and "an_answer" not in shown
    (tmp_path / "check.json").write_text(json.dumps({"results": lines}))
    assert len(reason.reason("proof", "1", tmp_path, tmp_path / "check.json")) <= 300


def test_every_step_of_the_canary_traffic_is_known(reason, monkeypatch):
    check = load("observability_check_for_steps", ROOT / "scripts" / "observability_check.py")
    monkeypatch.setattr(check.smoke, "step_login", lambda client, password: "synthetic-token")
    problems = []
    for answer in (check.smoke.Answer(500, b"{}"), check.smoke.Answer(201, b"{}"), check.smoke.Answer(201, b'{"id": "1"}')):
        monkeypatch.setattr(check.smoke.Client, "request", lambda self, method, path, answer=answer, **options: answer if not path.endswith("/notes") else check.smoke.Answer(500, b"{}"))
        problems += check.canary_traffic("http://127.0.0.1:8000", PASSWORD, "synthetic-key", contract_canaries(), "d" * 32)

    def refuse(client, password):
        raise check.smoke.StepFailed("HTTP 401")

    monkeypatch.setattr(check.smoke, "step_login", refuse)
    problems += check.canary_traffic("http://127.0.0.1:8000", PASSWORD, "synthetic-key", contract_canaries(), "d" * 32)
    assert len({problem.split(":")[0] for problem in problems}) == 6
    for problem in problems:
        assert reason.TRAFFIC_LINE.match(f"FAIL canary traffic: {problem}"), problem


def test_a_report_without_a_known_fail_line_gives_the_exit_code(reason, tmp_path):
    for results in ([], None, ["FAIL " + TITLE + ": x"], [3, {"a": 1}]):
        (tmp_path / "check.json").write_text(json.dumps({"results": results}))
        assert reason.reason("proof", "1", tmp_path, tmp_path / "check.json") == "exit 1"
    for text in ("[]", "{}", "not json"):
        (tmp_path / "check.json").write_text(text)
        assert reason.reason("collector log", "1", tmp_path, tmp_path / "check.json") == "exit 1, no report"
