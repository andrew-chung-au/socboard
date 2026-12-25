import { createFileRoute, Link } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState, type ReactNode } from "react";
import { ArrowLeft } from "lucide-react";
import { toast } from "sonner";
import { AppShell } from "@/components/soc/AppShell";
import { Criticality, ReasonBadge, SeverityBadge, StatusBadge } from "@/components/soc/badges";
import { Button } from "@/components/ui/button";
import { Textarea } from "@/components/ui/textarea";
import { Label } from "@/components/ui/label";
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogFooter,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import {
  Select,
  SelectContent,
  SelectItem,
  SelectTrigger,
  SelectValue,
} from "@/components/ui/select";
import { useSession } from "@/lib/auth";
import { fmt } from "@/lib/time";
import { cn } from "@/lib/utils";
import {
  api,
  ApiError,
  CLOSING_REASON_LABELS,
  config,
  type CaseDetail,
  type ClosingReason,
} from "@/services";

export const Route = createFileRoute("/cases/$id")({
  head: ({ params }) => ({
    meta: [
      { title: `Case ${params.id} — SOCBoard` },
      { name: "description", content: "Alert case detail, notes and audit trail." },
      { property: "og:title", content: `Case ${params.id} — SOCBoard` },
      { property: "og:description", content: "Alert case detail, notes and audit trail." },
    ],
  }),
  component: () => (
    <AppShell>
      <CasePage />
    </AppShell>
  ),
});

function Field({
  label,
  className,
  children,
}: {
  label: string;
  className?: string;
  children: ReactNode;
}) {
  return (
    <div className={cn("min-w-0", className)}>
      <dt className="text-xs font-semibold tracking-[0.7px] text-muted-foreground">{label}</dt>
      <dd className="mt-1 break-words text-sm">{children}</dd>
    </div>
  );
}

function Panel({ title, children }: { title: string; children: ReactNode }) {
  return (
    <section className="rounded-md border bg-card p-4">
      <h2 className="mb-3 text-base font-semibold">{title}</h2>
      {children}
    </section>
  );
}

function CasePage() {
  const { id } = Route.useParams();
  const { hydrated, session } = useSession();
  const me = session?.user;
  const qc = useQueryClient();
  const caseQ = useQuery({ queryKey: ["case", id], queryFn: () => api.getCase(id), retry: false });
  const isLead = me?.role === "lead";
  // The audit trail is Lead-only (the backend answers an Analyst with 403), so it is not requested.
  const auditQ = useQuery({
    queryKey: ["audit", id],
    queryFn: () => api.getAudit(id),
    enabled: isLead,
    retry: false,
  });
  // The user list feeds only the Reassign control, so it is asked for only when that can show (#131).
  const usersQ = useQuery({
    queryKey: ["users"],
    queryFn: () => api.listUsers(),
    enabled: isLead && config.featureReassign,
    retry: false,
  });

  const [actionError, setActionError] = useState<string | null>(null);
  const [closeOpen, setCloseOpen] = useState(false);
  const [reason, setReason] = useState<ClosingReason | "">("");
  const [noteText, setNoteText] = useState("");
  const [reassignTo, setReassignTo] = useState("");

  const refresh = () => {
    qc.invalidateQueries({ queryKey: ["case", id] });
    qc.invalidateQueries({ queryKey: ["audit", id] });
    qc.invalidateQueries({ queryKey: ["queue"] });
    qc.invalidateQueries({ queryKey: ["closed"] });
  };

  const run = useMutation({
    mutationFn: async (fn: () => Promise<unknown>) => fn(),
    onMutate: () => setActionError(null),
    onSuccess: () => refresh(),
    onError: (err) => {
      const msg = err instanceof ApiError ? err.message : "The action failed.";
      setActionError(msg);
      toast.error(msg);
      refresh();
    },
  });

  if (!hydrated || caseQ.isPending)
    return (
      <div className="rounded-md border bg-card p-8 text-center text-muted-foreground">
        Loading case…
      </div>
    );
  if (caseQ.isError)
    return (
      <div className="space-y-3">
        <BackLink />
        <div
          role="alert"
          className="rounded-md border border-destructive/30 bg-destructive-bg p-6 text-sm text-destructive-text"
        >
          {(caseQ.error as Error).message}
        </div>
      </div>
    );

  const c: CaseDetail = caseQ.data;
  const isOwner = !!c.owner && c.owner.id === me?.id;
  const closed = c.status === "Closed";
  const canClaim = !c.owner && !closed;
  const canChangeStatus = (isOwner || isLead) && !closed;
  const canReassign = config.featureReassign && isLead && !!c.owner && !closed;
  // Only an Analyst who does not own the case: the server refuses anyone else as the new owner.
  const targets = usersQ.isError
    ? []
    : (usersQ.data ?? []).filter((u) => u.role === "analyst" && u.id !== c.owner?.id);
  const targetChosen = targets.some((u) => u.id === reassignTo);
  // Forgotten, not only hidden, so the choice does not come back if the case moves on again.
  if (reassignTo && reassignTo === c.owner?.id) setReassignTo("");
  const busy = run.isPending;
  // Every action is shown; one the case or the role does not allow is disabled, with the reason.
  // What is allowed is the same as before (canClaim, canChangeStatus, the status); the server still
  // refuses what it refuses (#131).
  const claimReason = closed
    ? "Already closed"
    : isOwner
      ? "You own this case"
      : c.owner
        ? `Claimed by ${c.owner.displayName}`
        : null;
  const startReason = closed
    ? "Already closed"
    : c.status !== "New"
      ? "Already investigating"
      : !canChangeStatus
        ? "Owner or Lead only"
        : null;
  const closeReason = closed
    ? "Already closed"
    : c.status !== "Investigating"
      ? "Start investigating first"
      : !canChangeStatus
        ? "Owner or Lead only"
        : null;

  return (
    <div className="space-y-6">
      <div className="space-y-2 border-b pb-4">
        <BackLink closed={closed && isLead} />
        <div className="flex flex-col gap-3 md:flex-row md:items-center md:justify-between">
          <div className="flex min-w-0 flex-wrap items-center gap-3">
            <SeverityBadge severity={c.severity} />
            <h1 className="min-w-0 max-w-full whitespace-pre-wrap break-words text-2xl font-semibold">
              {c.title}
            </h1>
            <StatusBadge status={c.status} />
            {closed && <ReasonBadge reason={c.closingReason} />}
          </div>
          <div className="flex shrink-0 flex-wrap gap-x-2 font-mono text-xs text-muted-foreground">
            <span>{c.id}</span>·<span>owner: {c.owner ? c.owner.displayName : "Unclaimed"}</span>
          </div>
        </div>
      </div>

      {actionError && (
        <div
          role="alert"
          className="flex items-start justify-between gap-3 rounded-sm border border-destructive/30 bg-destructive-bg px-3 py-2 text-sm text-destructive-text"
        >
          <span>
            <strong>Server refused the action:</strong> {actionError}
          </span>
          <button
            className="cursor-pointer rounded-sm text-xs underline"
            onClick={() => setActionError(null)}
          >
            Dismiss
          </button>
        </div>
      )}

      <div className="grid grid-cols-1 items-start gap-6 lg:grid-cols-3">
        <div className="space-y-6 lg:col-span-2">
          <Panel title="Alert">
            <dl className="grid grid-cols-1 gap-x-6 gap-y-3 sm:grid-cols-2">
              <Field label="Source">{c.source}</Field>
              <Field label="Type">
                <span className="font-mono text-[13px]">{c.alertType}</span>
              </Field>
              <Field label="Asset">
                <span className="flex flex-wrap items-center gap-2">
                  <span className="min-w-0 font-mono text-[13px]">{c.asset}</span>
                  <Criticality value={c.assetCriticality} badge />
                </span>
              </Field>
              <Field label="Alert time">
                <span className="tabular font-mono text-[13px]">{fmt(c.alertTimestamp)}</span>
              </Field>
              <Field label="Ingested">
                <span className="tabular font-mono text-[13px]">{fmt(c.ingestedAt)}</span>
              </Field>
              <Field label="Severity rule" className="border-t pt-2 sm:col-span-2">
                {c.severityRule}
              </Field>
            </dl>
            <div className="mt-3">
              <div className="text-xs font-semibold tracking-[0.7px] text-muted-foreground">
                Description
              </div>
              <p className="mt-1 whitespace-pre-wrap break-words rounded-sm border bg-surface-low p-3 font-mono text-[13px] leading-5">
                {c.description}
              </p>
            </div>
          </Panel>

          <Panel title={`Notes (${c.notes.length})`}>
            {c.notes.length === 0 ? (
              <p className="text-sm text-muted-foreground">No notes yet.</p>
            ) : (
              <ol className="space-y-3">
                {c.notes.map((n) => (
                  <li key={n.id} className="rounded-sm border bg-surface-low p-3">
                    <div className="mb-1 flex flex-wrap justify-between gap-x-3 text-xs text-muted-foreground">
                      <span className="text-foreground">{n.author.displayName}</span>
                      <span className="tabular font-mono">{fmt(n.createdAt)}</span>
                    </div>
                    <p className="whitespace-pre-wrap break-words text-sm">{n.text}</p>
                  </li>
                ))}
              </ol>
            )}
            {!closed && (
              <form
                className="mt-4 space-y-2 border-t pt-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  const text = noteText;
                  if (!text.trim()) return;
                  run.mutate(() => api.addNote(c.id, text).then(() => setNoteText("")));
                }}
              >
                <Label htmlFor="note">Add note</Label>
                <Textarea
                  id="note"
                  rows={3}
                  placeholder="Add a note…"
                  value={noteText}
                  onChange={(e) => setNoteText(e.target.value)}
                />
                <div className="flex justify-end">
                  <Button type="submit" variant="outline" disabled={busy || !noteText.trim()}>
                    Add note
                  </Button>
                </div>
              </form>
            )}
          </Panel>

          {isLead && (
            <Panel title="Audit trail">
              {auditQ.isPending ? (
                <p className="text-sm text-muted-foreground">Loading…</p>
              ) : auditQ.isError ? (
                <p
                  role="alert"
                  className="rounded-sm border border-destructive/30 bg-destructive-bg px-3 py-2 text-sm text-destructive-text"
                >
                  {(auditQ.error as Error).message}
                </p>
              ) : auditQ.data.length === 0 ? (
                <p className="text-sm text-muted-foreground">No entries.</p>
              ) : (
                <div className="overflow-x-auto">
                  <table className="w-full min-w-[520px] text-sm">
                    <thead>
                      <tr className="border-b text-left text-xs uppercase tracking-wider text-muted-foreground">
                        <th className="py-2 pr-3 font-semibold">When</th>
                        <th className="py-2 pr-3 font-semibold">Who</th>
                        <th className="py-2 pr-3 font-semibold">Action</th>
                        <th className="py-2 font-semibold">Detail</th>
                      </tr>
                    </thead>
                    <tbody>
                      {auditQ.data.map((a) => (
                        <tr key={a.id} className="border-b last:border-0 align-top">
                          <td className="tabular whitespace-nowrap py-2 pr-3 font-mono text-xs leading-5 text-muted-foreground">
                            {fmt(a.at)}
                          </td>
                          <td className="py-2 pr-3">
                            {a.actor === "system" ? (
                              <span className="text-muted-foreground">system</span>
                            ) : (
                              a.actor.displayName
                            )}
                          </td>
                          <td className="py-2 pr-3 font-mono text-xs leading-5">{a.action}</td>
                          <td className="whitespace-pre-wrap break-words py-2">{a.detail}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              )}
            </Panel>
          )}
        </div>

        <aside>
          <Panel title="Actions">
            <div className="space-y-3">
              {closed && (
                <p className="text-sm text-muted-foreground">This case is closed and read-only.</p>
              )}
              <Action
                id="claim"
                reason={canClaim ? null : claimReason}
                busy={busy}
                onClick={() => run.mutate(() => api.claimCase(c.id))}
              >
                Claim case
              </Action>
              <Action
                id="start"
                reason={startReason}
                busy={busy}
                onClick={() => run.mutate(() => api.transitionCase(c.id, "Investigating"))}
              >
                Start investigating
              </Action>
              <Action
                id="close"
                variant="destructive"
                reason={closeReason}
                busy={busy}
                onClick={() => {
                  setReason("");
                  setCloseOpen(true);
                }}
              >
                Close case…
              </Action>
              {!closed && !canChangeStatus && (
                <p className="text-xs text-muted-foreground">
                  Only the owner or a Lead can change status.
                </p>
              )}
              {canReassign && (
                <div className="space-y-1 border-t pt-3">
                  <Label htmlFor="reassign-to">Reassign to</Label>
                  <div className="flex gap-2">
                    <Select value={targetChosen ? reassignTo : ""} onValueChange={setReassignTo}>
                      <SelectTrigger id="reassign-to" className="min-w-0">
                        <SelectValue placeholder="Choose user" />
                      </SelectTrigger>
                      <SelectContent>
                        {targets.map((u) => (
                          <SelectItem key={u.id} value={u.id}>
                            {u.displayName} ({u.role})
                          </SelectItem>
                        ))}
                      </SelectContent>
                    </Select>
                    <Button
                      variant="outline"
                      disabled={busy || !targetChosen}
                      onClick={() =>
                        run.mutate(() =>
                          api.reassignCase(c.id, reassignTo).then(() => setReassignTo("")),
                        )
                      }
                    >
                      Reassign
                    </Button>
                  </div>
                  {usersQ.isError && (
                    <p
                      role="alert"
                      className="rounded-sm border border-destructive/30 bg-destructive-bg px-3 py-2 text-sm text-destructive-text"
                    >
                      {(usersQ.error as Error).message}
                    </p>
                  )}
                </div>
              )}
            </div>
          </Panel>
        </aside>
      </div>

      <Dialog open={closeOpen} onOpenChange={setCloseOpen}>
        <DialogContent>
          <DialogHeader>
            <DialogTitle>Close case {c.id}</DialogTitle>
            <DialogDescription>A closing reason is required.</DialogDescription>
          </DialogHeader>
          <RadioGroup
            value={reason}
            onValueChange={(v) => setReason(v as ClosingReason)}
            className="px-6 py-4"
          >
            {(Object.keys(CLOSING_REASON_LABELS) as ClosingReason[]).map((r) => (
              <Label
                key={r}
                htmlFor={`r-${r}`}
                className="flex cursor-pointer items-center gap-3 rounded-sm border p-3 text-sm font-normal hover:bg-surface-low has-[[data-state=checked]]:border-primary has-[[data-state=checked]]:bg-accent/30"
              >
                <RadioGroupItem id={`r-${r}`} value={r} />
                {CLOSING_REASON_LABELS[r]}
              </Label>
            ))}
          </RadioGroup>
          <DialogFooter>
            <Button variant="outline" onClick={() => setCloseOpen(false)}>
              Cancel
            </Button>
            <Button
              variant="destructive"
              disabled={!reason || busy}
              onClick={() => {
                if (!reason) return;
                setCloseOpen(false);
                run.mutate(() => api.transitionCase(c.id, "Closed", reason));
              }}
            >
              Close case
            </Button>
          </DialogFooter>
        </DialogContent>
      </Dialog>
    </div>
  );
}

/** An action button that is always shown; when `reason` is set it is disabled and the reason is shown under it. */
function Action({
  id,
  reason,
  busy,
  onClick,
  variant,
  children,
}: {
  id: string;
  reason: string | null;
  busy: boolean;
  onClick: () => void;
  variant?: "destructive";
  children: ReactNode;
}) {
  const reasonId = `action-${id}-reason`;
  return (
    <div>
      <Button
        className="w-full"
        variant={variant}
        disabled={busy || reason !== null}
        aria-disabled={reason !== null || undefined}
        aria-describedby={reason ? reasonId : undefined}
        onClick={onClick}
      >
        {children}
      </Button>
      {reason && (
        <p id={reasonId} className="mt-1 text-xs text-muted-foreground">
          {reason}
        </p>
      )}
    </div>
  );
}

/** Back to the list: a plain text link, not a button (#388). */
function BackLink({ closed }: { closed?: boolean }) {
  return (
    <Link
      to={closed ? "/closed" : "/"}
      className="inline-flex items-center gap-1 rounded-sm text-xs font-medium text-muted-foreground hover:text-foreground"
    >
      <ArrowLeft className="h-4 w-4" /> {closed ? "Closed cases" : "Queue"}
    </Link>
  );
}
