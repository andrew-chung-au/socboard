"""scripts/demo_site.py (#393): the hosted demo's policy, its 404.html and the check of the built files.

Each refused case changes one thing in a small folder that looks like Vite's output, and shows that the
script exits 1 and names the file and the reason but not the matched value. Every value is synthetic.
"""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "demo_site.py"
BASE = "/socboard/"
POLICY = (
    "default-src 'none'; script-src 'self'; style-src 'self' 'unsafe-inline'; font-src 'self'; "
    "img-src 'self' data:; connect-src 'none'; base-uri 'none'; form-action 'none'"
)
INDEX = """<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8" />
    <link rel="icon" href="/socboard/favicon.ico" type="image/x-icon" />
    <script type="module" crossorigin src="/socboard/assets/app.js"></script>
    <link rel="stylesheet" crossorigin href="/socboard/assets/app.css">
  </head>
  <body><div id="root"></div></body>
</html>
"""
APP = """const accounts = ["analyst-a-pass", "analyst-b-pass", "lead-pass"];
const fixed = ["http://localhost", "http://www.w3.org/2000/svg", "https://react.dev/errors/"];
"""


def build(tmp_path, files=None):
    """A small clean build, with `files` (path: text, or None to leave the file out) laid over it."""
    site = tmp_path / "demo"
    contents = {"index.html": INDEX, "favicon.ico": "x", "assets/app.js": APP, "assets/app.css": "body{}\n", **(files or {})}
    for relative, text in contents.items():
        if text is not None:
            path = site / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
    return site


def run(*arguments):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, arguments)], capture_output=True, text=True, timeout=60)


def test_a_clean_build_gets_the_policy_first_and_an_identical_404_page(tmp_path):
    site = build(tmp_path)
    done = run(site, BASE)
    assert done.returncode == 0, done.stderr
    page = (site / "index.html").read_text(encoding="utf-8")
    assert (site / "404.html").read_text(encoding="utf-8") == page
    tag = f'<meta http-equiv="Content-Security-Policy" content="{POLICY}" />'
    assert page.count(tag) == 1
    assert page.index(tag) < min(page.index("<script"), page.index("<link"))
    assert page.replace(f"\n    {tag}", "") == INDEX


def index_with(old, new):
    assert old in INDEX
    return {"index.html": INDEX.replace(old, new)}


# Joined here so that this file does not match the secret patterns itself.
FAKE_KEY = "AKIA" + "A" * 16
OUTSIDE = "index.html: loads a script, style or icon from outside the base path"
MARKUP = "index.html: holds markup not on the allowed list"
MOCK_OFF = "the mock was off"
OTHER_HOST = "names a host that is not on the allowed list"
SERVER = "server or worker output"

# id: (files laid over the clean build, the file named, the reason, a value that must not be printed)
REFUSED = {
    "no index.html": ({"index.html": None}, "index.html", "is missing", None),
    "no head for the policy": (index_with("<head>", ""), "index.html", "has no <head>", None),
    "script at the root": (index_with('src="/socboard/assets', 'src="/assets'), "index.html", OUTSIDE, "/assets"),
    "style at the root": (index_with('href="/socboard/assets', 'href="/assets'), "index.html", OUTSIDE, "/assets"),
    "icon at the root": (index_with("/socboard/favicon.ico", "/favicon.ico"), "index.html", OUTSIDE, "favicon"),
    "relative script": (index_with('src="/socboard/assets', 'src="./assets'), "index.html", OUTSIDE, "./assets"),
    "path that starts alike": (index_with('src="/socboard/', 'src="/socboard2/'), "index.html", OUTSIDE, "socboard2"),
    "path that climbs out": (index_with('src="/socboard/', 'src="/socboard/../'), "index.html", OUTSIDE, ".."),
    "encoded path that climbs out": (index_with('src="/socboard/', 'src="/socboard/%2e%2e/'), "index.html", OUTSIDE, "%2e"),
    "backslashes in a script's address": (index_with("</head>", '<script src="/socboard/..\\..\\x.js"></script></head>'), "index.html", OUTSIDE, "x.js"),
    "backslash in a style's address": (index_with("</head>", '<link rel="stylesheet" href="/socboard/..\\x.css"></head>'), "index.html", OUTSIDE, "x.css"),
    "backslash as an entity": (index_with('src="/socboard/', 'src="/socboard/..&#92;'), "index.html", OUTSIDE, ".."),
    "tab between the dots": (index_with('src="/socboard/', 'src="/socboard/.\t./'), "index.html", OUTSIDE, ".\t."),
    "newline between the dots": (index_with('src="/socboard/', 'src="/socboard/.\n./'), "index.html", OUTSIDE, "./"),
    "address that ends in dots": (index_with("/socboard/favicon.ico", "/socboard/.."), "index.html", OUTSIDE, ".."),
    "script in an svg": (index_with("<body>", '<body><svg><script href="/x.js"></script></svg>'), "index.html", OUTSIDE, "x.js"),
    "svg script by xlink:href": (index_with("<body>", '<body><svg><script xlink:href="/x.js"/></svg>'), "index.html", MARKUP, "x.js"),
    "import in a style element": (index_with("</head>", '<style>@import "/x.css";</style></head>'), "index.html", MARKUP, "x.css"),
    "address in a style attribute": (index_with("<body>", '<body style="background:url(/x.png)">'), "index.html", MARKUP, "x.png"),
    "base element": (index_with("<head>", '<head><base href="/socboard/x/">'), "index.html", MARKUP, None),
    "object": (index_with("<body>", '<body><object data="/x.svg"></object>'), "index.html", MARKUP, "x.svg"),
    "image with a srcset": (index_with("<body>", '<body><img srcset="/x.png 2x">'), "index.html", MARKUP, "x.png"),
    "preload with a source set": (index_with("</head>", '<link rel="preload" imagesrcset="/x.png 2x"></head>'), "index.html", MARKUP, "x.png"),
    "refresh to another address": (index_with("</head>", '<meta http-equiv="refresh" content="0;url=/x"></head>'), "index.html", MARKUP, "url="),
    "comment that a browser ends early": (index_with("<body>", '<body><!--><script src="/x.js"></script>-->'), "index.html", MARKUP, "x.js"),
    "end tag with an attribute": (index_with("</script>", '</script x><script src="/x.js"></script>'), "index.html", MARKUP, "x.js"),
    "script that closes itself": (index_with("</head>", '<script src="/socboard/a.js"/></head>'), "index.html", MARKUP, "a.js"),
    "tag in a script's text": (index_with("</script>", "<title></script>"), "index.html", MARKUP, None),
    "text that holds a tag": (index_with("<body>", "<body>&lt;title>"), "index.html", MARKUP, None),
    "script hidden in a title": (index_with("<body>", '<body><script/><title></script><script src="/x.js"></script></title>'), "index.html", MARKUP, "x.js"),
    "script of another site": (index_with('src="/socboard/', 'src="//cdn.example/'), "index.html", OUTSIDE, "cdn.example"),
    "no demo account": ({"assets/app.js": "const a = 1;\n"}, "index.html", MOCK_OFF, None),
    "one demo account missing": ({"assets/app.js": APP.replace("lead-pass", "x")}, "index.html", MOCK_OFF, None),
    "backend address in a script": ({"assets/api.js": 'f("https://api.example.com/v1")\n'}, "assets/api.js", OTHER_HOST, "example"),
    "http host in a style": ({"assets/app.css": "a{background:url(http://img.example/x)}"}, "assets/app.css", OTHER_HOST, "example"),
    "host in the page": (index_with("<body>", '<body><a href="https://a.example">x</a>'), "index.html", OTHER_HOST, "a.example"),
    "host that starts like an allowed one": ({"assets/a.js": '"http://localhost.example"'}, "assets/a.js", OTHER_HOST, "example"),
    "allowed name before an @": ({"assets/a.js": '"https://react.dev@b.example/"'}, "assets/a.js", OTHER_HOST, "example"),
    "host in capitals": ({"assets/a.js": '"HTTPS://A.EXAMPLE"'}, "assets/a.js", OTHER_HOST, "EXAMPLE"),
    "host with escaped slashes": ({"assets/a.js": '"https:\\/\\/a.example"'}, "assets/a.js", OTHER_HOST, "example"),
    "host joined at run time": ({"assets/a.js": "`https://${h}/x`"}, "assets/a.js", OTHER_HOST, "${h}"),
    "secret in a script": ({"assets/a.js": f'"{FAKE_KEY}"'}, "assets/a.js", "matches secret-patterns.txt line", FAKE_KEY),
    "secret in another file": ({"notes.txt": f"x\n{FAKE_KEY}\n"}, "notes.txt", "matches secret-patterns.txt line", FAKE_KEY),
    "server folder": ({"server/a.js": "x"}, "server", SERVER, None),
    "wrangler.json": ({"wrangler.json": "{}"}, "wrangler.json", SERVER, None),
    "nitro.json": ({"nitro.json": "{}"}, "nitro.json", SERVER, None),
    "worker file": ({"_worker.js": "x"}, "_worker.js", SERVER, None),
    "server module": ({"assets/a.mjs": "x"}, "assets/a.mjs", SERVER, None),
}


@pytest.mark.parametrize("case", REFUSED)
def test_a_bad_build_is_refused_and_named_without_the_value(case, tmp_path):
    files, name, reason, value = REFUSED[case]
    done = run(build(tmp_path, files), BASE)
    assert done.returncode == 1, done.stdout + done.stderr
    assert any(line.startswith(f"demo_site: {name}") and reason in line for line in done.stderr.splitlines()), done.stderr
    assert value is None or value not in done.stdout + done.stderr


@pytest.mark.parametrize("arguments", [(), ("demo",), ("demo", "socboard"), ("demo", "/socboard"), ("demo", BASE, "x")])
def test_wrong_arguments_exit_2(arguments):
    assert run(*arguments).returncode == 2


def test_demo_build_sets_every_vite_variable_the_frontend_reads():
    """So a value left in the shell never reaches the demo."""
    declared = set(re.findall(r"readonly (VITE_\w+)", (ROOT / "frontend" / "src" / "vite-env.d.ts").read_text(encoding="utf-8")))
    makefile = (ROOT / "Makefile").read_text(encoding="utf-8")
    recipe = makefile.split("\ndemo-build:", 1)[1].split("\n\n", 1)[0]
    assert declared and set(re.findall(r"(VITE_\w+)=", recipe)) == declared
    assert "--outDir=../dist/demo" in recipe
