# Development

## Local demo (no configuration)

`make install`, then `make frontend-start` serves the real frontend on http://127.0.0.1:5173/ with an in-memory mock backend (`make frontend-stop` stops it). Sign in as `analyst-a` / `analyst-a-pass`, `analyst-b` / `analyst-b-pass` or `lead` / `lead-pass`. These sign-ins exist only in mock mode: they are in `frontend/src/services/mockService.ts`, a production build refuses to contain them, and they mean nothing on a deployed system. A new alert arrives every 20 seconds.

## Hosted demo

https://andrew-chung-au.github.io/socboard/ is the frontend in mock mode on GitHub Pages. It has no backend: everything runs in the visitor's browser with the sign-ins above, and a reload starts again from the original data. Decision: [the demo on GitHub Pages](../decisions/2026-12-24T0806Z-demo-on-github-pages.md).

- **Build:** `make demo-build` builds the frontend with the mock on, for the path `/socboard/`, to `dist/demo`. `scripts/demo_site.py` then adds a Content-Security-Policy that blocks every network call the page's code makes, copies `index.html` to `404.html`, and fails on a missing page, a file loaded from outside the path, a mock that is off, an unexpected host, a secret or server output. The target sets every `VITE_` variable itself, so values in the shell are ignored, and it never touches `frontend/dist`.
- **Publish:** `.github/workflows/demo.yml` (`socboard demo`) starts when `socboard verify` completes. It goes on only for a successful run of a push to `main`, builds the commit that was tested and publishes it only if it is still the newest on `main`. For a pull request both jobs are skipped. No make target publishes it.
- **Direct links have status 404:** Pages serves `404.html` for an address that is not a file, such as `/socboard/cases/C-1001`. The app opens normally, but the browser's console shows the 404 and search engines do not list the address. The start page has status 200.
- **Stop it:** disable the `socboard demo` workflow in the Actions tab, then unpublish the site under Settings, Pages. With Pages off and the workflow on, every run fails; nothing else is affected.

To look at `dist/demo` locally, serve it under `/socboard/`: at any other path its files are not found.

## Working with the real backend

Requires Python 3.12, uv, bun and make. From the project folder:

```sh
make install   # install the Python and frontend packages (needs bun and the npm registry); run once on a fresh checkout, before test or verify
make test      # run the pytest suite, then the frontend tests
make verify    # run tests, whitespace and weakened-test checks
```

Quick start, the whole local stack with one command:

1. `make install` (once, on a fresh checkout).
2. Set five environment variables in your shell: `SOCBOARD_TOKEN_SECRET`, `SOCBOARD_SEED_PASSWORD_ANALYST_A`, `SOCBOARD_SEED_PASSWORD_ANALYST_B`, `SOCBOARD_SEED_PASSWORD_LEAD` and `SOCBOARD_INGEST_API_KEY`. What each must hold is in the list below and in the ingest paragraph. The seed passwords are the sign-in passwords of `analyst-a`, `analyst-b` and `lead`; a user that already exists keeps its old password.
3. `make run`: checks the five variables first and starts nothing if one is missing or too short, then migrates and seeds the database, starts the backend on http://127.0.0.1:8000/ and the frontend, on the real API (mock off), on http://127.0.0.1:5173/. Leave `SOCBOARD_PORT` unset here: the frontend sends `/api` to port 8000.
4. `make stop` stops both.

Sign-in needs four environment variables, set once (names only here; never commit values):

- `SOCBOARD_TOKEN_SECRET`: the token signing secret, at least 32 characters, not counting leading and trailing spaces. The backend refuses to start without it. A good secret is a random value of at least 32 characters, for example from a password manager or `openssl rand -base64 32`.
- `SOCBOARD_SEED_PASSWORD_ANALYST_A`, `SOCBOARD_SEED_PASSWORD_ANALYST_B` and `SOCBOARD_SEED_PASSWORD_LEAD`: the passwords `make seed` gives the users `analyst-a`, `analyst-b` and `lead`, at least 12 characters each. All three are needed on every run, even when every user already exists. Seeding fails, and adds nothing, if one is missing or short.

Frontend against the real backend: the frontend uses an in-memory mock unless `VITE_USE_MOCK` is `false`. To use the backend: run `make migrate`, `make seed` and `make backend-run` (it listens on 127.0.0.1:8000), then export the variable in the shell and start the dev server (the Makefile does not set it; the value passes through from the shell):

```
export VITE_USE_MOCK=false
make frontend-start
```

The dev server sends every `/api` request to the backend on 127.0.0.1:8000 (`frontend/vite.config.ts`), so the backend needs no cross-origin (CORS) setting. The proxy is for the dev server only; a built site gets `/api` from the backend itself (see "Serving the built site" below), or needs `/api` routed to the backend by whatever else serves it.

Where the sign-in token is kept: in memory while the page is open, and in the browser's session storage (key `socboard.session`) so a refresh keeps the session. It is never put in local storage and never logged. It is cleared on log out and on any 401 from the server, which returns the user to the sign-in screen. Closing the tab ends the session.

Ingest (`POST /api/alerts`) takes the key in the `X-API-Key` header, from `SOCBOARD_INGEST_API_KEY` (at least 16 characters; without it ingest answers 401 to every request and the app logs one warning). Alerts are not de-duplicated, by design for Core: posting the same alert twice creates two cases.

Serving the built site: after `make frontend-build`, the backend serves `frontend/dist` itself: `/` and any other screen route (such as `/cases/1`) return `index.html`, and a file in the folder is returned as it is, whatever its name. The JSON 404 (`{"code":"not_found","message":"Not found."}`) answers a path that is not a file in the folder when its last non-empty segment contains a dot (`/x.js`, `/.hidden`, `/foo.`, `/.well-known`, and the decoded `.` and `..` of `/%2e` and `/%2e%2e`) and when its first segment is `assets` (`/assets`, `/assets/sub`, `/assets/nothing`). While `index.html` is missing, every path that is not a file in the folder gets the JSON 404; this is checked on each request, so putting the file back needs no restart. A path under `/api` with extra leading slashes (`//api/x`, `/%2Fapi/x`) is treated as `/api/x`: it never reaches the site and gets the answer `/api/x` gets. Only GET and HEAD get the site (`tests/test_spa_serving.py` holds the table of paths, run for both). The folder comes from `SOCBOARD_STATIC_DIR` (default: `frontend/dist` in the repository root, whatever the working directory; a relative value is relative to the working directory) and is read when the backend starts, so restart it after a rebuild only if `dist` did not exist before. A missing folder, or one without `index.html`, is not an error: the backend then serves the API only. A file directly in `assets/` whose name is a stem, `-`, 8 characters from `A-Z a-z 0-9 _ -`, `.` and an extension of letters and digits (`assets/index-DzlWRYqo.js`) is sent with `Cache-Control: public, max-age=31536000, immutable`; every other file, `index.html` included, is sent with `no-cache`. The shape is the one the frontend build gives its names; a name of that shape that is not a content hash would be cached for a year, and a build with another hash length would lose the long lifetime. The app sends `X-Content-Type-Options: nosniff` and `Content-Security-Policy: frame-ancestors 'none'` on the files it serves (not on `/api` answers or the JSON 404), the proxies do not set them, and a non-blank `SOCBOARD_STATIC_DIR` whose folder is missing or has no `index.html` logs one warning, `SOCBOARD_STATIC_DIR has no index.html; the frontend is not served`, when the app is built.

Binding beyond localhost: the backend listens on `127.0.0.1`, `localhost` or `::1` only, and `make backend-run` always does. The one exception is the flag `--allow-non-loopback-host` of `python -m socboard.server`, which lets `SOCBOARD_HOST` be an IP address such as `0.0.0.0`. Only the container image's start command may pass it, because the app must listen on an address Docker and the reverse proxy can reach. The image only declares port 8000 (`EXPOSE`); the Compose stack publishes it on `127.0.0.1` (see "Compose stack", Ports bullet, in `_docs/reference/operations.md`; `tests/test_compose.py` refuses any other mapping), and the Caddy site in `terraform/server/bootstrap.sh.tftpl` (not deployed now) reaches each app on the host's loopback (`127.0.0.1:8000` and `127.0.0.1:8100`, `terraform/server/main.tf`; decision 3 of `_docs/decisions/2026-11-13T2156Z-deploy.md`). It is a flag, not an environment variable, so a variable left in a developer's shell cannot open the server to the network. Do not pass it by hand or from `make`. The flag takes no value, and a wrong or unknown argument exits 2.

Postgres: set `SOCBOARD_DATABASE_URL` to a `postgresql+psycopg://` URL and `make migrate`, `make seed` and the backend use Postgres 16 instead of the SQLite default. CI runs migrate, seed, a health check and a login against a Postgres 16 service, and a second job runs the Python tests there (`.github/workflows/postgres.yml`; next paragraph). A failed Postgres connection is logged as fixed text, without the user or database name. On Postgres the audit trail is append-only too: migration `0002` adds four triggers that refuse an UPDATE, a DELETE, an insert that reuses an id and a TRUNCATE of `audit_entries`, and they stay on when `session_replication_role` is `replica`. They hold against a role that does not own the table; the table's owner and any superuser can still disable or drop them. The Compose stack ("Compose stack" below) creates two roles, an owner that runs the migrations and an application role that cannot switch the triggers off; `make migrate` on a host still connects with the one `SOCBOARD_DATABASE_URL`, so the role it uses owns the table and can switch them off, until the migration-URL follow-up #205.

Tests on Postgres: `make test` and `make verify` run the Python tests on SQLite. To run them on a Postgres 16 server instead, set the test variable named at the top of `tests/db_target.py` (it is not a runtime setting, so it is not in the table below) to a `postgresql+psycopg://` URL of a server whose databases the tests may create and drop, and run `uv run --locked pytest`. Each test gets a database of its own, named `socboard_t_` plus 12 hex digits, dropped when the test ends; the template databases those are copied from are dropped when the run ends. A run that is killed can leave them behind: they all start with `socboard_t_`. A value that is not such a URL stops the run without printing it. Tests marked `sqlite_only` need an SQLite file or SQLite features and are deselected on Postgres; tests marked `postgres_only` (the Postgres audit triggers and roles) are deselected on SQLite; the run prints both counts.
