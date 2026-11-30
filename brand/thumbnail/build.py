"""Build the SOCBoard GitHub social preview candidates (1280 x 640).

Writes one SVG per variant, and PNG renders plus a 400 px preview sheet when the optional
renderer `resvg-py` is importable (not a project dependency; keep it outside the repository and
put it on PYTHONPATH). Font: IBM Plex Mono (OFL) from BRAND_FONT_DIR.

Run from the repository root:  python brand/thumbnail/build.py
"""

from __future__ import annotations

import base64
import math
import os
from pathlib import Path

OUT = Path(__file__).resolve().parent
FONT_DIR = os.environ.get("BRAND_FONT_DIR", "")
W, H = 1280, 640
MONO = "IBM Plex Mono"

# Severity colours (glyph and colour together, as in the app).
CRIT, HIGH, MED, LOW = "#FF5A4E", "#FF9A3D", "#F2C94C", "#6AA9FF"


def glyph(kind: str, x: float, y: float, s: float, fill: str, outline: bool = False) -> str:
    """Severity glyph with its left edge at x and vertical centre at y; s is its height."""
    def up(cx):
        return f"{cx:.1f},{y - s / 2:.1f} {cx + s * 0.58:.1f},{y + s / 2:.1f} {cx - s * 0.58:.1f},{y + s / 2:.1f}"

    paint = f'fill="none" stroke="{fill}" stroke-width="{s * 0.14:.1f}" stroke-linejoin="round"' if outline else f'fill="{fill}"'
    if kind == "crit":
        return f'<polygon points="{up(x + s * 0.58)}" {paint}/><polygon points="{up(x + s * 1.82)}" {paint}/>'
    if kind == "high":
        return f'<polygon points="{up(x + s * 0.58)}" {paint}/>'
    if kind == "med":
        return f'<rect x="{x + s * 0.12:.1f}" y="{y - s * 0.44:.1f}" width="{s * 0.88:.1f}" height="{s * 0.88:.1f}" rx="{s * 0.1:.1f}" {paint}/>'
    cx = x + s * 0.58
    pts = f"{cx - s * 0.58:.1f},{y - s / 2:.1f} {cx + s * 0.58:.1f},{y - s / 2:.1f} {cx:.1f},{y + s / 2:.1f}"
    return f'<polygon points="{pts}" fill="none" stroke="{fill}" stroke-width="{s * 0.14:.1f}" stroke-linejoin="round"/>'


def head(bg: str, extra_defs: str = "") -> str:
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">'
        f"<defs>"
        f'<filter id="glow" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="10"/></filter>'
        f'<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="4"/></filter>'
        f'<pattern id="dots" width="24" height="24" patternUnits="userSpaceOnUse"><circle cx="2" cy="2" r="1.2" fill="#FFFFFF" opacity="0.06"/></pattern>'
        f"{extra_defs}</defs>"
        f'<rect width="{W}" height="{H}" fill="{bg}"/>'
        f'<rect width="{W}" height="{H}" fill="url(#dots)"/>'
    )


def name(x: float, y: float, size: int, fill: str, accent: str | None = None) -> str:
    out = f'<text x="{x}" y="{y}" font-family="{MONO}" font-weight="700" font-size="{size}" letter-spacing="{-size * 0.03:.1f}" fill="{fill}">SOCBoard</text>'
    if accent:
        out += f'<rect x="{x + 6}" y="{y + 34}" width="120" height="9" rx="4.5" fill="{accent}"/>'
    return out


# --- A. Ledger (refined from the Stitch design) ---------------------------------------------
def ledger() -> str:
    bg, card, rule, ink, muted, lime = "#141210", "#1E1B18", "#35302B", "#F6F4EE", "#8E867B", "#D9ED36"
    p = [head(bg)]
    # faint, unsorted marks drifting in from the top left
    for x, y, k, c, rot in [(90, 92, "high", muted, -14), (260, 70, "med", muted, 22), (430, 104, "low", muted, 15),
                            (590, 66, "high", CRIT, -24), (690, 118, "med", muted, 18), (520, 560, "low", muted, -12),
                            (220, 548, "high", muted, 30)]:
        p.append(f'<g opacity="0.35" transform="rotate({rot} {x} {y})">{glyph(k, x, y, 16, c, outline=True)}</g>')
    rows = [("crit", CRIT, "fs-fin-01", "analyst-a", 1.0), ("high", HIGH, "dc-01", "analyst-b", 0.82),
            ("med", MED, "web-02", "", 0.64), ("low", LOW, "vpn-gw", "", 0.46)]
    x0, y0, rw, rh, gap = 812, 86, 400, 98, 22
    for i, (k, c, asset, owner, bar) in enumerate(rows):
        y = y0 + i * (rh + gap)
        if i == 0:
            p.append(f'<rect x="{x0 - 4}" y="{y - 4}" width="{rw + 8}" height="{rh + 8}" rx="14" fill="{c}" opacity="0.35" filter="url(#glow)"/>')
        p.append(f'<rect x="{x0}" y="{y}" width="{rw}" height="{rh}" rx="10" fill="{card}" stroke="{c if i == 0 else rule}" stroke-width="{2 if i == 0 else 1.5}"/>')
        p.append(glyph(k, x0 + 26, y + 36, 26, c))
        p.append(f'<rect x="{x0 + 100}" y="{y + 31}" width="{int(190 * bar)}" height="10" rx="5" fill="{c}" opacity="0.85"/>')
        p.append(f'<text x="{x0 + 100}" y="{y + 76}" font-family="{MONO}" font-size="20" fill="{muted}">{asset}</text>')
        if owner:
            p.append(f'<circle cx="{x0 + rw - 40}" cy="{y + rh / 2}" r="17" fill="{lime}"/><circle cx="{x0 + rw - 40}" cy="{y + rh / 2}" r="6" fill="{bg}"/>')
        else:
            p.append(f'<circle cx="{x0 + rw - 40}" cy="{y + rh / 2}" r="15" fill="none" stroke="{muted}" stroke-width="2.5" stroke-dasharray="5 4"/>')
    p.append(name(60, 352, 146, ink, lime))
    p.append("</svg>")
    return "".join(p)


# --- B. Priority queue (from the Nano Banana idea, palette and hierarchy fixed) --------------
def queue() -> str:
    bg, ink, muted, panel = "#0C0D10", "#F4F1EA", "#7C8594", "#15171C"
    p = [head(bg, '<linearGradient id="fade" x1="0" x2="1"><stop offset="0" stop-color="#0C0D10" stop-opacity="0"/><stop offset="1" stop-color="#0C0D10"/></linearGradient>')]
    p.append(name(60, 210, 156, ink))
    rows = [("crit", CRIT, "Critical", "fs-fin-01", "New", ""),
            ("high", HIGH, "High", "dc-01", "Investigating", "analyst-a"),
            ("med", MED, "Medium", "web-02", "New", ""),
            ("low", LOW, "Low", "vpn-gw", "Closed", "analyst-b")]
    x0, y0, rw, rh, gap = 60, 286, 1160, 58, 14
    for i, (k, c, label, asset, status, owner) in enumerate(rows):
        y = y0 + i * (rh + gap)
        if i == 0:
            p.append(f'<rect x="{x0}" y="{y}" width="{rw}" height="{rh}" rx="8" fill="{c}" opacity="0.55" filter="url(#glow)"/>')
            p.append(f'<rect x="{x0}" y="{y}" width="{rw}" height="{rh}" rx="8" fill="{c}"/>')
            tc, sc = "#1A0B09", "#3A1511"
        else:
            p.append(f'<rect x="{x0}" y="{y}" width="{rw}" height="{rh}" rx="8" fill="{panel}" stroke="{c}" stroke-opacity="0.35"/>')
            p.append(f'<rect x="{x0}" y="{y}" width="6" height="{rh}" rx="3" fill="{c}"/>')
            tc, sc = c, muted
        gx = x0 + 28
        p.append(glyph(k, gx, y + rh / 2, 22, tc))
        p.append(f'<text x="{gx + 64}" y="{y + 38}" font-family="{MONO}" font-weight="600" font-size="24" fill="{tc}">{label}</text>')
        p.append(f'<text x="{gx + 250}" y="{y + 38}" font-family="{MONO}" font-size="24" fill="{tc if i == 0 else ink}" opacity="{1 if i == 0 else 0.85}">{asset}</text>')
        p.append(f'<text x="{gx + 470}" y="{y + 38}" font-family="{MONO}" font-size="24" fill="{sc}">{status}</text>')
        if owner:
            p.append(f'<text x="{gx + 760}" y="{y + 38}" font-family="{MONO}" font-size="24" fill="{sc}">{owner}</text>')
    p.append("</svg>")
    return "".join(p)


# --- C. Radar lock ----------------------------------------------------------------------------
def radar() -> str:
    bg, ink, muted, amb = "#0A0B0E", "#F4F1EA", "#6F7787", "#FFB547"
    cx, cy, r = 1000, 320, 220
    sweep_end = math.radians(-35)
    sx, sy = cx + r * math.cos(sweep_end), cy + r * math.sin(sweep_end)
    defs = (
        f'<radialGradient id="scope" cx="0.5" cy="0.5" r="0.5"><stop offset="0" stop-color="{amb}" stop-opacity="0.10"/>'
        f'<stop offset="1" stop-color="{amb}" stop-opacity="0"/></radialGradient>'
        f'<linearGradient id="sweep" x1="0" y1="0" x2="1" y2="0"><stop offset="0" stop-color="{amb}" stop-opacity="0"/><stop offset="1" stop-color="{amb}" stop-opacity="0.35"/></linearGradient>'
    )
    p = [head(bg, defs)]
    p.append(f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#scope)"/>')
    for rr in (r, r * 0.68, r * 0.36):
        p.append(f'<circle cx="{cx}" cy="{cy}" r="{rr:.0f}" fill="none" stroke="{amb}" stroke-opacity="{0.55 if rr == r else 0.22}" stroke-width="{2 if rr == r else 1.5}"/>')
    p.append(f'<line x1="{cx - r}" y1="{cy}" x2="{cx + r}" y2="{cy}" stroke="{amb}" stroke-opacity="0.18"/>')
    p.append(f'<line x1="{cx}" y1="{cy - r}" x2="{cx}" y2="{cy + r}" stroke="{amb}" stroke-opacity="0.18"/>')
    # sweep wedge trailing behind the arm
    a0 = math.radians(-95)
    wx, wy = cx + r * math.cos(a0), cy + r * math.sin(a0)
    p.append(f'<path d="M{cx},{cy} L{wx:.1f},{wy:.1f} A{r},{r} 0 0 1 {sx:.1f},{sy:.1f} Z" fill="{amb}" opacity="0.12"/>')
    p.append(f'<line x1="{cx}" y1="{cy}" x2="{sx:.1f}" y2="{sy:.1f}" stroke="{amb}" stroke-width="2.5"/>')
    # blips: (angle deg, radius fraction, colour)
    for ang, fr, col in [(150, 0.8, muted), (200, 0.5, muted), (100, 0.62, LOW), (250, 0.85, MED), (20, 0.45, muted), (60, 0.82, HIGH), (175, 0.25, muted)]:
        a = math.radians(ang)
        bx, by = cx + r * fr * math.cos(a), cy + r * fr * math.sin(a)
        p.append(f'<circle cx="{bx:.1f}" cy="{by:.1f}" r="5" fill="{col}" opacity="0.8"/>')
    # locked target: critical, with reticle and tag
    ta = math.radians(-52)
    tx, ty = cx + r * 0.7 * math.cos(ta), cy + r * 0.7 * math.sin(ta)
    p.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="16" fill="{CRIT}" opacity="0.6" filter="url(#soft)"/>')
    p.append(f'<circle cx="{tx:.1f}" cy="{ty:.1f}" r="7" fill="{CRIT}"/>')
    b, L = 24, 10
    for dx, dy in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        x1, y1 = tx + dx * b, ty + dy * b
        p.append(f'<path d="M{x1:.1f},{y1 - dy * L:.1f} L{x1:.1f},{y1:.1f} L{x1 - dx * L:.1f},{y1:.1f}" fill="none" stroke="{CRIT}" stroke-width="3"/>')
    lx, ly = tx - 200, ty - 74
    p.append(f'<line x1="{tx - 24:.1f}" y1="{ty - 24:.1f}" x2="{lx + 130:.1f}" y2="{ly + 5:.1f}" stroke="{CRIT}" stroke-width="1.5"/>')
    p.append(f'<rect x="{lx:.1f}" y="{ly - 18:.1f}" width="130" height="46" rx="6" fill="#1A0D0D" stroke="{CRIT}" stroke-width="1.5"/>')
    p.append(glyph("crit", lx + 12, ly + 5, 16, CRIT))
    p.append(f'<text x="{lx + 60:.1f}" y="{ly + 12:.1f}" font-family="{MONO}" font-weight="600" font-size="20" fill="{ink}">dc-01</text>')
    p.append(f'<text x="{cx - r:.0f}" y="{cy + r + 34}" font-family="{MONO}" font-size="18" fill="{muted}">09:41:02  claimed: analyst-a</text>')
    p.append(name(60, 352, 146, ink, amb))
    p.append("</svg>")
    return "".join(p)


# --- D. Priority queue in the new frontend design's tokens (frontend/design/, PR #385) --------
# Dark tokens copied from the design's Tailwind config.
DS = dict(bg="#0E1217", surface="#141921", low="#181E28", outline_v="#222B38", outline="#334155", ink="#E6EDF3",
          ink_v="#94A3B8", primary="#2DD4BF", sec_c="#1E2532", on_sec_c="#CBD5E1")
DS_SEV = {"crit": ("#2B1418", "#FCA5A5", "Critical"), "high": ("#2B1B10", "#FDBA74", "High"),
          "med": ("#27200D", "#FDE68A", "Medium"), "low": ("#112035", "#93C5FD", "Low")}
SANS = "IBM Plex Sans"


def ds_glyph(kind: str, x: float, y: float, s: float, fill: str) -> str:
    """The design's own badge glyphs (12-unit paths), scaled to s and placed with top-left (x, y)."""
    paths = {"crit": "M6 1L10.5 5.5H1.5L6 1ZM6 5.5L10.5 10H1.5L6 5.5Z", "high": "M6 2L10.5 9.5H1.5L6 2Z",
             "low": "M6 10L1.5 2.5H10.5L6 10Z"}
    k = s / 12
    if kind == "med":
        return f'<rect x="{x + 2.5 * k:.1f}" y="{y + 2.5 * k:.1f}" width="{7 * k:.1f}" height="{7 * k:.1f}" rx="{k:.1f}" fill="{fill}"/>'
    return f'<path transform="translate({x:.1f} {y:.1f}) scale({k:.3f})" d="{paths[kind]}" fill="{fill}"/>'


def queue_design() -> str:
    d = DS
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'<rect width="{W}" height="{H}" fill="{d["bg"]}"/>']
    p.append(f'<text x="56" y="206" font-family="{SANS}" font-weight="600" font-size="150" letter-spacing="-3" fill="{d["ink"]}">SOCBoard</text>')
    x0, y0, tw = 60, 272, 1160
    hh, rh = 46, 58
    rows = [("crit", "Credential dumping via LSASS access", "dc-01", "New", None),
            ("high", "Outbound beaconing to known C2 domain", "web-02", "Investigating", "analyst-a"),
            ("med", "Unusual PowerShell encoded command", "ws-mkt-11", "Investigating", "analyst-b"),
            ("low", "Brute-force attempts against VPN gateway", "vpn-gw", "New", None)]
    th = hh + rh * len(rows)
    p.append(f'<rect x="{x0}" y="{y0}" width="{tw}" height="{th}" rx="4" fill="{d["surface"]}" stroke="{d["outline_v"]}" stroke-width="1.5"/>')
    p.append(f'<path d="M{x0 + 4},{y0} H{x0 + tw - 4} a4,4 0 0 1 4,4 V{y0 + hh} H{x0} V{y0 + 4} a4,4 0 0 1 4,-4 Z" fill="{d["low"]}"/>')
    for label, cx in [("SEVERITY", 24), ("TITLE", 210), ("ASSET", 740), ("STATUS", 880), ("OWNER", 1036)]:
        p.append(f'<text x="{x0 + cx}" y="{y0 + 30}" font-family="{SANS}" font-weight="600" font-size="16" letter-spacing="1.2" fill="{d["ink_v"]}">{label}</text>')
    p.append(f'<line x1="{x0}" y1="{y0 + hh}" x2="{x0 + tw}" y2="{y0 + hh}" stroke="{d["outline_v"]}" stroke-width="1.5"/>')
    for i, (k, title, asset, status, owner) in enumerate(rows):
        ry = y0 + hh + i * rh
        if i:
            p.append(f'<line x1="{x0}" y1="{ry}" x2="{x0 + tw}" y2="{ry}" stroke="{d["outline_v"]}" stroke-width="1.5"/>')
        bg, fg, label = DS_SEV[k]
        bw = 46 + len(label) * 9.3
        p.append(f'<rect x="{x0 + 22}" y="{ry + 14}" width="{bw:.0f}" height="30" rx="4" fill="{bg}"/>')
        p.append(ds_glyph(k, x0 + 30, ry + 20, 18, fg))
        p.append(f'<text x="{x0 + 54}" y="{ry + 35}" font-family="{SANS}" font-weight="500" font-size="18" fill="{fg}">{label}</text>')
        p.append(f'<text x="{x0 + 210}" y="{ry + 36}" font-family="{SANS}" font-size="20" fill="{d["ink"]}">{title}</text>')
        p.append(f'<text x="{x0 + 740}" y="{ry + 36}" font-family="{MONO}" font-size="18" fill="{d["ink"]}">{asset}</text>')
        sw = 24 + len(status) * 8.9
        p.append(f'<rect x="{x0 + 878}" y="{ry + 14}" width="{sw:.0f}" height="30" rx="4" fill="{d["sec_c"]}" stroke="{d["outline"]}"/>')
        p.append(f'<text x="{x0 + 890}" y="{ry + 35}" font-family="{SANS}" font-weight="500" font-size="17" fill="{d["on_sec_c"]}">{status}</text>')
        p.append(f'<text x="{x0 + 1036}" y="{ry + 36}" font-family="{MONO}" font-size="18" fill="{d["ink"] if owner else d["ink_v"]}">{owner or "Unclaimed"}</text>')
    # the design's focus ring on the next case to work (the top, unclaimed Critical row)
    fy = y0 + hh
    p.append(f'<rect x="{x0 + 3}" y="{fy + 3}" width="{tw - 6}" height="{rh - 6}" rx="3" fill="none" stroke="{d["primary"]}" stroke-width="3"/>')
    p.append("</svg>")
    return "".join(p)


VARIANTS = [("a-ledger", "A. Ledger (from Stitch)", ledger), ("b-queue", "B. Priority queue (from Nano Banana)", queue), ("c-radar", "C. Radar lock", radar),
            ("d-queue-design", "D. Queue in the new design", queue_design)]


def render(svg: str, width: int | None = None) -> bytes | None:
    try:
        import resvg_py  # type: ignore
    except ImportError:
        return None
    kw = dict(font_dirs=[FONT_DIR], skip_system_fonts=True) if FONT_DIR else {}
    if width:
        kw["width"] = width
    return bytes(resvg_py.svg_to_bytes(svg_string=svg, **kw))


def preview_sheet(pngs: list[tuple[str, bytes]]) -> str:
    """Each variant at 400 px wide, as a link card shows it."""
    cw, chh, pad = 400, 200, 30
    w = pad + len(pngs) * (cw + pad)
    h = 300
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{w}" height="{h}" viewBox="0 0 {w} {h}">',
             f'<rect width="{w}" height="{h}" fill="#FFFFFF"/>',
             f'<text x="{pad}" y="40" font-family="{MONO}" font-weight="600" font-size="20" fill="#1F2328">At link-card size (400 px wide), on a white page</text>']
    for i, (label, b) in enumerate(pngs):
        x = pad + i * (cw + pad)
        uri = "data:image/png;base64," + base64.b64encode(b).decode()
        parts.append(f'<rect x="{x - 1}" y="69" width="{cw + 2}" height="{chh + 2}" rx="8" fill="#D0D7DE"/>')
        parts.append(f'<image x="{x}" y="70" width="{cw}" height="{chh}" xlink:href="{uri}"/>')
        parts.append(f'<text x="{x}" y="300" font-family="{MONO}" font-size="16" fill="#57606A" dy="-14">{label}</text>')
    parts.append("</svg>")
    return "".join(parts)


def main() -> None:
    small = []
    for slug, label, fn in VARIANTS:
        svg = fn()
        (OUT / f"{slug}.svg").write_text(svg + "\n", encoding="utf-8")
        b = render(svg)
        if b:
            (OUT / f"{slug}.png").write_bytes(b)
            small.append((label, render(svg, width=400)))
    if small:
        (OUT / "preview-400.png").write_bytes(render(preview_sheet(small)))
        print("wrote PNGs and preview-400.png")
    else:
        print("resvg-py not found: wrote SVG only")


if __name__ == "__main__":
    main()
