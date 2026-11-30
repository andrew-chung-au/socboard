"""Build the SOCBoard logo concept sheet.

Writes one SVG per concept (dark and light), a contact sheet (sheet.svg) and, when the
optional renderer `resvg-py` is importable, PNG renders of the sheet and of each mark.
`resvg-py` is not a project dependency; install it somewhere outside the repository and
put it on PYTHONPATH. Fonts: IBM Plex Mono and IBM Plex Sans (OFL), from FONT_DIR.

Run from the repository root:  python brand/concepts/build.py
"""

from __future__ import annotations

import base64
import math
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT_DIR = os.environ.get("BRAND_FONT_DIR", "")

# Control Room tokens.
DARK = dict(bg="#0E1217", surface="#151B23", raised="#263040", fg="#E6EDF3", muted="#8B98A9", acc="#2DD4BF")
LIGHT = dict(bg="#F6F8FA", surface="#FFFFFF", raised="#D0D7DE", fg="#1F2933", muted="#57606A", acc="#0F766E")
SEV = dict(crit="#F2555A", high="#F28C38", med="#E3B341", low="#5B9BD5")


def tri(cx: float, cy: float, s: float, up: bool = True) -> str:
    """Equilateral-ish triangle centred on (cx, cy) with side s."""
    h = s * 0.866
    if up:
        pts = [(cx, cy - h * 2 / 3), (cx + s / 2, cy + h / 3), (cx - s / 2, cy + h / 3)]
    else:
        pts = [(cx, cy + h * 2 / 3), (cx + s / 2, cy - h / 3), (cx - s / 2, cy - h / 3)]
    return " ".join(f"{x:.2f},{y:.2f}" for x, y in pts)


# Each mark draws inside a 48 x 48 box, using the palette p.
def strip_rack(p):
    rows = []
    for i, (y, dx, tab) in enumerate([(9, 5, p["acc"]), (20, 0, p["fg"]), (31, 0, p["fg"])]):
        rows.append(
            f'<rect x="{6 + dx}" y="{y}" width="34" height="8" rx="1.5" fill="{p["raised"] if i else p["fg"]}"/>'
            f'<rect x="{6 + dx}" y="{y}" width="7" height="8" rx="1.5" fill="{tab}"/>'
        )
    return "".join(rows)


def split_flap(p):
    return (
        f'<rect x="7" y="6" width="34" height="17" rx="3" fill="{p["raised"]}"/>'
        f'<rect x="7" y="25" width="34" height="17" rx="3" fill="{p["raised"]}"/>'
        f'<clipPath id="ft{p["bg"][1:]}"><rect x="7" y="6" width="34" height="17"/></clipPath>'
        f'<clipPath id="fb{p["bg"][1:]}"><rect x="7" y="25" width="34" height="17"/></clipPath>'
        f'<polygon points="{tri(24, 25, 26)}" fill="{p["acc"]}" clip-path="url(#ft{p["bg"][1:]})"/>'
        f'<polygon points="{tri(24, 23, 26)}" fill="{p["acc"]}" clip-path="url(#fb{p["bg"][1:]})"/>'
        f'<rect x="4" y="22.5" width="4" height="3" rx="1" fill="{p["muted"]}"/>'
        f'<rect x="40" y="22.5" width="4" height="3" rx="1" fill="{p["muted"]}"/>'
    )


def constellation(p):
    pts = [(36, 9), (17, 11), (12, 21), (31, 26), (36, 35), (14, 39)]
    line = " ".join(f"{x},{y}" for x, y in pts)
    dots = "".join(f'<circle cx="{x}" cy="{y}" r="3" fill="{p["fg"]}"/>' for x, y in pts[1:])
    return (
        f'<polyline points="{line}" fill="none" stroke="{p["muted"]}" stroke-width="2.5" stroke-linejoin="round"/>'
        + dots
        + f'<circle cx="{pts[0][0]}" cy="{pts[0][1]}" r="5" fill="{p["acc"]}"/>'
    )


def seismic(p):
    return (
        f'<rect x="4" y="4" width="40" height="40" rx="6" fill="{p["surface"]}" stroke="{p["raised"]}" stroke-width="2"/>'
        f'<polyline points="9,30 19,30 24,11 29,36 32,30 39,30" fill="none" stroke="{p["fg"]}" stroke-width="4" '
        f'stroke-linecap="round" stroke-linejoin="round"/>'
        f'<circle cx="24" cy="11" r="4" fill="{p["acc"]}"/>'
    )


def pigeonholes(p):
    cells = []
    for r in range(3):
        for c in range(3):
            fill = p["acc"] if (r, c) == (0, 2) else p["raised"]
            cells.append(f'<rect x="{6 + c * 13}" y="{6 + r * 13}" width="10" height="10" rx="2" fill="{fill}"/>')
    return "".join(cells)


def lever_frame(p):
    out = [f'<rect x="6" y="38" width="36" height="5" rx="2" fill="{p["muted"]}"/>']
    for x in (12, 20, 36):
        out.append(f'<line x1="{x}" y1="38" x2="{x}" y2="15" stroke="{p["fg"]}" stroke-width="3.5" stroke-linecap="round"/>')
        out.append(f'<circle cx="{x}" cy="13" r="3.5" fill="{p["fg"]}"/>')
    out.append(f'<line x1="28" y1="38" x2="34" y2="9" stroke="{p["acc"]}" stroke-width="3.5" stroke-linecap="round"/>')
    out.append(f'<circle cx="34.4" cy="7.5" r="4" fill="{p["acc"]}"/>')
    return "".join(out)


def ledger_cursor(p):
    return (
        f'<rect x="8" y="9" width="32" height="4" rx="2" fill="{p["muted"]}"/>'
        f'<rect x="8" y="17" width="24" height="4" rx="2" fill="{p["muted"]}"/>'
        f'<rect x="8" y="25" width="28" height="4" rx="2" fill="{p["fg"]}"/>'
        f'<rect x="8" y="33" width="14" height="4" rx="2" fill="{p["acc"]}"/>'
        f'<rect x="25" y="30" width="7" height="10" rx="1" fill="{p["acc"]}"/>'
    )


def five_second_ring(p):
    r, cx, cy = 17, 24, 24

    def pt(deg):  # degrees clockwise from 12 o'clock
        a = math.radians(deg - 90)
        return cx + r * math.cos(a), cy + r * math.sin(a)

    sx, sy = pt(40)
    ex, ey = pt(350)
    mx, my = pt(30)
    return (
        f'<path d="M{sx:.2f},{sy:.2f} A{r},{r} 0 1 1 {ex:.2f},{ey:.2f}" fill="none" stroke="{p["fg"]}" '
        f'stroke-width="4.5" stroke-linecap="round"/>'
        f'<circle cx="{mx:.2f}" cy="{my:.2f}" r="4.5" fill="{p["acc"]}"/>'
        f'<polygon points="{tri(24, 26, 15)}" fill="{p["fg"]}"/>'
    )


def beacon(p):
    return (
        f'<polygon points="24,13 44,6 44,20" fill="{p["acc"]}" opacity="0.45"/>'
        f'<polygon points="20,42 28,42 26.5,19 21.5,19" fill="{p["fg"]}"/>'
        f'<rect x="19" y="40" width="10" height="3" rx="1" fill="{p["fg"]}"/>'
        f'<circle cx="24" cy="13" r="4.5" fill="{p["acc"]}"/>'
        + "".join(f'<circle cx="{x}" cy="{y}" r="1.6" fill="{p["muted"]}"/>' for x, y in [(6, 10), (10, 24), (5, 34), (13, 15), (38, 32), (42, 40), (34, 26)])
    )


def triage_tag(p):
    return (
        f'<path d="M17,5 H31 L38,12 V42 a2,2 0 0 1 -2,2 H12 a2,2 0 0 1 -2,-2 V12 Z" fill="{p["raised"]}"/>'
        f'<circle cx="24" cy="11" r="2.6" fill="{p["bg"]}"/>'
        f'<polygon points="{tri(24, 22.5, 12)}" fill="{p["fg"]}"/>'
        f'<line x1="11" y1="32" x2="37" y2="32" stroke="{p["bg"]}" stroke-width="1.6" stroke-dasharray="2.2 2"/>'
        f'<path d="M10,34 H38 V42 a2,2 0 0 1 -2,2 H12 a2,2 0 0 1 -2,-2 Z" fill="{p["acc"]}"/>'
    )


def strip_rack_sev(p):
    out = []
    for y, dx, tab in [(9, 6, SEV["crit"]), (20, 0, SEV["high"]), (31, 0, SEV["low"])]:
        out.append(f'<rect x="{5 + dx}" y="{y}" width="34" height="8" rx="2" fill="{p["raised"]}"/>')
        out.append(f'<rect x="{5 + dx}" y="{y}" width="6" height="8" rx="2" fill="{tab}"/>')
    out.append(f'<rect x="{5 + 6 + 30}" y="9" width="3" height="8" rx="1.5" fill="{p["acc"]}"/>')
    return "".join(out)


def split_flap_depth(p):
    lower = "#1C2430" if p is DARK else "#E3E8EE"
    return (
        f'<rect x="7" y="6" width="34" height="17" rx="3" fill="{p["raised"]}"/>'
        f'<rect x="7" y="25" width="34" height="17" rx="3" fill="{lower}"/>'
        f'<clipPath id="dt{p["bg"][1:]}"><rect x="7" y="6" width="34" height="17"/></clipPath>'
        f'<clipPath id="db{p["bg"][1:]}"><rect x="7" y="25" width="34" height="17"/></clipPath>'
        f'<polygon points="{tri(24, 25, 26)}" fill="{p["acc"]}" clip-path="url(#dt{p["bg"][1:]})"/>'
        f'<polygon points="{tri(24, 23, 26)}" fill="{p["acc"]}" opacity="0.7" clip-path="url(#db{p["bg"][1:]})"/>'
    )


def ring_elapsed(p):
    r, cx, cy = 17, 24, 24

    def pt(deg):
        a = math.radians(deg - 90)
        return cx + r * math.cos(a), cy + r * math.sin(a)

    (ax, ay), (bx, by), (cx2, cy2) = pt(0), pt(30), pt(42)
    return (
        f'<circle cx="24" cy="24" r="{r}" fill="none" stroke="{p["raised"]}" stroke-width="4.5"/>'
        f'<path d="M{cx2:.2f},{cy2:.2f} A{r},{r} 0 1 1 {ax:.2f},{ay:.2f}" fill="none" stroke="{p["fg"]}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<path d="M{ax:.2f},{ay:.2f} A{r},{r} 0 0 1 {bx:.2f},{by:.2f}" fill="none" stroke="{p["acc"]}" stroke-width="4.5" stroke-linecap="round"/>'
        f'<polygon points="{tri(24, 26, 15)}" fill="{p["acc"]}"/>'
    )


ROUND2 = [
    ("split-flap", "2. Split-flap cell", split_flap),
    ("split-flap-depth", "2b. Split-flap, lower flap shaded", split_flap_depth),
    ("five-second-ring", "8. Five-second ring", five_second_ring),
    ("ring-elapsed", "8b. Ring, 5 s arc in teal", ring_elapsed),
    ("triage-tag", "10. Triage tag", triage_tag),
    ("strip-rack-sev", "1b. Strip rack, severity tabs", strip_rack_sev),
]


def lockups() -> str:
    w, rh = 1540, 150
    h = 120 + rh * len(ROUND2)
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{DARK["bg"]}"/>',
        f'<text x="30" y="52" font-family="IBM Plex Mono" font-weight="600" font-size="30" fill="{DARK["fg"]}">Round 2: strongest marks as lockups and app icons</text>',
        f'<text x="30" y="84" font-family="IBM Plex Sans" font-size="17" fill="{DARK["muted"]}">Wordmark in IBM Plex Mono SemiBold. Left: dark. Middle: light. Right: app icon tile at 96 px and 40 px, and the app-bar size (20 px).</text>',
    ]
    for i, (slug, name, fn) in enumerate(ROUND2):
        y = 110 + i * rh
        parts.append(f'<text x="30" y="{y + 20}" font-family="IBM Plex Mono" font-size="15" fill="{DARK["muted"]}">{name}</text>')
        # dark lockup
        parts.append(f'<rect x="30" y="{y + 32}" width="520" height="100" rx="10" fill="{DARK["surface"]}" stroke="{DARK["raised"]}"/>')
        parts.append(f'<svg x="58" y="{y + 50}" width="64" height="64" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        parts.append(f'<text x="140" y="{y + 99}" font-family="IBM Plex Mono" font-weight="600" font-size="46" fill="{DARK["fg"]}">SOC<tspan fill="{DARK["muted"]}">Board</tspan></text>')
        # light lockup
        parts.append(f'<rect x="580" y="{y + 32}" width="520" height="100" rx="10" fill="{LIGHT["bg"]}"/>')
        parts.append(f'<svg x="608" y="{y + 50}" width="64" height="64" viewBox="0 0 48 48">{fn(LIGHT)}</svg>')
        parts.append(f'<text x="690" y="{y + 99}" font-family="IBM Plex Mono" font-weight="600" font-size="46" fill="{LIGHT["fg"]}">SOC<tspan fill="{LIGHT["muted"]}">Board</tspan></text>')
        # app icon tiles
        parts.append(f'<rect x="1130" y="{y + 34}" width="96" height="96" rx="22" fill="{DARK["surface"]}" stroke="{DARK["raised"]}" stroke-width="2"/>')
        parts.append(f'<svg x="1146" y="{y + 50}" width="64" height="64" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        parts.append(f'<rect x="1250" y="{y + 62}" width="40" height="40" rx="9" fill="{DARK["surface"]}" stroke="{DARK["raised"]}"/>')
        parts.append(f'<svg x="1256" y="{y + 68}" width="28" height="28" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        parts.append(f'<svg x="1316" y="{y + 72}" width="20" height="20" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        parts.append(f'<text x="1344" y="{y + 88}" font-family="IBM Plex Mono" font-weight="600" font-size="14" fill="{DARK["fg"]}">SOCBoard</text>')
    parts.append("</svg>")
    return "".join(parts)


MARKS = [
    ("strip-rack", "Flight-strip rack", "Strips sorted by urgency; the top one is pulled out: claimed.", strip_rack),
    ("split-flap", "Split-flap cell", "A departure-board cell mid-flip on a triangle: the board updates.", split_flap),
    ("constellation", "Constellation S", "Alerts as stars, triage joins them into an S; the newest is bright.", constellation),
    ("seismic", "Seismic spike", "A calm trace with one marked spike: the signal in the noise.", seismic),
    ("pigeonholes", "Pigeonhole board", "A board of slots with one lit: the next case to work.", pigeonholes),
    ("lever-frame", "Signal-box levers", "A railway lever frame with one lever pulled: one owner acts.", lever_frame),
    ("ledger-cursor", "Ledger cursor", "Log lines with a new entry being appended: the audit trail.", ledger_cursor),
    ("five-second-ring", "Five-second ring", "A timer ring with the 5 s mark and an alert glyph: the promise.", five_second_ring),
    ("beacon", "Beacon", "One beam across a scattered field: one signal among many.", beacon),
    ("triage-tag", "Triage tag", "A tear-off triage tag with the severity glyph.", triage_tag),
]


def mark_svg(fn, p, size: int, background: bool = False) -> str:
    bg = f'<rect width="48" height="48" fill="{p["bg"]}"/>' if background else ""
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 48 48" width="{size}" height="{size}">'
        f"{bg}{fn(p)}</svg>"
    )


def png(svg: str, width: int | None = None) -> bytes | None:
    try:
        import resvg_py  # type: ignore
    except ImportError:
        return None
    kwargs = {}
    if FONT_DIR:
        kwargs = dict(font_dirs=[FONT_DIR], skip_system_fonts=True)
    if width:
        kwargs["width"] = width
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, **kwargs))


def data_uri(b: bytes) -> str:
    return "data:image/png;base64," + base64.b64encode(b).decode()


def sheet() -> str:
    cols, cw, ch = 5, 300, 330
    w, h = cols * cw + 40, 2 * ch + 130
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
        f'<rect width="{w}" height="{h}" fill="{DARK["bg"]}"/>',
        f'<text x="30" y="52" font-family="IBM Plex Mono" font-weight="600" font-size="30" fill="{DARK["fg"]}">SOCBoard: logo concepts</text>',
        f'<text x="30" y="84" font-family="IBM Plex Sans" font-size="17" fill="{DARK["muted"]}">Each card: mark at 128 px, at 32 px, a real 16 px favicon render magnified 4x, and at 32 px on light.</text>',
    ]
    for i, (slug, name, line, fn) in enumerate(MARKS):
        x0 = 20 + (i % cols) * cw
        y0 = 110 + (i // cols) * ch
        parts.append(f'<rect x="{x0 + 10}" y="{y0}" width="{cw - 20}" height="{ch - 20}" rx="10" fill="{DARK["surface"]}" stroke="{DARK["raised"]}"/>')
        parts.append(f'<svg x="{x0 + 76}" y="{y0 + 18}" width="128" height="128" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        parts.append(f'<text x="{x0 + 30}" y="{y0 + 178}" font-family="IBM Plex Mono" font-weight="600" font-size="17" fill="{DARK["fg"]}">{i + 1}. {name}</text>')
        # wrap the description into two lines
        words, lines, cur = line.split(), [], ""
        for wd in words:
            if len(cur) + len(wd) + 1 > 34:
                lines.append(cur)
                cur = wd
            else:
                cur = (cur + " " + wd).strip()
        lines.append(cur)
        for j, ln in enumerate(lines[:3]):
            parts.append(f'<text x="{x0 + 30}" y="{y0 + 202 + j * 19}" font-family="IBM Plex Sans" font-size="14" fill="{DARK["muted"]}">{ln}</text>')
        row = y0 + 252
        parts.append(f'<svg x="{x0 + 30}" y="{row + 8}" width="32" height="32" viewBox="0 0 48 48">{fn(DARK)}</svg>')
        fav = png(mark_svg(fn, DARK, 16, background=True), width=16)
        if fav:
            parts.append(
                f'<image x="{x0 + 92}" y="{row}" width="48" height="48" image-rendering="optimizeSpeed" xlink:href="{data_uri(fav)}"/>'
            )
        parts.append(f'<rect x="{x0 + 170}" y="{row}" width="48" height="48" rx="6" fill="{LIGHT["bg"]}"/>')
        parts.append(f'<svg x="{x0 + 178}" y="{row + 8}" width="32" height="32" viewBox="0 0 48 48">{fn(LIGHT)}</svg>')
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    marks = OUT / "marks"
    marks.mkdir(exist_ok=True)
    for slug, _, _, fn in MARKS:
        (marks / f"{slug}-dark.svg").write_text(mark_svg(fn, DARK, 48, background=True) + "\n", encoding="utf-8")
        (marks / f"{slug}-light.svg").write_text(mark_svg(fn, LIGHT, 48, background=True) + "\n", encoding="utf-8")
    s = sheet()
    (OUT / "sheet.svg").write_text(s + "\n", encoding="utf-8")
    b = png(s)
    if b:
        (OUT / "sheet.png").write_bytes(b)
        print("wrote sheet.png")
    else:
        print("resvg-py not found: wrote SVG only")
    for slug, _, fn in ROUND2:
        for tag, pal in (("dark", DARK), ("light", LIGHT)):
            (marks / f"{slug}-{tag}.svg").write_text(mark_svg(fn, pal, 48, background=True) + "\n", encoding="utf-8")
    lk = lockups()
    (OUT / "lockups.svg").write_text(lk + "\n", encoding="utf-8")
    b = png(lk)
    if b:
        (OUT / "lockups.png").write_bytes(b)
        print("wrote lockups.png")


if __name__ == "__main__":
    main()
