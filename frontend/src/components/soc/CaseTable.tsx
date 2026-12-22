import { useNavigate } from "@tanstack/react-router";
import type { CaseSummary } from "@/services";
import { age } from "@/lib/time";
import { Criticality, ReasonBadge, SeverityBadge, StatusBadge } from "./badges";

/** Renders cases in exactly the order given. Never sorts. */
export function CaseTable({
  cases,
  now,
  closed = false,
}: {
  cases: CaseSummary[];
  now: number;
  closed?: boolean;
}) {
  const navigate = useNavigate();
  return (
    <div className="overflow-x-auto rounded-md border bg-card">
      <table className="w-full min-w-[760px] text-sm">
        <thead>
          <tr className="border-b bg-surface-low text-left text-xs uppercase tracking-wider text-muted-foreground">
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Severity</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Title</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Type</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Asset</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Age</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">Owner</th>
            <th className="whitespace-nowrap px-3 py-2 font-semibold">
              {closed ? "Reason" : "Status"}
            </th>
          </tr>
        </thead>
        <tbody>
          {cases.map((c) => (
            <tr
              key={c.id}
              tabIndex={0}
              onClick={() => navigate({ to: "/cases/$id", params: { id: c.id } })}
              onKeyDown={(e) =>
                e.key === "Enter" && navigate({ to: "/cases/$id", params: { id: c.id } })
              }
              className="cursor-pointer border-b last:border-0 transition-colors hover:bg-surface-low focus-visible:-outline-offset-2"
            >
              <td className="px-3 py-2">
                <SeverityBadge severity={c.severity} />
              </td>
              <td className="max-w-[360px] px-3 py-2">
                <div className="truncate" title={c.title}>
                  {c.title}
                </div>
                <div className="font-mono text-xs text-muted-foreground">
                  {c.id} · {c.source}
                </div>
              </td>
              <td className="whitespace-nowrap px-3 py-2 font-mono text-xs text-muted-foreground">
                {c.alertType}
              </td>
              <td className="whitespace-nowrap px-3 py-2">
                <div className="font-mono text-xs">{c.asset}</div>
                <Criticality value={c.assetCriticality} />
              </td>
              <td className="tabular whitespace-nowrap px-3 py-2 font-mono text-xs text-muted-foreground">
                {age(c.alertTimestamp, now)}
              </td>
              <td className="whitespace-nowrap px-3 py-2 text-xs">
                {c.owner ? (
                  c.owner.displayName
                ) : (
                  <span className="text-muted-foreground">Unclaimed</span>
                )}
              </td>
              <td className="px-3 py-2">
                {closed ? (
                  <ReasonBadge reason={c.closingReason} />
                ) : (
                  <StatusBadge status={c.status} />
                )}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
