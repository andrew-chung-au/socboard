# Review the portfolio restructure of the documentation

## Purpose

Decide the few things the restructure could not decide for you, and do the follow-ups it leaves. Issue: none.

## Where to run it

A browser on github.com for the pull request, and your own machine for anything that changes the live system. Not here: the agent's sandbox.

## Before you start

1. Open the pull request for the branch `docs/portfolio-restructure` and read its description. One commit changes `_docs/specs.md`, which is a protected file: merging the pull request is your approval of that change.

## Steps

### Step 1: decide about the course provider's material

the course planning folder (in git history) holds the course task, the rubric, the process documents (`01_` to `04_`) and their worked examples. The examples describe another person's application (Interview Canvas). Check whether you may republish them in a public repository. If you are not sure, delete the folder the course planning folder (in git history) now instead of at the form's close, and say so in the pull request; nothing outside the course material (in git history) and a few path mentions in dated records depends on it.

Expected: either "allowed, keep until the form closes" or the folder deleted.

### Step 2: decide about the unfilled result rows

49 result rows in 8 files under `_human-tasks/` still say `NOT CHECKED`. The largest groups are the restore rehearsal (#240, 17 rows), the prod access apply (#268, 10 rows) and the promote, rollback and refusal runs (#269, 5 rows). To a reader they look like unfinished verification. Choose one:

- Run the restore rehearsal and the rollback before the server is taken down, and fill the rows in (the strongest operations evidence you can add; its steps are already written).
- Leave them, and the README's "Roadmap and known limits" already says which runs are recorded and points to the file.

Expected: a choice. Nothing else depends on it.

### Step 3: capture the screenshots

Do `_human-tasks/2026-11-30T0000Z-human-task-orchestrator-capture-ui-screenshots.md` while the live system is up. Afterwards ask the orchestrator to add a "Screenshots" line to the README's "Evidence" section linking `_docs/evidence/ui/2026-11-30/`. The README does not link it yet, so it has no dead link.

Expected: the pictures are in the repository and the README links them.

### Step 4: when the review form closes

Follow the removal procedure (in git history). It deletes the folder, the one marked README block and one index row, and lists the dated records whose path mentions become plain text.

Expected: `git grep -n aidevtools` shows nothing outside dated records, and `make verify` passes.

### Step 5: when the live system is taken down

Nothing in the README claims the server is running, so no edit is required. If you want the "dev deployment" row in the README's "Try it" table removed, delete that row. Terraform, the runbook and the evidence stay valid.

Expected: the README still reads correctly with the row gone.

## Record the result

| Step | Pass or fail | Output or note |
|---|---|---|
| 1 | | |
| 2 | | |
| 3 | | |
| 4 | | |
| 5 | | |

## Risk

None. Steps 1 and 4 delete files; both are recoverable from git history.
