import { RouterProvider } from "@tanstack/react-router";
import { render, screen } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { ErrorPage } from "@/components/soc/ErrorPage";
import { getRouter } from "@/router";

// The hosted demo (#393) is served under /socboard/. BASE_URL is Vite's `base`, and the router and
// the error page's "Go home" must follow it. Each test uses getRouter(), as main.tsx does.

const WAIT = { timeout: 8000 };
const TEST_TIMEOUT = 20_000;

function openAt(path: string) {
  window.history.replaceState(null, "", path);
  return render(<RouterProvider router={getRouter()} />);
}

afterEach(() => {
  vi.unstubAllEnvs();
  sessionStorage.clear();
  window.history.replaceState(null, "", "/");
});

describe.each(["/", "/socboard/"])("served under %s", (base) => {
  it(
    "opens the sign-in page from the start page and stays under the path",
    async () => {
      vi.stubEnv("BASE_URL", base);
      openAt(base);

      expect(await screen.findByRole("heading", { name: "Sign in" }, WAIT)).toBeInTheDocument();
      expect(window.location.pathname).toBe(`${base}login`);
    },
    TEST_TIMEOUT,
  );

  it(
    "keeps the not-found page's Go home under the path",
    async () => {
      vi.stubEnv("BASE_URL", base);
      openAt(`${base}nope`);

      expect(await screen.findByText("Page not found", {}, WAIT)).toBeInTheDocument();
      expect(screen.getByRole("link", { name: "Go home" })).toHaveAttribute("href", base);
    },
    TEST_TIMEOUT,
  );

  it("keeps the error page's Go home under the path", () => {
    vi.stubEnv("BASE_URL", base);
    render(<ErrorPage error="boom" onRetry={() => {}} />);

    expect(screen.getByRole("link", { name: "Go home" })).toHaveAttribute("href", base);
  });
});

describe("the demo notice on the sign-in page", () => {
  const NOTICE =
    "This is a demo with made-up data. It runs only in your browser: nothing you type is sent " +
    "anywhere, and your changes are lost when you reload or close the page. A new alert arrives " +
    "every 20 seconds. To try another role, log out and sign in again in the same tab.";

  it(
    "is shown above the list of accounts in mock mode",
    async () => {
      openAt("/login");

      const notice = await screen.findByText(NOTICE, {}, WAIT);
      const account = screen.getByRole("button", { name: /^analyst-a \// });
      expect(notice.compareDocumentPosition(account)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
    },
    TEST_TIMEOUT,
  );

  it(
    "is not shown with the mock off",
    async () => {
      vi.stubEnv("VITE_USE_MOCK", "false");
      openAt("/login");

      expect(await screen.findByRole("heading", { name: "Sign in" }, WAIT)).toBeInTheDocument();
      expect(screen.queryByText(/This is a demo/)).toBeNull();
    },
    TEST_TIMEOUT,
  );
});
