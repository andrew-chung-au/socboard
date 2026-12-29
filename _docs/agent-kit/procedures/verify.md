# Verify a change

Done means the gates were run and their results observed, not that the code looks right.

**When:** before the Engineer hands over, when QA checks an issue, and whenever you're about to say work is finished. The pre-push hook runs the same gate again before the human pushes.

1. Run **Verify** (`make verify`). By default it checks every commit of the branch that is not in `origin/main`: BASE is the merge base of `HEAD` and `origin/main`, and the first output line says which commit was used (`BASE=<sha> (merge base with origin/main)`). To check from a specific commit: `make verify BASE=<commit>` (printed as `BASE=<value> (given by BASE)`). Without `origin/main`, or without a merge base with it, the script exits 1 and says to run `git fetch origin main` or pass `BASE=<commit>`; it does not fall back to the upstream or to `HEAD`. <!-- local deviation: _docs/decisions/2026-12-27T1213Z-verify-base-merge-base.md -->
2. Read the diff yourself (`git diff <base> -- .`), plus any untracked files the output lists.
3. For every WARN, give a one-line reason it's legitimate, such as "assertion rewritten for the renamed field". If you can't, treat it as a FAIL.
4. Report in this form:

   ```
   Verify: PASS | FAIL
   - tests: <passed and failed counts>
   - lint / type check: <result, or "not configured">
   - whitespace: PASS | FAIL
   - weakened tests: none | <what was found, with your reason for each>
   - files changed: <from the diff stat>
   ```

What the gate checks, so you know what a failure means:

- **Tests, lint and type check:** the commands set in `agent-kit.conf`.
- **Whitespace:** `git diff --check` on this folder.
- **Weakened tests:** deleted test files and newly added skip, xfail or focus markers fail the gate, including the Vitest forms `.skipIf(`, `.runIf(`, `it.fails(`, `test.fails(`, `xtest(`, `fit(`, `fdescribe(`, `.skip.each(` and `.only.each(`. Removed or rewritten assertions and changed fixtures are warnings. <!-- local deviation: _docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md -->
- **Test configuration:** these are warnings, each needing a reason: an added line in `frontend/vitest.config.*` with `passWithNoTests`, `exclude`, `include`, `retry` or `bail` (the gate does not expand globs, so check that a new `include` still matches the test files); any change to `frontend/src/test/setup.ts`; an added or removed `"test"` line in `frontend/package.json`. They print under `== Test configuration ==`. <!-- local deviation: _docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md -->
- **What no pattern catches:** the gate does not match `it["skip"](`, an alias such as `const s = it.skip;`, or an early `return;` in a test body. Read the test diff (step 2) for them. <!-- local deviation: _docs/decisions/2026-12-29T1500Z-weakened-test-gaps.md -->

Never edit a test just to make the gate pass, unless the issue's acceptance criteria change that behaviour; if you do, say so in the report. Never skip the gate or the hooks (`--no-verify`).
