import { api } from "./api";
import { app } from "./app.svelte";
import { text } from "./messages";
import type { ThemeDecision } from "./types";

/** The notice after one decision saved for several themes. */
export function themesMessage(count: number, decision: ThemeDecision | null): string {
  if (decision === "keep") return text.toastThemesKept(count);
  if (decision === "reject") return text.toastThemesRejected(count);
  return text.toastThemesCleared(count);
}

export function themeMessage(name: string, decision: ThemeDecision | null): string {
  if (decision === "keep") return text.toastThemeKept(name);
  if (decision === "reject") return text.toastThemeRejected(name);
  return text.toastThemeCleared(name);
}

/** The decision a click on Keep or Reject leaves: the chosen one, or none when it was chosen already. */
export function toggledDecision(current: ThemeDecision | null, chosen: ThemeDecision): ThemeDecision | null {
  return current === chosen ? null : chosen;
}

/** Saves a theme's decision with an undo, then lets lists and counts catch up; returns whether it saved. */
export async function saveThemeDecision(
  selection: number,
  theme: { key: string; name: string },
  next: ThemeDecision | null,
): Promise<boolean> {
  const saved = await app.save(async () => {
    const result = await api.decideTheme(selection, theme.key, next);
    app.notify(themeMessage(theme.name, next), () =>
      api.restoreThemes(selection, { [theme.key]: { restore: result.previous, expected: next } }),
    );
  });
  app.changed();
  return saved;
}
