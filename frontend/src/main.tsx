import { RouterProvider } from "@tanstack/react-router";
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";

import { isDarkTheme, showTheme } from "./lib/theme";
import { getRouter } from "./router";
// Self-hosted IBM Plex (SIL Open Font License), Latin subset, weights 400, 500 and 600.
// The font files are built into dist/assets; nothing is requested from Google.
import "@fontsource/ibm-plex-sans/latin-400.css";
import "@fontsource/ibm-plex-sans/latin-500.css";
import "@fontsource/ibm-plex-sans/latin-600.css";
import "@fontsource/ibm-plex-mono/latin-400.css";
import "@fontsource/ibm-plex-mono/latin-500.css";
import "@fontsource/ibm-plex-mono/latin-600.css";
import "./styles.css";

const rootElement = document.getElementById("root");
if (!rootElement) throw new Error("index.html has no #root element");

// Here and not only in ThemeToggle: the not-found and error pages have no toggle.
showTheme(isDarkTheme());

createRoot(rootElement).render(
  <StrictMode>
    <RouterProvider router={getRouter()} />
  </StrictMode>,
);
