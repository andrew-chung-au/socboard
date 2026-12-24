import { fireEvent, screen, waitFor } from "@testing-library/react";
import type { Root } from "react-dom/client";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";

// The theme on the pages without a toggle (#390). Each test starts the app from main.tsx, as
// opening the address in a new tab does.

// Only the queue page calls useNow(). Making it throw shows "This page didn't load".
vi.mock("@/lib/useNow", () => ({
  useNow: () => {
    throw new Error("test render error");
  },
}));

// main.tsx keeps its root to itself. Each one is unmounted after its test: two apps left running
// would share window.history and redirect each other without end.
const { roots } = vi.hoisted(() => ({ roots: [] as Root[] }));
vi.mock("react-dom/client", async (importOriginal) => {
  const actual = await importOriginal<typeof import("react-dom/client")>();
  const createRoot: typeof actual.createRoot = (...args) => {
    const root = actual.createRoot(...args);
    roots.push(root);
    return root;
  };
  return { ...actual, createRoot };
});

const WAIT = { timeout: 8000 };
const TEST_TIMEOUT = 20_000;

const page = document.documentElement.classList;

async function openDirectly(path: string) {
  window.history.replaceState(null, "", path);
  await import("@/main");
}

function setTheme(stored: string | null, systemDark: boolean) {
  if (stored) localStorage.setItem("socboard.theme", stored);
  const original = window.matchMedia;
  vi.spyOn(window, "matchMedia").mockImplementation((query) => ({
    ...original(query),
    matches: systemDark,
  }));
}

beforeEach(() => {
  vi.resetModules();
  document.body.innerHTML = '<div id="root"></div>';
  // React and the error component log the error; keep the test output readable.
  vi.spyOn(console, "error").mockImplementation(() => {});
});

afterEach(() => {
  roots.splice(0).forEach((root) => root.unmount());
  vi.restoreAllMocks();
  localStorage.clear();
  sessionStorage.clear();
  page.remove("dark");
});

describe.each<[string, string]>([
  ["/nope", "Page not found"],
  ["/", "This page didn't load"],
])("%s opened directly, showing %s", (path, heading) => {
  it.each<[string | null, boolean, boolean]>([
    ["dark", false, true],
    ["light", true, false],
    [null, true, true],
    [null, false, false],
  ])(
    "stored %s, system dark %s: the page is dark %s",
    async (stored, systemDark, dark) => {
      setTheme(stored, systemDark);
      // The queue page only renders for a signed-in user.
      sessionStorage.setItem(
        "socboard.session",
        JSON.stringify({
          token: "test-token-u1",
          user: { id: "u1", username: "analyst-a", displayName: "Ana Alvarez", role: "analyst" },
        }),
      );

      await openDirectly(path);

      expect(await screen.findByRole("heading", { name: heading }, WAIT)).toBeInTheDocument();
      expect(page.contains("dark")).toBe(dark);
    },
    TEST_TIMEOUT,
  );
});

it(
  "stays dark from the not-found page to sign-in, where the first press of the toggle gives light",
  async () => {
    setTheme("dark", false);
    await openDirectly("/nope");

    fireEvent.click(await screen.findByRole("link", { name: "Go home" }, WAIT));
    const toggle = await screen.findByRole("button", { name: "Toggle dark mode" }, WAIT);
    expect(page.contains("dark")).toBe(true);
    fireEvent.click(toggle);

    await waitFor(() => expect(page.contains("dark")).toBe(false));
    expect(localStorage.getItem("socboard.theme")).toBe("light");
  },
  TEST_TIMEOUT,
);

it(
  "shows the not-found page in the system theme when the browser blocks localStorage",
  async () => {
    setTheme(null, true);
    const blocked = vi.spyOn(window, "localStorage", "get").mockImplementation(() => {
      throw new DOMException("denied", "SecurityError");
    });

    await openDirectly("/nope");

    expect(
      await screen.findByRole("heading", { name: "Page not found" }, WAIT),
    ).toBeInTheDocument();
    expect(page.contains("dark")).toBe(true);
    expect(blocked).toHaveBeenCalled();
  },
  TEST_TIMEOUT,
);
