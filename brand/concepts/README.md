# Logo concepts (Control Room theme)

Exploration only; nothing here is used by the app yet.

- [`sheet.png`](sheet.png): ten concepts, each at 128 px, 32 px, a real 16 px favicon render magnified 4x, and on a light background.
- [`lockups.png`](lockups.png): the strongest six with the `SOCBoard` wordmark (IBM Plex Mono SemiBold), on dark and light, and as app icons.
- [`marks/`](marks/): every mark as a standalone SVG, dark and light.

Rebuild from the repository root with `python brand/concepts/build.py`. PNGs need the optional renderer `resvg-py` on `PYTHONPATH` and the IBM Plex fonts in `BRAND_FONT_DIR` (both OFL or MIT, kept outside the repository); without them only the SVGs are written.
