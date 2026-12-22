import { readFileSync } from "node:fs";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";

import { ReasonBadge, SeverityBadge, StatusBadge } from "@/components/soc/badges";

// The restyle (#388): the theme's text colours stay readable, and badges stay silent.

const css = readFileSync("src/styles.css", "utf8");

function theme(selector: string): Record<string, string> {
  const block = css.split(`\n${selector} {`)[1]?.split("}")[0] ?? "";
  return Object.fromEntries(
    [...block.matchAll(/--([\w-]+): (#[0-9a-f]{6});/g)].map((m) => [m[1], m[2]]),
  );
}

function luminance(hex: string): number {
  const [r = 0, g = 0, b = 0] = [1, 3, 5].map((i) => {
    const v = parseInt(hex.slice(i, i + 2), 16) / 255;
    return v <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4;
  });
  return 0.2126 * r + 0.7152 * g + 0.0722 * b;
}

function contrast(a: string, b: string): number {
  const [x, y] = [luminance(a), luminance(b)];
  return (Math.max(x, y) + 0.05) / (Math.min(x, y) + 0.05);
}

const PAIRS = [
  ...["background", "card", "surface-low", "muted", "surface-high"].flatMap((bg) => [
    ["foreground", bg],
    ["muted-foreground", bg],
  ]),
  ["primary-foreground", "primary"],
  ["accent-foreground", "accent"],
  ["secondary-foreground", "secondary"],
  ["destructive-foreground", "destructive"],
  ["destructive-text", "destructive-bg"],
  ["warning", "warning-bg"],
  ...["critical", "high", "medium", "low"].map((s) => [`sev-${s}`, `sev-${s}-bg`]),
] as [string, string][];

describe.each([":root", ".dark"])("theme %s", (selector) => {
  const vars = theme(selector);
  it.each(PAIRS)("%s on %s has a contrast of at least 4.5", (fg, bg) => {
    expect(contrast(vars[fg]!, vars[bg]!)).toBeGreaterThanOrEqual(4.5);
  });
});

describe("badges", () => {
  it("show their words once and are not live regions", () => {
    render(
      <>
        <SeverityBadge severity="Critical" />
        <StatusBadge status="Investigating" />
        <ReasonBadge reason="true_positive" />
      </>,
    );
    for (const text of ["Critical", "Investigating", "True positive"])
      expect(screen.getByText(text)).toBeInTheDocument();
    expect(screen.queryByRole("status")).toBeNull();
  });
});
