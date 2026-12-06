import { text } from "../../lib/messages";
import type { Decision, ObjectCard, Reversal, State } from "../../lib/types";

/** How to undo a saved decision: put back each previous one while it is still the decision this page saved. */
export function reversals<Value extends Decision>(
  previous: Record<string, Value | null>,
  saved: Value | null,
): Record<string, Reversal<Value>> {
  return Object.fromEntries(Object.entries(previous).map(([key, restore]) => [key, { restore, expected: saved }]));
}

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

/** The notice after one decision saved for several cards; ``count`` is the objects it changed. */
export function decisionsMessage(count: number, decision: Decision | null): string {
  switch (decision) {
    case "keep":
      return text.toastKeptMany(count);
    case "reject":
      return text.toastRejectedMany(count);
    case "undecided":
      return text.toastLaterMany(count);
    case null:
      return text.toastFollowsMany(count);
  }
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
