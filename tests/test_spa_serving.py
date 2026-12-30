"""Serving the built frontend from the app (#140), one test per acceptance criterion case.
The last section (#411) holds one table of paths with their whole answers, run for GET and HEAD.

Each test builds a small `dist` in a temporary folder (no bun) and points `SOCBOARD_STATIC_DIR`
at it. Files holding SECRET sit outside `dist`, where a traversal would reach them.
"""

import logging
import mimetypes
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from socboard.app import create_app

ROOT = Path(__file__).resolve().parents[1]
SECRET = "zz-secret-outside-dist-5c1e"
INDEX = "<!doctype html><title>SOCBoard test page</title><div id=root></div>"
ASSET = "console.log('asset');"
HASHED = "public, max-age=31536000, immutable"

# Files the #411 answer table needs, besides index.html, favicon.ico and assets/app-abc12345.js.
# `assets/login-jXGsir_-.js`, `assets/cases._id-CvxbaaBb.js` and `assets/font-abc12345.woff2` are
# hashed names (the shapes of names the frontend build writes: `_` and `-` in the hash, a dot in
# the stem, a digit in the extension). Of the other `assets/` names, none is hashed: wrong length,
# no hash, a nested folder or a compound extension.
FILE_BODIES = {
    name: f"body of {name}"
    for name in (
        ".hidden-exists",
        ".well-known/x.txt",
        "assets/login-jXGsir_-.js",
        "assets/cases._id-CvxbaaBb.js",
        "assets/font-abc12345.woff2",
        "assets/logo.svg",
        "assets/my-javascript.js",
        "assets/app-abc123.js",
        "assets/app-abc123456.js",
        "assets/sub/x-abc12345.js",
        "assets/x-abc12345.js.map",
    )
}


@pytest.fixture
def site(tmp_path):
    """tmp/outer/... holds secrets; tmp/outer/site/dist is the built site."""
    outer = tmp_path / "outer"
    dist = outer / "site" / "dist"
    (dist / "assets").mkdir(parents=True)
    (dist / "index.html").write_text(INDEX, encoding="utf-8")
    (dist / "assets" / "app-abc12345.js").write_text(ASSET, encoding="utf-8")
    (dist / "favicon.ico").write_bytes(b"icon")
    # #411: files the answer table below asks for (names and bytes are in FILE_BODIES).
    (dist / "assets" / "sub").mkdir()
    (dist / ".well-known").mkdir()
    for name, text in FILE_BODIES.items():
        (dist / name).write_text(text, encoding="utf-8")
    for secret in (
        outer / "socboard.db",
        outer / "site" / "socboard.db",
        outer / "pyproject.toml",
        outer / "site" / "pyproject.toml",
        outer / "secret.txt",
    ):
        secret.write_text(SECRET, encoding="utf-8")
    return dist


@pytest.fixture
def client(site, monkeypatch):
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(site))
    return TestClient(create_app())


def assert_entry_page(response):
    assert response.status_code == 200
    assert response.text == INDEX
    assert response.headers["content-type"].startswith("text/html")


def assert_json_error(response, status, code):
    assert response.status_code == status
    assert response.headers["content-type"].startswith("application/json")
    assert set(response.json()) == {"code", "message"}
    assert response.json()["code"] == code


def assert_no_leak(response):
    assert SECRET not in response.text
    assert response.status_code in (200, 404)
    if response.status_code == 200:
        assert response.text == INDEX


# --- criterion 1: entry page, screen route, asset ----------------------------------------------


def test_root_returns_the_entry_page(client):
    assert_entry_page(client.get("/"))


def test_screen_route_returns_the_entry_page_with_200(client):
    assert_entry_page(client.get("/cases/1"))


def test_asset_returns_the_file_with_its_content_type(client):
    response = client.get("/assets/app-abc12345.js")
    assert response.status_code == 200
    assert response.text == ASSET
    assert "javascript" in response.headers["content-type"]


def test_head_on_a_screen_route_returns_headers_without_a_body(client):
    response = client.head("/cases/1")
    assert response.status_code == 200
    assert response.content == b""
    assert response.headers["content-type"].startswith("text/html")


# --- criterion 2: /api stays the API -----------------------------------------------------------


def test_unknown_api_path_is_the_json_404(client):
    assert_json_error(client.get("/api/nothing-here"), 404, "not_found")


def test_api_itself_is_the_json_404(client):
    assert_json_error(client.get("/api"), 404, "not_found")


def test_api_with_a_trailing_slash_is_the_json_404(client):
    assert_json_error(client.get("/api/"), 404, "not_found")


def test_path_that_only_starts_like_api_is_a_screen_route(client):
    assert_entry_page(client.get("/apix"))


def test_wrong_method_on_an_api_route_is_still_405(client):
    response = client.post("/api/health")
    assert_json_error(response, 405, "method_not_allowed")
    assert "GET" in response.headers["allow"]


def test_wrong_method_on_an_unknown_api_path_is_still_404(client):
    assert_json_error(client.post("/api/nothing-here"), 404, "not_found")


# --- criterion 3: only GET and HEAD get the site -----------------------------------------------


@pytest.mark.parametrize("method", ["post", "put", "delete"])
def test_other_methods_on_a_screen_route_get_a_json_error(client, method):
    response = getattr(client, method)("/cases/1")
    assert_json_error(response, 405, "method_not_allowed")
    assert INDEX not in response.text


# --- criterion 4: /api unchanged ---------------------------------------------------------------


def test_openapi_is_identical_with_and_without_the_site(site, tmp_path, monkeypatch):
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(tmp_path / "no-such-folder"))
    without = create_app().openapi()
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(site))
    with_site = create_app().openapi()
    assert with_site == without
    assert all("{path" not in path for path in with_site["paths"])


def test_fallback_is_the_last_route_and_api_health_still_answers(client):
    assert client.get("/api/health").json() == {"status": "ok"}
    assert client.app.router.routes[-1].path == "/{path:path}"


# --- criterion 5: traversal --------------------------------------------------------------------


def test_encoded_slash_traversal_to_the_database_is_refused(client):
    assert_no_leak(client.get("/..%2f..%2fsocboard.db"))


def test_encoded_dot_traversal_to_pyproject_is_refused(client):
    assert_no_leak(client.get("/%2e%2e/pyproject.toml"))


def test_absolute_path_is_refused(client, site):
    secret = site.parent.parent / "secret.txt"
    # A full URL, so the double slash stays in the path instead of being read as a host.
    response = client.get("http://testserver/" + secret.as_posix())
    assert_no_leak(response)
    assert response.status_code == 404


@pytest.mark.parametrize("path", ["/a%00.js", "/%00"])
def test_encoded_nul_byte_is_the_json_404(client, path):
    assert_json_error(client.get(path), 404, "not_found")


def test_symlink_out_of_dist_is_refused(client, site):
    link = site / "assets" / "link.js"
    os.symlink(site.parent.parent / "secret.txt", link)
    assert_no_leak(client.get("/assets/link.js"))
    assert client.get("/assets/link.js").status_code == 404


# --- criterion 6: file-like and screen-like misses ---------------------------------------------


def test_missing_file_like_path_is_404_not_the_entry_page(client):
    assert_json_error(client.get("/assets/missing.js"), 404, "not_found")


def test_missing_extensionless_path_falls_back_to_the_entry_page(client):
    assert_entry_page(client.get("/queue/anything"))


# --- criterion 7: no dist folder ---------------------------------------------------------------


def test_without_a_dist_folder_the_app_is_unchanged(tmp_path, monkeypatch):
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(tmp_path / "no-such-folder"))
    app = create_app()
    client = TestClient(app)
    assert_json_error(client.get("/"), 404, "not_found")
    assert_json_error(client.get("/cases/1"), 404, "not_found")
    assert client.get("/api/health").json() == {"status": "ok"}
    assert all(getattr(route, "path", "") != "/{path:path}" for route in app.router.routes)


def test_a_folder_without_index_html_turns_the_feature_off(tmp_path, monkeypatch):
    (tmp_path / "empty").mkdir()
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(tmp_path / "empty"))
    assert_json_error(TestClient(create_app()).get("/"), 404, "not_found")


# --- criterion 8: no cookie, headers -----------------------------------------------------------


def test_entry_page_and_assets_set_no_cookie_and_the_chosen_cache_headers(client):
    page = client.get("/cases/1")
    asset = client.get("/assets/app-abc12345.js")
    other = client.get("/favicon.ico")
    assert page.headers["cache-control"] == "no-cache"
    assert asset.headers["cache-control"] == "public, max-age=31536000, immutable"
    assert other.headers["cache-control"] == "no-cache"
    for response in (page, asset, other):
        assert "set-cookie" not in response.headers
    assert not client.cookies


# --- #160: response headers on the files the app serves ----------------------------------------

NOSNIFF = "nosniff"
FRAME_GUARD = "frame-ancestors 'none'"
HEADER_NAMES = ("x-content-type-options", "content-security-policy")


@pytest.mark.parametrize(
    ("method", "path", "cache"),
    [
        ("get", "/", "no-cache"),
        ("head", "/", "no-cache"),
        ("get", "/cases/123", "no-cache"),
        ("get", "/assets/app-abc12345.js", "public, max-age=31536000, immutable"),
        ("head", "/assets/app-abc12345.js", "public, max-age=31536000, immutable"),
        ("get", "/favicon.ico", "no-cache"),
    ],
)
def test_a_served_file_has_exactly_the_two_headers_and_its_cache_rule(client, method, path, cache):
    response = getattr(client, method)(path)
    assert response.status_code == 200
    # get_list: the header is sent once, and the whole value is compared, so a longer policy fails.
    assert response.headers.get_list("x-content-type-options") == [NOSNIFF]
    assert response.headers.get_list("content-security-policy") == [FRAME_GUARD]
    assert response.headers["cache-control"] == cache
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("path", ["/api/health", "/api/x", "/assets/missing.js"])
def test_api_answers_and_the_json_404_carry_neither_header(client, path):
    response = client.get(path)
    assert response.status_code == (200 if path == "/api/health" else 404)
    for name in HEADER_NAMES:
        assert name not in response.headers


def test_the_405_carries_neither_header(client):
    response = client.post("/cases/1")
    assert response.status_code == 405
    for name in HEADER_NAMES:
        assert name not in response.headers


def test_the_proxy_configurations_set_no_header():
    for name in ("compose/Caddyfile", "terraform/server/bootstrap.sh.tftpl"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert "reverse_proxy" in text, name
        assert "header" not in text.lower(), name


# --- #160: the start-up warning for a bad static folder ----------------------------------------

WARNING_TEXT = "SOCBOARD_STATIC_DIR has no index.html; the frontend is not served"


def spa_records(caplog):
    return [record for record in caplog.records if record.name == "socboard.spa"]


@pytest.fixture
def no_default_dist(tmp_path, monkeypatch):
    """Point the default folder at one that does not exist, so frontend/dist is never read."""
    monkeypatch.setattr("socboard.spa.DEFAULT_STATIC_DIR", tmp_path / "no-default-dist")


@pytest.mark.parametrize("kind", ["no-index", "missing"])
def test_a_bad_static_folder_logs_one_fixed_warning(tmp_path, monkeypatch, caplog, kind):
    folder = tmp_path / "secret-folder-name-7d3a"
    if kind == "no-index":
        folder.mkdir()
    monkeypatch.setenv("SOCBOARD_STATIC_DIR", str(folder))
    caplog.set_level(logging.DEBUG)
    client = TestClient(create_app())
    records = spa_records(caplog)
    assert len(records) == 1
    assert records[0].levelno == logging.WARNING
    assert records[0].getMessage() == WARNING_TEXT
    assert_json_error(client.get("/"), 404, "not_found")
    for record in caplog.records:
        assert "secret-folder-name-7d3a" not in record.getMessage()
        assert str(tmp_path) not in record.getMessage()


@pytest.mark.parametrize("value", [None, "", "   "])
def test_an_unset_or_blank_static_dir_with_no_default_folder_logs_nothing(
    no_default_dist, monkeypatch, caplog, value
):
    if value is None:
        monkeypatch.delenv("SOCBOARD_STATIC_DIR", raising=False)
    else:
        monkeypatch.setenv("SOCBOARD_STATIC_DIR", value)
    caplog.set_level(logging.DEBUG)
    client = TestClient(create_app())
    assert_json_error(client.get("/"), 404, "not_found")  # nothing is served
    assert spa_records(caplog) == []


def test_a_valid_static_folder_logs_nothing(client, caplog):
    caplog.set_level(logging.DEBUG)
    assert_entry_page(TestClient(create_app()).get("/"))
    assert spa_records(caplog) == []


# --- #411: dotted paths, /api with extra slashes, assets/, a missing index.html -----------------

JSON_404_BODY = '{"code":"not_found","message":"Not found."}'
NOT_FOUND = "the JSON 404"
# A served file: (body, Cache-Control, Content-Type). Every field is compared.
ENTRY = (INDEX, "no-cache", "text/html; charset=utf-8")


def content_type_of(name):
    """The type Starlette sends for a file name: the guessed type, with a charset for text."""
    guessed = mimetypes.guess_type(name)[0] or "application/octet-stream"
    return guessed + ("; charset=utf-8" if guessed.startswith("text/") else "")


def file_body(name):
    return (FILE_BODIES[name], "no-cache", content_type_of(name))


def hashed_body(name):
    return (FILE_BODIES[name], HASHED, content_type_of(name))


ASSET_ROW = (ASSET, HASHED, content_type_of("app-abc12345.js"))
FAVICON_ROW = ("icon", "no-cache", content_type_of("favicon.ico"))


ANSWERS = [
    # The entry page, as before.
    *[
        (path, ENTRY)
        for path in (
            "/",
            "/login",
            "/closed",
            "/cases/1",
            "/v1.2/cases",
            "/apix",
            "/assetsx",
            "//",
            "//apix",
            "/.well-known/nothing",
            "/queue/anything",
        )
    ],
    # A path that is not a file and whose last non-empty segment has a dot: a missing name, an
    # existing folder (`.well-known`) and the decoded segments `.` and `..`.
    *[
        (path, NOT_FOUND)
        for path in (
            "/.hidden",
            "/foo.",
            "/cases/1.",
            "/x.js",
            "/foo.bar/",
            "/cases/1.5",
            "/.well-known",
            "/.well-known/",
            "/%2e",
            "/%2e/",
            "/cases/%2e",
            "/%2e%2e",
            "/cases/..%2f",
        )
    ],
    # /api with extra slashes is /api.
    *[
        (path, NOT_FOUND)
        for path in (
            "/api/x",
            "/api//x",
            "/api%2Fx",
            "//api/x",
            "///api/x",
            "//api",
            "//api/",
            "/%2Fapi/x",
            "//api/health",
        )
    ],
    # `assets` and a path under it that is not a file; the route reads the decoded path and does
    # not resolve `..`.
    *[
        (path, NOT_FOUND)
        for path in (
            "/assets",
            "/assets/",
            "//assets",
            "/assets/sub",
            "/assets/sub/",
            "/assets/nothing",
            "/assets%2Fx",
            "/assets/%2e%2e/login",
        )
    ],
    # An existing file is served whatever its name.
    ("/.hidden-exists", (FILE_BODIES[".hidden-exists"], "no-cache", "application/octet-stream")),
    (
        "/.well-known/x.txt",
        (FILE_BODIES[".well-known/x.txt"], "no-cache", "text/plain; charset=utf-8"),
    ),
    ("/favicon.ico", FAVICON_ROW),
    ("/index.html", ENTRY),
    # Only a hashed name directly in assets/ has the one-year lifetime.
    ("/assets/app-abc12345.js", ASSET_ROW),
    ("/assets/login-jXGsir_-.js", hashed_body("assets/login-jXGsir_-.js")),
    ("/assets/cases._id-CvxbaaBb.js", hashed_body("assets/cases._id-CvxbaaBb.js")),
    ("/assets/font-abc12345.woff2", hashed_body("assets/font-abc12345.woff2")),
    *[
        (f"/{name}", file_body(name))
        for name in (
            "assets/logo.svg",
            "assets/my-javascript.js",
            "assets/app-abc123.js",
            "assets/app-abc123456.js",
            "assets/sub/x-abc12345.js",
            "assets/x-abc12345.js.map",
        )
    ],
]


def request(client, method, path):
    # A full URL keeps a leading double slash in the path instead of reading it as a host.
    return client.request(method.upper(), "http://testserver" + path)


def assert_json_404(response, with_body):
    """The JSON 404: no Cache-Control, neither #160 header, the exact body (empty for HEAD)."""
    assert response.status_code == 404
    assert response.headers["content-type"] == "application/json"
    assert "cache-control" not in response.headers
    for name in HEADER_NAMES:
        assert name not in response.headers
    assert response.text == (JSON_404_BODY if with_body else "")


def assert_answer(response, method, expected):
    """The whole answer: status, content type, body, Cache-Control and the two headers."""
    if expected == NOT_FOUND:
        assert_json_404(response, with_body=method == "get")
        return
    body, cache, content_type = expected
    assert response.status_code == 200
    assert response.text == (body if method == "get" else "")
    assert response.headers["content-type"] == content_type
    assert response.headers.get_list("cache-control") == [cache]
    assert response.headers.get_list("x-content-type-options") == [NOSNIFF]
    assert response.headers.get_list("content-security-policy") == [FRAME_GUARD]
    assert "set-cookie" not in response.headers


@pytest.mark.parametrize("method", ["get", "head"])
@pytest.mark.parametrize(("path", "expected"), ANSWERS, ids=[path for path, _ in ANSWERS])
def test_every_path_gets_its_answer_for_get_and_head(client, method, path, expected):
    assert_answer(request(client, method, path), method, expected)


@pytest.mark.parametrize("method", ["post", "put", "delete"])
@pytest.mark.parametrize("path", ["/.hidden", "/assets", "/cases/1"])
def test_other_methods_on_these_paths_get_the_json_405(client, method, path):
    response = request(client, method, path)
    assert_json_error(response, 405, "method_not_allowed")
    for name in HEADER_NAMES:
        assert name not in response.headers


@pytest.mark.parametrize("method", ["post", "put", "delete"])
@pytest.mark.parametrize(
    "path", ["/api/x", "//api/x", "///api/x", "//api", "//api/", "/%2Fapi/x"]
)
def test_other_methods_on_api_paths_with_extra_slashes_are_the_json_404_like_api_x(
    client, method, path
):
    assert_json_404(request(client, method, path), with_body=True)


def test_api_health_still_answers_and_has_neither_header(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    for name in HEADER_NAMES:
        assert name not in response.headers


@pytest.mark.parametrize("method", ["get", "head"])
def test_a_missing_index_html_is_the_json_404_on_each_request(client, site, method):
    assert_answer(request(client, method, "/"), method, ENTRY)  # the page is there at first
    (site / "index.html").unlink()
    for path in ("/", "/cases/1", "/apix"):
        response = request(client, method, path)
        assert_answer(response, method, NOT_FOUND)
        assert str(site) not in response.text
        assert "index.html" not in response.text
    # Files that exist and the API are still served.
    assert_answer(request(client, method, "/assets/app-abc12345.js"), method, ASSET_ROW)
    assert_answer(request(client, method, "/favicon.ico"), method, FAVICON_ROW)
    assert client.get("/api/health").json() == {"status": "ok"}
    (site / "index.html").write_text(INDEX, encoding="utf-8")
    assert_answer(request(client, method, "/"), method, ENTRY)
