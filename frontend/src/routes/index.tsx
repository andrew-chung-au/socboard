import { createFileRoute } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { useState } from "react";
import { AlertTriangle } from "lucide-react";
import { AppShell } from "@/components/soc/AppShell";
import { CountBadge } from "@/components/soc/badges";
import { CaseTable } from "@/components/soc/CaseTable";
import { useSession } from "@/lib/auth";
import { useNow } from "@/lib/useNow";
import { api, config } from "@/services";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Queue — SOCBoard" },
      { name: "description", content: "Open security alert cases, ordered by severity then age." },
      { property: "og:title", content: "Queue — SOCBoard" },
      {
        property: "og:description",
        content: "Open security alert cases, ordered by severity then age.",
      },
    ],
  }),
  component: () => (
    <AppShell>
      <QueuePage />
    </AppShell>
  ),
});

type Filter = "all" | "mine" | "unclaimed";

function QueuePage() {
  const { session } = useSession();
  const now = useNow();
  const [filter, setFilter] = useState<Filter>("all");
  const q = useQuery({
    queryKey: ["queue"],
    queryFn: () => api.getQueue(),
    refetchInterval: config.pollIntervalMs,
    refetchIntervalInBackground: true,
    retry: false,
  });
  const all = q.data?.cases ?? [];
  // Filtering only removes rows; it never reorders.
  const shown = all.filter((c) =>
    filter === "mine" ? c.owner?.id === session?.user.id : filter === "unclaimed" ? !c.owner : true,
  );
  const updatedAgo = q.dataUpdatedAt
    ? Math.max(0, Math.floor((now - q.dataUpdatedAt) / 1000))
    : null;

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center gap-3">
        <h1 className="text-2xl font-semibold">Open queue</h1>
        <CountBadge>{all.length} open</CountBadge>
        <span
          className="tabular ml-auto font-mono text-xs text-muted-foreground"
          aria-live="polite"
        >
          {updatedAgo === null ? "loading…" : `updated ${updatedAgo}s ago`}
        </span>
        <div
          className="flex rounded-sm border bg-muted p-1 text-xs font-medium"
          role="group"
          aria-label="Filter"
        >
          {(["all", "mine", "unclaimed"] as Filter[]).map((f) => (
            <button
              key={f}
              onClick={() => setFilter(f)}
              aria-pressed={filter === f}
              className={cn(
                "cursor-pointer rounded-sm border px-3 py-1 capitalize",
                filter === f
                  ? "bg-card"
                  : "border-transparent text-muted-foreground hover:text-foreground",
              )}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      {q.isError && q.data && (
        <div
          role="alert"
          className="flex items-center gap-2 rounded-sm border border-warning-line bg-warning-bg px-3 py-2 text-xs text-warning"
        >
          <AlertTriangle className="h-4 w-4 shrink-0" /> Refresh failed:{" "}
          {(q.error as Error).message} Showing last known data; retrying.
        </div>
      )}

      {q.isPending ? (
        <div className="rounded-md border bg-card p-8 text-center text-muted-foreground">
          Loading queue…
        </div>
      ) : q.isError && !q.data ? (
        <div
          role="alert"
          className="rounded-md border border-destructive/30 bg-destructive-bg p-6 text-center text-sm text-destructive-text"
        >
          Could not load the queue: {(q.error as Error).message} Retrying automatically.
        </div>
      ) : shown.length === 0 ? (
        <div className="rounded-md border border-dashed bg-card p-8 text-center text-muted-foreground">
          {filter === "all"
            ? "No open cases. The queue is clear."
            : `No ${filter === "mine" ? "cases owned by you" : "unclaimed cases"}.`}
        </div>
      ) : (
        <CaseTable cases={shown} now={now} />
      )}
    </div>
  );
}
