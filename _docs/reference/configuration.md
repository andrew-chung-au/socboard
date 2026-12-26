# Configuration

Every runtime variable, from the one list in `socboard/settings.py` (a test fails if this table and that list disagree on a name or on the Secret and Required in deployed mode columns). The example env file at the repository root has the same names, with no values. Never put a value in this file, a commit or an issue.

| Variable | Secret | Required in deployed mode | Rule |
|---|---|---|---|
| `SOCBOARD_TOKEN_SECRET` | yes | yes | At least 32 characters, not counting leading and trailing spaces; required in every mode. In deployed mode it must also not be one repeated character, whitespace ignored (so `s s s ...` is refused). |
| `SOCBOARD_SEED_PASSWORD_ANALYST_A` | yes | no (the seed step needs it) | At least 12 characters; read by `make seed` only. |
| `SOCBOARD_SEED_PASSWORD_ANALYST_B` | yes | no (the seed step needs it) | At least 12 characters; read by `make seed` only. |
| `SOCBOARD_SEED_PASSWORD_LEAD` | yes | no (the seed step needs it) | At least 12 characters; read by `make seed`, and by the smoke check. |
| `SOCBOARD_INGEST_API_KEY` | yes | yes | At least 16 characters; without it ingest is closed and one warning is logged. In deployed mode it is required: at least 16 characters, no leading or trailing whitespace (HTTP strips it from the header, so such a key could never match), and not one repeated character, whitespace ignored. Also read by the smoke check. |
| `SOCBOARD_DATABASE_URL` | yes | yes | A valid database URL; default `socboard.db` in the repository root. In deployed mode it must be set. |
| `SOCBOARD_LOGIN_MAX_FAILURES` | no | no | Failed logins allowed per client address and username within the window before login answers 429; a whole number of 1 or more (default 5). See "Login attempt limits". |
| `SOCBOARD_LOGIN_CLIENT_MAX_FAILURES` | no | no | Failed logins allowed per client address, across all usernames, within the window; a whole number of 1 or more (default 20). |
| `SOCBOARD_LOGIN_WINDOW_SECONDS` | no | no | The length of the window, in seconds; a whole number of 1 or more (default 300). |
| `SOCBOARD_LOGIN_MAX_TRACKED` | no | no | The most (client, username) and client counters kept at once; the least recently failed is dropped first; a whole number of 1 or more (default 10000). |
| `SOCBOARD_TRUSTED_PROXIES` | no | no | A comma-separated list of IP addresses of reverse proxies whose `X-Forwarded-For` header is believed (default none: the header is ignored). See "Login attempt limits". |
| `SOCBOARD_INGEST_MAX_REQUESTS` | no | no | Requests with a valid ingest key allowed within the window before ingest answers 429; a whole number of 1 or more (default 60). See "Ingest rate limit". |
| `SOCBOARD_INGEST_WINDOW_SECONDS` | no | no | The length of the ingest window, in seconds; a whole number of 1 or more (default 60). |
| `SOCBOARD_NEW_PASSWORD` | yes | no | At least 12 characters, no NUL character; read by `make set-password` only. See "Resetting a user's password". |
| `SOCBOARD_HOST` | no | no | `127.0.0.1`, `localhost` or `::1` (default `127.0.0.1`); see "Binding beyond localhost". |
| `SOCBOARD_PORT` | no | no | A whole number from 1 to 65535 (default 8000). |
| `SOCBOARD_STATIC_DIR` | no | no | The built frontend folder (default `frontend/dist`); see "Serving the built site". |
| `SOCBOARD_MODE` | no | no | Exactly `deployed` turns deployed mode on. Any other value, including an empty one or a different case, leaves it off. `make run`, `make backend-run` and the tests never set it. A development run never starts in deployed mode: `make run` refuses it (exit 2, nothing started) and `make backend-run` removes it from the backend's environment and prints a line saying so. |

## Deployed mode

Deployed mode: with `SOCBOARD_MODE` set to `deployed`, the backend refuses to start (exit code 2) when the token secret, the ingest key or the database URL is missing, empty, too short or made only of whitespace, when the secret or the key is one repeated character (whitespace ignored), or when the key has leading or trailing whitespace. The message names the variable and never prints its value. Outside deployed mode nothing else changes.

## Login attempt limits

How it works: `POST /api/login` counts failed logins per client address and username, and per client address across usernames. At the limit it answers 429 `rate_limited` with a `Retry-After` header until enough old failures leave the window; a real and a made-up username get the same answer. The check runs before any password work. A successful login counts nothing. Because the three seeded usernames are public, the counters are keyed on the client address too: an outsider can only limit their own address, never another user signing in from a different address. The counters live in the process, assume one worker, and reset on restart; a second worker would multiply the limits. The client address is the socket peer. `X-Forwarded-For` is read only when the peer is listed in `SOCBOARD_TRUSTED_PROXIES`, and then the address is the rightmost entry that is not itself a listed proxy, so a forged header cannot choose another client's bucket. Behind a reverse proxy, list the proxy's address: left empty, every client shares the proxy's address, and one outsider's failures would refuse every login for a window. The server (uvicorn) has its own list, `FORWARDED_ALLOW_IPS` (default `127.0.0.1`): when the connection comes from an address in it, uvicorn replaces the peer address with the one from the forwarded header before the app sees it. Two cases follow. A proxy on the same host connects from `127.0.0.1`, uvicorn already supplies the client address, the app then sees an untrusted peer and ignores the header, and `SOCBOARD_TRUSTED_PROXIES` stays empty. A proxy on another address (a container, say) is not in uvicorn's default list, so the app reads the header itself and the proxy's address goes in `SOCBOARD_TRUSTED_PROXIES`. The image's start command must leave `FORWARDED_ALLOW_IPS` at its default or list only the proxy's address, never `*`: with `*` uvicorn believes any caller's header, and a forged one would choose its bucket. An IPv4-mapped IPv6 peer (`::ffff:a.b.c.d`) is treated as the IPv4 address.

## Ingest rate limit

How it works: `POST /api/alerts` accepts `SOCBOARD_INGEST_MAX_REQUESTS` requests with a valid ingest key per `SOCBOARD_INGEST_WINDOW_SECONDS` (default 60 per 60 seconds). Above that it answers 429 `rate_limited` with a `Retry-After` header and stores nothing (no alert, case or audit entry). The limit belongs to the ingest key as a whole, not to the `source` field, which a caller can change on every request. A missing or wrong key is 401 first and does not use the budget; a request with the valid key counts even if its body is then refused with 422; a refused request is not counted and does not extend the wait. The count lives in the process, assumes one worker, and resets on restart; a second worker would multiply the rate.

## Resetting a user's password

How it works: `make seed` never changes an existing user, so a new password for one is set with `make set-password ACCOUNT=<username>`. The new password is read from `SOCBOARD_NEW_PASSWORD`, which you set in your own shell or secret store, never on the command line; it is hashed the way login checks it and written to that one user's row, and nothing else changes. The rules are the seed's (at least 12 characters, no NUL character). The username must match a stored one exactly (login trims and then matches exactly, so no case folding or trimming here); a missing user, a blank or padded name, or a bad password exits 2 with fixed text and changes nothing, and the command never creates a user. It never prints the password, its hash or the name. It writes no audit entry, because the audit trail belongs to cases. Limits: a token issued before the change stays valid until it expires (8 hours); restarting the backend with a new `SOCBOARD_TOKEN_SECRET` signs everyone out; the failed-login counters of "Login attempt limits" are not cleared.

Limits for a deleted user's token: the token is refused as long as no new user has the deleted user's id. On Postgres, and on SQLite for a user deleted after migration `0003` was applied and for as long as it stays applied, an ordinary insert into the same database does not give that id out again. If a new user does get the id, the old token is accepted as that user until it expires (8 hours); a new `SOCBOARD_TOKEN_SECRET` signs everyone out. On SQLite, `0003` starts from the highest id that still exists, so a higher id that was deleted before `0003` was applied, or before it was applied again after a downgrade, can go to a new user, even after the upgrade. On either database the id can also come back through an insert that names it, a restored older database, or a new database used with the same secret. Code without migration `0003` cannot migrate a database that has it. Reasons: `_docs/decisions/2026-12-26T0023Z-user-ids-never-reused.md`.


## Build arguments

Build arguments, not runtime variables: `VITE_API_BASE_URL`, `VITE_FEATURE_REASSIGN`, `VITE_POLL_INTERVAL_MS` and `VITE_USE_MOCK` are fixed when the frontend is built (`make frontend-build`), so changing them later needs a rebuild.
