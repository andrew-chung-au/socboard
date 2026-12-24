# Capture screenshots of the app's own interface before the dev server is taken down

**Done in #392 on 2026-12-24:** the pictures are in `_docs/evidence/ui/2026-12-24/`, from the local demo (Part B). Part A was not run, because the server was removed on 2026-12-03.

## Purpose

Keep a few pictures of the working interface in the repository, so a reader can see the product after the live system is gone. Today only the observability screenshots are committed. Issue: none.

## Where to run it

- Part A: a browser on your own machine, signed in to the live dev app. A terminal on your own machine for the secret steps, opened at the repository root of a clean clone of `main`. Skip Part A if the live app no longer loads; Part B still gives a useful set.
- Part B: a terminal and a browser on your own machine, in the same clone.
- Not here: the agent's sandbox. The agent never holds the sign-in passwords.

## Before you start

1. Read the runbook section that hands out a password: `_docs/runbooks/deploy-and-teardown.md`, section 5 (steps 5.1 to 5.3). It reads one password at a time into your clipboard without printing it, and step 5.3 deletes the temporary file. Do those steps as they are written; this file does not repeat them.
2. Make the browser window about 1440 pixels wide, with no other tabs, bookmarks bar or extensions showing in the picture.

## Rules for every picture

- Never show a password, token, API key or the secrets file. Take the sign-in page before you paste anything, and take the other pictures after sign-in, when the password field is gone.
- Do not open the browser's developer tools in a picture.
- Save each picture as a PNG with the file name given in the step.
- All data shown is synthetic. A picture that shows a person's name or e-mail address from outside the app is retaken.

## Steps

### Part A: the live dev app

The address is in the README, "Live app" line. It is not repeated here because it changes when the server is rebuilt.

### Step 1: the sign-in page

Open the address in the browser.

Expected: the sign-in form, and the browser shows a valid HTTPS lock. Save a picture of the page including the address bar as `01-signin.png`.
If different: a certificate warning or a page that does not load means the server is down or its certificate failed. Stop Part A and go to Part B.

### Step 2: the health check

Open the address with `/api/health` added at the end.

Expected: a short JSON answer. Save a picture as `02-health.png`.

### Step 3: the queue, as an Analyst

Read `analyst-a`'s password to the clipboard with runbook step 5.1, then sign in as `analyst-a`.

Expected: the queue, most severe first. Save a picture as `03-queue.png`. If the queue holds only the smoke-check cases, that is fine; Part B gives a fuller one.
If different: a rate-limit message (429) means too many failed sign-ins; wait five minutes.

### Step 4: one case being worked

Open the newest case, claim it, then start investigating it.

Expected: the case page shows you as the owner and the status as Investigating. Save a picture as `04-case.png`.

### Step 5: closing needs a reason

Choose to close the case without a reason.

Expected: the form refuses until a reason is chosen. Save a picture as `05-close-needs-reason.png`. Then choose a reason and close the case.

### Step 6: the audit trail, as the Lead

Sign out. Read the Lead's password with runbook step 5.1 and sign in as `lead`. Open the case you just closed and its audit trail.

Expected: entries for the ingest, the claim, the start and the close, in that order. Save a picture as `06-audit-trail.png`.

### Step 7: clean up

Do runbook step 5.3 now, to delete the temporary secrets file.

Expected: the file is gone, as that step says.
If different: follow that step's "If different". Do not leave the file on disk.

### Part B: the local demo, no password handling

The frontend has a mock mode with its own throwaway sign-ins, meant for local demos. They are public in `frontend/src/services/mockService.ts` and mean nothing on the real system.

### Step 8: install the packages once

```
make install
```

Expected: it finishes without an error. It needs `bun`, `uv` and the npm registry.
If different: read the first error line; a missing tool is the usual cause.

### Step 9: start the demo

```
make frontend-start
```

Expected: the frontend dev server starts in the background on http://127.0.0.1:5173/ with the mock on.

### Step 10: the queue, case and audit trail in the demo

Open http://127.0.0.1:5173/ and sign in as `analyst-a` with the password `analyst-a-pass`. Wait about a minute so a few of the generated alerts arrive.

Expected: a queue with a mix of severities. Save a picture as `10-demo-queue.png`. Open one case and save `11-demo-case.png`. Sign out, sign in as `lead` with the password `lead-pass`, open a case that has history and save its audit trail as `12-demo-audit.png`.
If different: an empty queue means wait another minute and reload.

### Step 11: stop the demo

```
make frontend-stop
```

Expected: it reports that it stopped the server it started.

### Step 12: put the pictures in the repository

Put the PNG files in the folder `_docs/evidence/ui/2026-11-30/` on a new branch, by "Add file", "Upload files" on github.com, or tell the orchestrator where they are. Pictures from Part B are described in the README as the local demo, not the live system.

Expected: the files show in the branch under that folder.

## Record the result

Paste pass or fail for each step. Commit this file with the result. Results contain no secrets.

| Step | Pass or fail | Output or note |
|---|---|---|
| 1 | Not run | Not run: the server was removed on 2026-12-03. |
| 2 | Not run | Not run: the server was removed on 2026-12-03. |
| 3 | Not run | Not run: the server was removed on 2026-12-03. |
| 4 | Not run | Not run: the server was removed on 2026-12-03. |
| 5 | Not run | Not run: the server was removed on 2026-12-03. |
| 6 | Not run | Not run: the server was removed on 2026-12-03. |
| 7 | Not run | Not run: the server was removed on 2026-12-03. |
| 8 | Not run | The packages were already installed in the cloud session. |
| 9 | Pass | An agent ran it at commit 4143866; the mock-mode server started on http://127.0.0.1:5173/. |
| 10 | Pass | An agent took the pictures with a script (Playwright and Chromium, light mode, 1440 by 1024), within 20 seconds of each page load instead of after a minute's wait: the sample data already has all four severities. The file names are `queue.png`, `case.png`, `close-case-dialog.png`, `closed-cases.png` and `audit-trail.png`, not the ones in the step. |
| 11 | Pass | An agent ran it: `frontend stopped`. |
| 12 | Pass | An agent put the five files in `_docs/evidence/ui/2026-12-24/`, named for the capture date, not `_docs/evidence/ui/2026-11-30/`. The README describes them as the local demo. |

## Risk

Part A adds one case with its audit entries to the dev database. The audit trail is append-only, so they stay. The data is synthetic. If a picture shows a secret, delete it and retake it before it is committed.
