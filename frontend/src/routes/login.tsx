import { createFileRoute, Navigate, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { CircleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Brand, ThemeToggle } from "@/components/soc/AppShell";
import { useSession } from "@/lib/auth";
import { api, ApiError, session } from "@/services";
import { MOCK_CREDENTIALS } from "@/services/mockService";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in — SOCBoard" },
      { name: "description", content: "Sign in to the SOCBoard alert triage board." },
      { property: "og:title", content: "Sign in — SOCBoard" },
      { property: "og:description", content: "Sign in to the SOCBoard alert triage board." },
    ],
  }),
  component: LoginPage,
});

function LoginPage() {
  const { hydrated, session: s } = useSession();
  const navigate = useNavigate();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // The server's message from the 401 that ended the last session (#131); null after a plain log out.
  const ended = session.endedMessage();

  if (hydrated && s) return <Navigate to="/" />;

  const submit = async (e: React.FormEvent) => {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const res = await api.login(username, password);
      session.set(res);
      navigate({ to: "/" });
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Sign in failed.");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex min-h-screen flex-col p-6">
      <div className="flex justify-end">
        <ThemeToggle />
      </div>
      <main className="m-auto w-full max-w-sm">
        <form onSubmit={submit} className="space-y-4 rounded-md border bg-card p-6">
          <div className="mb-6 space-y-1">
            <Brand className="text-2xl" />
            <h1 className="text-base font-semibold">Sign in</h1>
          </div>
          {ended && !error && (
            <p role="status" className="rounded-sm border bg-muted px-3 py-2 text-sm">
              {ended}
            </p>
          )}
          {error && (
            <p
              role="alert"
              className="flex items-center gap-2 rounded-sm border border-destructive/30 bg-destructive-bg px-3 py-2 text-xs text-destructive-text"
            >
              <CircleAlert className="h-[18px] w-[18px] shrink-0" /> {error}
            </p>
          )}
          <div className="space-y-1">
            <Label htmlFor="u">Username</Label>
            <Input
              id="u"
              className="font-mono md:text-[13px]"
              autoComplete="username"
              value={username}
              onChange={(e) => setUsername(e.target.value)}
              required
            />
          </div>
          <div className="space-y-1">
            <Label htmlFor="p">Password</Label>
            <Input
              id="p"
              type="password"
              autoComplete="current-password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </div>
          <Button type="submit" className="w-full" disabled={busy}>
            {busy ? "Signing in…" : "Sign in"}
          </Button>
        </form>
        {import.meta.env.VITE_USE_MOCK !== "false" && (
          <div className="mt-4 rounded-md border border-dashed p-3 text-xs">
            <p className="mb-3">
              This is a demo with made-up data. It runs only in your browser: nothing you type is
              sent anywhere, and your changes are lost when you reload or close the page. A new
              alert arrives every 20 seconds. To try another role, log out and sign in again in the
              same tab.
            </p>
            <div className="mb-1.5 font-medium text-muted-foreground">
              Mock mode — test accounts
            </div>
            <ul className="space-y-1 font-mono">
              {MOCK_CREDENTIALS.map((c) => (
                <li key={c.username}>
                  <button
                    type="button"
                    className="cursor-pointer rounded-sm hover:text-primary"
                    onClick={() => {
                      setUsername(c.username);
                      setPassword(c.password);
                    }}
                  >
                    {c.username} / {c.password}
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </main>
    </div>
  );
}
