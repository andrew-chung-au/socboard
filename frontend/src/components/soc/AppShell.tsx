import { Link, Navigate, useNavigate } from "@tanstack/react-router";
import { useEffect, useState, type ReactNode } from "react";
import { LogOut, Moon, Shield, Sun } from "lucide-react";
import { Button } from "@/components/ui/button";
import { useSession } from "@/lib/auth";
import { cn } from "@/lib/utils";
import { config, session } from "@/services";

function ThemeToggle() {
  const [dark, setDark] = useState(false);
  useEffect(() => {
    const stored = localStorage.getItem("socboard.theme");
    const d = stored
      ? stored === "dark"
      : window.matchMedia("(prefers-color-scheme: dark)").matches;
    setDark(d);
    document.documentElement.classList.toggle("dark", d);
  }, []);
  const toggle = () => {
    const d = !dark;
    setDark(d);
    document.documentElement.classList.toggle("dark", d);
    localStorage.setItem("socboard.theme", d ? "dark" : "light");
  };
  return (
    <Button
      variant="outline"
      size="icon"
      onClick={toggle}
      aria-label="Toggle dark mode"
      className="text-muted-foreground hover:text-foreground [&_svg]:size-[18px]"
    >
      {dark ? <Sun /> : <Moon />}
    </Button>
  );
}

/** The product mark and name, as in the header; className sets the size of the name. */
function Brand({ className }: { className?: string }) {
  return (
    <span className={cn("flex items-center gap-2 text-base font-semibold", className)}>
      <span className="flex h-6 w-6 items-center justify-center rounded-sm bg-primary text-primary-foreground">
        <Shield className="h-4 w-4" />
      </span>
      SOCBoard
    </span>
  );
}

export { Brand, ThemeToggle };

export function AppShell({ children }: { children: ReactNode }) {
  const { hydrated, session: s } = useSession();
  const navigate = useNavigate();
  if (!hydrated) return <div className="p-6 text-muted-foreground">Loading…</div>;
  if (!s) return <Navigate to="/login" />;
  const navCls = "rounded-sm px-3 py-1 text-[13px] leading-[18px] font-medium transition-colors";
  const activeNav = { className: "bg-accent text-accent-foreground" };
  const inactiveNav = {
    className: "text-muted-foreground hover:bg-muted hover:text-foreground",
  };
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-20 border-b bg-card">
        <div className="mx-auto flex min-h-14 max-w-[1392px] flex-wrap items-center gap-x-4 gap-y-2 px-6 py-2">
          <Link to="/" className="rounded-sm">
            <Brand />
          </Link>
          {config.useMock && (
            <span className="rounded-sm border border-warning-line bg-warning-bg px-1.5 text-xs font-medium uppercase text-warning">
              mock
            </span>
          )}
          <nav className="flex gap-1">
            <Link
              to="/"
              className={navCls}
              activeOptions={{ exact: true }}
              activeProps={activeNav}
              inactiveProps={inactiveNav}
            >
              Queue
            </Link>
            {s.user.role === "lead" && (
              <Link
                to="/closed"
                className={navCls}
                activeProps={activeNav}
                inactiveProps={inactiveNav}
              >
                Closed
              </Link>
            )}
          </nav>
          <div className="ml-auto flex flex-wrap items-center justify-end gap-2 sm:gap-3">
            <div className="flex flex-wrap items-center gap-x-1 rounded-sm border bg-surface-low px-2 sm:gap-x-2 sm:px-3 py-1 text-xs">
              <span>{s.user.displayName}</span>
              <span className="text-muted-foreground" aria-hidden="true">
                ·
              </span>
              <span className="font-mono text-muted-foreground">
                {s.user.username} · {s.user.role === "lead" ? "Lead" : "Analyst"}
              </span>
            </div>
            <ThemeToggle />
            <Button
              variant="outline"
              className="gap-1 px-3"
              onClick={() => {
                session.set(null);
                navigate({ to: "/login" });
              }}
            >
              <LogOut /> <span className="sr-only sm:not-sr-only">Log out</span>
            </Button>
          </div>
        </div>
      </header>
      <main className="mx-auto max-w-[1392px] p-6">{children}</main>
    </div>
  );
}
