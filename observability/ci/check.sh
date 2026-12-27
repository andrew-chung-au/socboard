#!/usr/bin/env bash
# The one entry point of the observability checks (#340, extended by #292). The `socboard observability`
# workflow runs this script and nothing else, so a later check changes this file, not the workflow.
#
# It starts the full layered stack (the app, Postgres and the proxy of compose.yaml, with the overlay of
# compose.observability.yaml: collector, Tempo, Loki, Prometheus, Alertmanager and Grafana), waits for readiness,
# sends one trace id from the emitter with a canary attribute the collector must drop, looks for the trace
# id in Tempo, Loki and Prometheus, checks that the canary is in none of them, runs the proof, takes the
# screenshots, runs the drill's drift check, and always stops the stack.
#
# Parts (#401), in this order: set-up, rendered configuration, stack start, readiness, Grafana provisioning,
# memory report, emitter, trace lookup and canary, proof, collector log, proof report, screenshots, drift
# check. A failed proof, collector log or proof report does not stop the parts after it; any other failed
# part ends the run. Each failed part gives one line `<part>: <reason>`: in GitHub Actions an error
# annotation, elsewhere plain text. The result of every part is printed and, in GitHub Actions, added as a
# table to the run's summary page, before the stack is stopped. observability/ci/reason.py makes the reasons;
# a part stopped at the limit or by a signal, or for which it gives none, gets its reason here.
#
# Limit: 25 minutes after its start the script stops the running part, reports it, and stops the stack. The
# job's own limit is 30 minutes, after which GitHub stops the script and a reason may not be shown.
#
# Exit 0 only when no part failed; otherwise the code of the failed part that ended the run, else the
# largest code of the failed parts (a failed proof report counts as 1); 124 at the limit.
set -euo pipefail
exec 2>&1 # one stream, so that no line of a part can arrive after the end of its block

LIMIT=1500 # seconds: the 25 minutes that the reason names
SECONDS=0  # bash counts it up from here

cd "$(dirname "${BASH_SOURCE[0]}")/../.."

PARTS=("set-up" "rendered configuration" "stack start" "readiness" "Grafana provisioning" "memory report" "emitter"
  "trace lookup and canary" "proof" "collector log" "proof report" "screenshots" "drift check")
RESULTS=() # one per part that ran, in the order of PARTS
REPORT=.scratch/observability/check.json
WORK="$(mktemp -d)" # what the parts leave for reason.py
STOP_TOKEN="$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
running="" # the name of the part that runs now
part_pid=""
timer_pid=""
code=0  # of the last part
worst=0 # of the parts that do not end the run

in_actions() { [ "${GITHUB_ACTIONS:-}" = true ]; }
# Outside GitHub Actions no summary file is written, by this script or by the proof report.
in_actions || unset GITHUB_STEP_SUMMARY

compose() {
  docker compose --env-file compose.secrets --env-file observability.secrets -f compose.yaml -f compose.observability.yaml "$@"
}

# ---- the parts. Each runs in a shell of its own, with `set -e`.

set_up() {
  uv sync --locked
  # Throwaway local secrets for the app's stack (git-ignored, never printed), as `make compose-up` makes them.
  uv run --locked python scripts/compose_secrets.py
  # Grafana's admin password, in its own file (git-ignored, never printed).
  uv run --locked python scripts/observability_secrets.py
}

rendered_configuration() {
  echo "--- checking what Compose makes of the overlay (ports on 127.0.0.1 only, the stack network, the app's exporter)"
  compose config --format json | uv run --locked python observability/ci/rendered.py overlay
  # Without the overlay in the command, the stack is what it was.
  docker compose --env-file compose.secrets -f compose.yaml config --format json | uv run --locked python observability/ci/rendered.py base
}

stack_start() {
  compose up --build --detach --wait --wait-timeout 300
}

readiness() {
  uv run --locked python observability/ci/query.py ready --failed-to "$WORK/readiness"
}

grafana_provisioning() {
  echo "--- datasources, the dashboard, no anonymous access"
  uv run --locked python observability/ci/query.py grafana --failed-to "$WORK/Grafana provisioning"
}

memory_report() {
  echo "--- memory used by each container (the six observability services stay within 1.5 GiB, #292)"
  docker stats --no-stream --format 'table {{.Name}}\t{{.MemUsage}}\t{{.MemPerc}}'
}

emitter() {
  echo "--- trace id: $TRACE_ID"
  uv run --locked python observability/emitter.py --trace-id "$TRACE_ID" --canary "$CANARY"
}

trace_lookup() {
  uv run --locked python observability/ci/query.py absent "$TRACE_ID" "$CANARY" --failed-to "$WORK/trace lookup and canary"
}

proof() {
  echo "--- one trace id in the trace, the logs and the exemplars, and no canary stored (#295)"
  mkdir -p .scratch/observability
  rm -f "$REPORT" # an earlier run's report must not stand for this one's
  uv run --locked python scripts/observability_check.py run --listed-id "$TRACE_ID" --report "$REPORT"
}

collector_log() {
  compose logs --no-color otel-collector > .scratch/observability/collector.log 2>&1 || true
  uv run --locked python scripts/observability_check.py collector-log .scratch/observability/collector.log --report "$REPORT"
}

# The redacted report goes to the job log between marker lines and a table to the step summary (no artifact upload).
proof_report() {
  uv run --locked python scripts/observability_check.py show --report "$REPORT"
}

# Reviewer evidence (#293), after the proof of #295 so a failed proof does not hide the screenshots: with SCREENSHOT_DIR set (the workflow sets it where it also has a browser and
# uploads the directory as an artifact), the real probe runs against the real app for about 40 seconds,
# so the dashboard has points to draw, and Grafana's dashboard, one trace and its log lines are
# photographed. Left unset, as it is on a developer's machine, this part is not run.
screenshots() {
  echo "--- probe cycles for the screenshots (the app on 127.0.0.1:8000)"
  FROM_MS="$(( $(date +%s) * 1000 - 60000 ))"
  PROBE_LOG="$WORK/probe.log"
  (
    set -a
    . ./compose.secrets
    set +a
    OTEL_EXPORTER_OTLP_ENDPOINT=http://127.0.0.1:4318 \
    OTEL_RESOURCE_ATTRIBUTES=deployment.environment.name=local,service.version=unknown \
    OTEL_METRIC_EXPORT_INTERVAL=5000 \
      uv run --locked python scripts/observability_probe.py http://127.0.0.1:8000 --count 8 --interval 5
  ) | tee "$PROBE_LOG" || echo "the probe exited non-zero (a cycle was slow or failed); its lines are above, and the screenshots go on"
  PROBE_TRACE="$(grep 'case=' "$PROBE_LOG" | grep -o 'trace=[0-9a-f]\{32\}' | tail -n 1 | cut -d= -f2)"
  test -n "$PROBE_TRACE" || { echo "no probe cycle printed a trace id"; exit 1; }
  echo "--- the probe's last trace id: $PROBE_TRACE (a few seconds for the export to land)"
  sleep 15
  uv run --locked python observability/ci/query.py find "$PROBE_TRACE"
  TO_MS="$(( $(date +%s) * 1000 + 60000 ))"
  node observability/screenshots/capture.mjs --out "$SCREENSHOT_DIR" --trace-id "$PROBE_TRACE" --from "$FROM_MS" --to "$TO_MS"
  printf '{"trace_id": "%s", "from_ms": %s, "to_ms": %s}\n' "$PROBE_TRACE" "$FROM_MS" "$TO_MS" > "$SCREENSHOT_DIR/window.json"
  ls -l "$SCREENSHOT_DIR"
}

# The on-call drill's planted defect (#299) must still apply to this checkout, and the existing Python
# suite must still pass with it. It runs on a copy; the workflow's path list names socboard/cases.py, so an
# edit to it by another lane lands here.
drift_check() {
  echo "--- the drill's defect still applies and the existing suite does not catch it (#299)"
  bash observability/drill/drift.sh "$WORK"
}

# ---- running and reporting them

# Around the output of other commands GitHub's workflow commands are off, so a line of it cannot make an
# annotation. The block's end starts on a line of its own, whatever was printed last.
commands_off() { if in_actions; then echo "::stop-commands::$STOP_TOKEN"; fi; }
commands_on() { if in_actions; then printf '\n::%s::\n' "$STOP_TOKEN"; fi; }

# stop_group <pid>: end a background job with everything it started, within about 5 seconds.
stop_group() {
  kill -TERM -- "-$1" 2>/dev/null || return 0
  for _ in {1..50}; do
    kill -0 -- "-$1" 2>/dev/null || return 0
    sleep 0.1
  done
  kill -KILL -- "-$1" 2>/dev/null || true
}

stop_timer() {
  if [ -n "$timer_pid" ]; then
    kill -KILL -- "-$timer_pid" 2>/dev/null || true # just after the fork a TERM can be lost
    wait "$timer_pid" 2>/dev/null || true
    timer_pid=""
  fi
}

# failed <reason>: keep and show the result of the part that ran. The last check of a reason is here: one
# line of printable ASCII (LC_ALL=C) with no canary (each starts with CANARY-).
failed() {
  local LC_ALL=C reason="$1" lower="${1,,}"
  if [[ "$reason" == *[![:print:]]* || "$lower" == *canary-* ]]; then reason="reason withheld"; fi
  RESULTS+=("failed: $reason")
  if in_actions; then
    echo "::error title=Observability check::$running: ${reason//%/%25}"
  else
    echo "Observability check: $running: $reason"
  fi
  running=""
}

# part <function>: run the next part of PARTS and set `code`.
part() {
  local reason
  running="${PARTS[${#RESULTS[@]}]}"
  echo "--- $running"
  commands_off
  # `set -m` gives each background job a process group of its own, so the limit reaches all that a part started.
  set -m
  ( set +m; "$1" ) < /dev/null &
  part_pid=$!
  (
    set +m
    sleep "$(( SECONDS < LIMIT ? LIMIT - SECONDS : 0 ))"
    touch "$WORK/limit"
    kill -TERM -- "-$part_pid"
    sleep 5
    kill -KILL -- "-$part_pid" # for a part that the first signal did not end
  ) < /dev/null > /dev/null 2>&1 &
  timer_pid=$!
  set +m
  code=0
  wait "$part_pid" || code=$?
  stop_timer
  if [ "$code" -ne 0 ] && [ -e "$WORK/limit" ]; then
    stop_group "$part_pid"
    commands_on
    failed "stopped at the 25 minute limit"
    exit 124
  fi
  part_pid=""
  commands_on
  if [ "$code" -eq 0 ]; then
    RESULTS+=("passed")
    running=""
  else
    reason="$(python3 observability/ci/reason.py "$running" "$code" "$WORK" "$REPORT" 2>/dev/null)" || reason=""
    failed "${reason:-exit $code}"
  fi
}

# must_pass <function>: a part that ends the run when it fails.
must_pass() {
  part "$1"
  if [ "$code" -ne 0 ]; then exit "$code"; fi
}

# goes_on <function>: a part after which the run goes on.
goes_on() {
  part "$1"
  if [ "$code" -gt "$worst" ]; then worst=$code; fi
}

report_results() {
  local i result
  echo "--- the result of each part"
  for i in "${!PARTS[@]}"; do echo "${PARTS[$i]}: ${RESULTS[$i]:-not run}"; done
  if [ -n "${GITHUB_STEP_SUMMARY:-}" ]; then
    {
      printf '\n### Observability check\n\n| Part | Result |\n| --- | --- |\n'
      for i in "${!PARTS[@]}"; do
        result="${RESULTS[$i]:-not run}"
        echo "| ${PARTS[$i]} | ${result//|/\\|} |"
      done
    } >> "$GITHUB_STEP_SUMMARY" || echo "the summary page's table could not be written"
  fi
}

# On every exit: end what still runs, report, and only then print the last log lines and remove the stack.
finish() {
  local status=$?
  # A job that is stopped just after its fork can still hold this trap; only the script itself may end the run.
  if [ "$BASHPID" != "$$" ]; then exit "$status"; fi
  set +e
  trap - EXIT
  trap : INT TERM HUP # a second signal does not end this script before the removal
  stop_timer
  if [ -n "$running" ]; then # a signal ended the script while this part ran
    if [ -n "$part_pid" ]; then stop_group "$part_pid"; fi
    commands_on
    failed "exit $status"
  fi
  report_results
  echo "--- stopping the stack"
  commands_off
  compose logs --no-color --tail=40
  compose down --volumes --remove-orphans
  commands_on
  rm -rf "$WORK"
  exit "$status"
}
trap finish EXIT
trap 'exit 129' HUP
trap 'exit 130' INT
trap 'exit 143' TERM

# The emitter's trace id always starts with 0, so every run shows that the ids which Tempo's search shortens are read (#401).
TRACE_ID="$(od -An -N16 -tx1 /dev/urandom | tr -d ' \n')"
TRACE_ID="0${TRACE_ID:1}"
CANARY="CANARY-$(od -An -N8 -tx1 /dev/urandom | tr -d ' \n')"

must_pass set_up
must_pass rendered_configuration
must_pass stack_start
must_pass readiness
must_pass grafana_provisioning
must_pass memory_report
must_pass emitter
must_pass trace_lookup
goes_on proof
goes_on collector_log
# Any failure of the report counts as 1.
part proof_report
if [ "$code" -ne 0 ] && [ "$worst" -eq 0 ]; then worst=1; fi
if [ -n "${SCREENSHOT_DIR:-}" ]; then
  must_pass screenshots
else
  RESULTS+=("not run")
fi
goes_on drift_check
exit "$worst"
