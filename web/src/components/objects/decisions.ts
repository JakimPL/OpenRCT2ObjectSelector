import { text } from "../../lib/messages";
import type { Decision, ObjectCard, State, ThemeDecision } from "../../lib/types";

export type Flash = "keep" | "reject" | "neutral";

const NEXT: Record<"none" | Decision, Decision | null> = {
  none: "keep",
  keep: "reject",
  reject: "undecided",
  undecided: null,
};

const STATES: Record<Decision, State> = { keep: "keep", reject: "reject", undecided: "undecided" };

/** Follow themes → keep → reject → decide later → follow themes. */
export function cycle(own: Decision | null): Decision | null {
  return NEXT[own ?? "none"];
}

/** A dashed ring when the state comes from a theme, a solid one for the object's own choice. */
export function ringClass(card: Pick<ObjectCard, "state" | "origin">): string {
  if (card.state === "undecided") return "";
  return `ring-${card.origin === "own" ? "own" : "theme"}-${card.state}`;
}

/** What a card shows right after a click, before the server confirms; following themes waits for the server. */
export function optimistic(decision: Decision | null): Partial<ObjectCard> {
  if (decision === null) return { own: null };
  return { own: decision, state: STATES[decision], origin: "own", mixed: false };
}

export function flashOf(decision: Decision | null): Flash {
  return decision === "keep" || decision === "reject" ? decision : "neutral";
}

export function themeMessage(name: string, decision: ThemeDecision | null): string {
  if (decision === "keep") return text.toastThemeKept(name);
  if (decision === "reject") return text.toastThemeRejected(name);
  return text.toastThemeCleared(name);
}

export function decisionMessage(name: string, decision: Decision | null, colors: number): string {
  const subject = colors > 1 ? text.withColors(name, colors) : `“${name}”`;
  switch (decision) {
    case "keep":
      return text.toastKept(subject);
    case "reject":
      return text.toastRejected(subject);
    case "undecided":
      return text.toastLater(subject);
    case null:
      return text.toastFollows(subject);
  }
}
