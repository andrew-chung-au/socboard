#!/usr/bin/env bash
# Verification gate: tests, optional lint and type checks, whitespace, and weakened-test detection.
# Run from the project folder, normally as `make verify [BASE=<commit>]`.
# BASE defaults to the merge base of HEAD and origin/main (every commit of the branch that is not
# in origin/main). The first line printed is `BASE=<sha> (merge base with origin/main)`, or
# `BASE=<value> (given by BASE)` when a BASE other than empty or all zeros is passed. Without
# origin/main or a merge base the script prints how to fix it and exits 1; it never falls back
# to the upstream or to HEAD.
# local deviation: _docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md
# Weakened tests: Vitest skip and focus markers fail; added lines naming passWithNoTests,
# exclude, include, retry or bail in the Vitest config, any change to the setup file and the
# "test" line of frontend/package.json warn (local deviation:
# _docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md).
# Exit 0 = PASS (warnings need a stated reason), 1 = FAIL.
set -uo pipefail
. "$(dirname "$0")/lib.sh"
load_conf

# local deviation: _docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md
BASE="${1:-}"
if [ -z "$BASE" ] || [ "$BASE" = "0000000000000000000000000000000000000000" ]; then
  if ! git rev-parse -q --verify 'origin/main^{commit}' >/dev/null; then
    echo "FAIL: origin/main not found, so there is nothing to compare with. Run 'git fetch origin main' or pass BASE=<commit>." >&2
    exit 1
  fi
  if ! BASE="$(git merge-base HEAD origin/main)" || [ -z "$BASE" ]; then
    echo "FAIL: no merge base between HEAD and origin/main (no shared history, or the clone is too shallow). Run 'git fetch origin main' (deepen the clone) or pass BASE=<commit>." >&2
    exit 1
  fi
  echo "BASE=$BASE (merge base with origin/main)"
else
  echo "BASE=$BASE (given by BASE)"
fi
fail=0
warn=0

run_gate() { # run_gate LABEL COMMAND
  section "$1 ($2)"
  if bash -c "$2"; then
    echo "PASS: $1"
  else
    echo "FAIL: $1"
    fail=1
  fi
}

section "Changes in this folder since $BASE"
git diff --stat "$BASE" -- .
untracked="$(git ls-files --others --exclude-standard -- .)"
if [ -n "$untracked" ]; then
  echo "Untracked files (not in the diff, but present when tests run):"
  echo "$untracked"
fi

if [ -n "$TEST_CMD" ]; then
  run_gate "Tests" "$TEST_CMD"
else
  section "Tests"
  echo "WARN: no TEST_CMD in agent-kit.conf, so nothing was tested. Fine only before any code exists."
  warn=1
fi
[ -n "$LINT_CMD" ] && run_gate "Lint" "$LINT_CMD"
[ -n "$TYPECHECK_CMD" ] && run_gate "Type check" "$TYPECHECK_CMD"

section "Whitespace (git diff --check)"
if git diff --check "$BASE" -- .; then
  echo "PASS: no whitespace errors"
else
  echo "FAIL: whitespace errors"
  fail=1
fi

section "Weakened tests"
changed_tests=()
deleted_tests=()
# -z: NUL-delimited "status<NUL>path<NUL>", so git never quotes an unusual name
# (non-ASCII, double quote, backslash) and no pattern is matched against a quoted form.
while IFS= read -r -d '' status && IFS= read -r -d '' path; do
  [ -z "$path" ] && continue
  matches_any "$path" "${TEST_FILES[@]}" || continue
  if [ "$status" = "D" ]; then deleted_tests+=("$path"); else changed_tests+=("$path"); fi
done < <(git diff --relative --name-status --no-renames -z "$BASE")

if [ "${#deleted_tests[@]}" -gt 0 ]; then
  echo "FAIL: test files deleted:"
  printf '  %s\n' "${deleted_tests[@]}"
  fail=1
fi

if [ "${#changed_tests[@]}" -gt 0 ]; then
  test_diff="$(git diff -U0 "$BASE" -- "${changed_tests[@]}")"
  added="$(printf '%s\n' "$test_diff" | grep -E '^\+[^+]' || true)"
  removed="$(printf '%s\n' "$test_diff" | grep -E '^-[^-]' || true)"

  skips="$(printf '%s\n' "$added" | grep -E \
    'pytest\.mark\.(skip|xfail)|pytest\.skip\(|unittest\.skip|\.skip\(|\.only\(|\.todo\(|\bxit\(|\bxdescribe\(|t\.Skip\(|#\[ignore\]|\.(skipIf|runIf)\(|\.(skip|only)\.each\(|\b(it|test)\.fails\(|\b(xtest|fdescribe)\(|(^|[^.[:alnum:]_])fit\(' || true)"
  if [ -n "$skips" ]; then
    echo "FAIL: skip, xfail or focus markers added:"
    printf '%s\n' "$skips"
    fail=1
  fi

  n_added="$(printf '%s\n' "$added" | grep -cE 'assert|expect\(' || true)"
  n_removed="$(printf '%s\n' "$removed" | grep -cE 'assert|expect\(' || true)"
  echo "Assertion lines: $n_added added, $n_removed removed"
  if [ "$n_removed" -gt 0 ]; then
    echo "WARN: assertions removed or rewritten; give a reason for each:"
    printf '%s\n' "$removed" | grep -E 'assert|expect\('
    warn=1
  fi

  fixtures="$(printf '%s\n' "${changed_tests[@]}" | grep -E 'conftest|fixture' || true)"
  if [ -n "$fixtures" ]; then
    echo "WARN: test fixtures changed; check they weren't loosened:"
    printf '  %s\n' $fixtures
    warn=1
  fi
else
  echo "No test files changed."
fi

# local deviation: _docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md
# Test configuration. These paths are read here whatever TEST_FILES holds.
config_warn() { # config_warn MESSAGE : the section header is printed with the first warning only
  if [ "$config_warned" -eq 0 ]; then section "Test configuration"; config_warned=1; fi
  echo "$1"
  warn=1
}
config_warned=0
vitest_added="$(git diff -U0 "$BASE" -- 'frontend/vitest.config.*' | grep -E '^\+[^+]' || true)"
for word in passWithNoTests exclude include retry bail; do
  hits="$(printf '%s\n' "$vitest_added" | grep -E "\b$word\b" || true)"
  if [ -n "$hits" ]; then
    config_warn "WARN: frontend/vitest.config.* has an added line naming '$word'; read it and give a reason:"
    printf '%s\n' "$hits"
    [ "$word" = "include" ] && echo "  (the check does not expand globs: confirm the new include still matches the test files)"
  fi
done
if [ -n "$(git diff --name-only "$BASE" -- frontend/src/test/setup.ts)" ]; then
  config_warn "WARN: frontend/src/test/setup.ts changed; read the diff, because it runs before every frontend test."
fi
test_script="$(git diff -U0 "$BASE" -- frontend/package.json | grep -E '^[+-][[:space:]]*"test"[[:space:]]*:' || true)"
if [ -n "$test_script" ]; then
  config_warn "WARN: the \"test\" line of frontend/package.json was added or removed; read it and give a reason:"
  printf '%s\n' "$test_script"
fi

section "Result"
if [ "$fail" -ne 0 ]; then
  echo "VERIFY: FAIL"
  exit 1
elif [ "$warn" -ne 0 ]; then
  echo "VERIFY: PASS WITH WARNINGS (each warning needs a stated reason)"
else
  echo "VERIFY: PASS"
fi
