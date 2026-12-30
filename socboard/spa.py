"""Serve the built frontend (#140): the entry page for screen routes and the built files.

Setting, read when the app is built:
- `SOCBOARD_STATIC_DIR`: the folder `make frontend-build` writes. Default: `frontend/dist` in the
  repository root, found from this file, so the working directory does not matter. A relative
  value is relative to the working directory. A folder without `index.html` (or no folder) turns
  the feature off: no route is added and `GET /` is the existing 404. When the value is set and
  not blank, one WARNING on the logger `socboard.spa` says so, without the path.

Every file the fallback route returns carries `X-Content-Type-Options: nosniff` and
`Content-Security-Policy: frame-ancestors 'none'`; no other response does.

One fallback route is added last, after every API router (`add_spa_route`). It never matches a
path under `/api`, with or without extra leading slashes, so the existing JSON 404 and 405
answers do not change. A request for a file inside the folder returns it. Any other request is
the JSON 404 when its last non-empty segment contains a `.`, or when it is `assets` or a path
under `assets/`, or when `index.html` is missing (checked on each request); otherwise it returns
`index.html`. Only GET and HEAD are allowed, so another method gets the JSON 405.
"""

import logging
import os
import re
from collections.abc import Mapping
from pathlib import Path

from fastapi import FastAPI
from starlette.exceptions import HTTPException
from starlette.requests import Request
from starlette.responses import FileResponse, Response
from starlette.routing import Match, Route
from starlette.types import Scope

STATIC_DIR_VAR = "SOCBOARD_STATIC_DIR"
DEFAULT_STATIC_DIR = Path(__file__).resolve().parents[1] / "frontend" / "dist"

# The entry page names the hashed bundle, so it must be re-checked on every load. A file directly
# in `assets/` whose name is a stem, `-`, 8 characters of A-Z a-z 0-9 _ -, `.` and an extension
# of letters and digits is taken to have a content hash in its name (the shape of the Vite
# build's names; a hand-made name of that shape gets the long lifetime too). Every other file
# is re-checked on every load.
NO_CACHE = "no-cache"
IMMUTABLE = "public, max-age=31536000, immutable"
HASHED_NAME = re.compile(r"assets/[^/]+-[A-Za-z0-9_-]{8}\.[A-Za-z0-9]+")

# Sent by the app on every file it serves; the proxies set neither.
SECURITY_HEADERS = {
    "X-Content-Type-Options": "nosniff",
    "Content-Security-Policy": "frame-ancestors 'none'",
}

log = logging.getLogger(__name__)


def resolve_static_dir(source: Mapping[str, str]) -> str | None:
    """The real path of the built site, or None when there is no `index.html` to serve."""
    value = source.get(STATIC_DIR_VAR, "").strip()
    root = os.path.realpath(value if value else DEFAULT_STATIC_DIR)
    if os.path.isfile(os.path.join(root, "index.html")):
        return root
    if value:
        # Fixed text: the value is a path from the environment.
        log.warning("%s has no index.html; the frontend is not served", STATIC_DIR_VAR)
    return None


class _FallbackRoute(Route):
    api_prefix = ""

    def matches(self, scope: Scope) -> tuple[Match, Scope]:
        # Never match the API prefix, so an unknown /api path stays the existing JSON 404.
        # Leading slashes are dropped first, as in the file lookup, so `//api/x` is `/api/x`.
        path = "/" + scope["path"].lstrip("/")
        if path == self.api_prefix or path.startswith(self.api_prefix + "/"):
            return Match.NONE, {}
        return super().matches(scope)


def add_spa_route(app: FastAPI, root: str, api_prefix: str) -> None:
    """Register the fallback route; call it after every other route."""

    def serve(request: Request) -> Response:
        relative = request.path_params["path"]
        if "\0" in relative:
            raise HTTPException(404)
        # Join the path without its leading slashes (an absolute path must not replace the root),
        # then resolve symlinks and `..` and require the result to stay inside the folder.
        target = os.path.realpath(os.path.join(root, relative.lstrip("/")))
        if target.startswith(root + os.sep) and os.path.isfile(target):
            name = target[len(root) + 1 :].replace(os.sep, "/")
            cache = IMMUTABLE if HASHED_NAME.fullmatch(name) else NO_CACHE
            return FileResponse(target, headers={"Cache-Control": cache, **SECURITY_HEADERS})
        segments = [part for part in relative.split("/") if part]
        # A dot in the last segment names a file; `assets/` holds only files. Neither is a screen.
        if segments and ("." in segments[-1] or segments[0] == "assets"):
            raise HTTPException(404)
        index = os.path.join(root, "index.html")
        if not os.path.isfile(index):  # removed after the app was built
            raise HTTPException(404)
        return FileResponse(index, headers={"Cache-Control": NO_CACHE, **SECURITY_HEADERS})

    route = _FallbackRoute("/{path:path}", serve, methods=["GET"], include_in_schema=False)
    route.api_prefix = api_prefix
    app.router.routes.append(route)
