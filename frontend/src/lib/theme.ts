/** The user's theme: the stored choice, or the system setting when none is stored or readable. */
export function isDarkTheme(): boolean {
  let stored: string | null = null;
  try {
    stored = localStorage.getItem("socboard.theme");
  } catch {
    // The browser blocks localStorage; this runs before the first render, so it must not throw.
  }
  return stored ? stored === "dark" : window.matchMedia("(prefers-color-scheme: dark)").matches;
}

export function showTheme(dark: boolean) {
  document.documentElement.classList.toggle("dark", dark);
}
