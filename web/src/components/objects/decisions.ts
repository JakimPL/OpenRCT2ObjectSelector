import type { Decision, ObjectCard } from "../../lib/types";

const NEXT: Record<"none" | Decision, Decision | null> = { none: "keep", keep: "reject", reject: null };

/** Follow themes → keep → reject → follow themes. */
export function cycle(own: Decision | null): Decision | null {
  return NEXT[own ?? "none"];
}

/** A dashed ring when the state comes from a theme, a solid one for the object's own choice. */
export function ringClass(card: Pick<ObjectCard, "state" | "origin">): string {
  if (card.state === "undecided") return "";
  return `ring-${card.origin === "own" ? "own" : "theme"}-${card.state}`;
}
