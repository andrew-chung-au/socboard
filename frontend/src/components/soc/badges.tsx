import type { ReactNode } from "react";
import type { AssetCriticality, ClosingReason, Severity, Status } from "@/services";
import { CLOSING_REASON_LABELS } from "@/services";
import { cn } from "@/lib/utils";

const BADGE =
  "inline-flex shrink-0 items-center gap-1 whitespace-nowrap rounded-sm border px-2 py-1 text-xs font-medium";
const NEUTRAL = "bg-muted text-foreground";
const SECONDARY = "bg-secondary text-secondary-foreground";

const SEV: Record<Severity, { cls: string; mark: ReactNode }> = {
  Critical: {
    cls: "bg-sev-critical-bg text-sev-critical border-sev-critical-line/30",
    mark: <path d="M6 1L10.5 5.5H1.5L6 1ZM6 5.5L10.5 10H1.5L6 5.5Z" />,
  },
  High: {
    cls: "bg-sev-high-bg text-sev-high border-sev-high-line/30",
    mark: <path d="M6 2L10.5 9.5H1.5L6 2Z" />,
  },
  Medium: {
    cls: "bg-sev-medium-bg text-sev-medium border-sev-medium-line/30",
    mark: <rect x="2.5" y="2.5" width="7" height="7" rx="1" />,
  },
  Low: {
    cls: "bg-sev-low-bg text-sev-low border-sev-low-line/30",
    mark: <path d="M6 10L1.5 2.5H10.5L6 10Z" />,
  },
};

export function SeverityBadge({ severity }: { severity: Severity }) {
  const s = SEV[severity];
  return (
    <span className={cn(BADGE, s.cls)}>
      <svg className="h-3 w-3 shrink-0" viewBox="0 0 12 12" fill="currentColor" aria-hidden="true">
        {s.mark}
      </svg>
      {severity}
    </span>
  );
}

export function StatusBadge({ status }: { status: Status }) {
  return (
    <span className={cn(BADGE, status === "Investigating" ? SECONDARY : NEUTRAL)}>{status}</span>
  );
}

const REASON: Record<ClosingReason, string> = {
  true_positive: "border-destructive bg-destructive-bg text-destructive-text",
  false_positive: NEUTRAL,
  duplicate: cn(SECONDARY, "border-secondary-line"),
};

export function ReasonBadge({ reason }: { reason: ClosingReason | null }) {
  if (!reason) return <span className="text-muted-foreground">—</span>;
  return <span className={cn(BADGE, REASON[reason])}>{CLOSING_REASON_LABELS[reason]}</span>;
}

export function Criticality({
  value,
  badge = false,
}: {
  value: AssetCriticality;
  badge?: boolean;
}) {
  const warn = value === "High" || value === "Critical";
  return (
    <span
      className={
        badge
          ? cn(BADGE, warn ? "border-warning-line bg-warning-bg text-warning" : NEUTRAL)
          : "text-xs text-muted-foreground"
      }
    >
      crit: {value.toLowerCase()}
    </span>
  );
}

export function CountBadge({ children }: { children: ReactNode }) {
  return (
    <span className="tabular whitespace-nowrap rounded-sm border bg-surface-high px-2 py-1 font-mono text-xs">
      {children}
    </span>
  );
}
