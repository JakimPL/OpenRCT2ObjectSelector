import { app } from "../../lib/app.svelte";
import { text } from "../../lib/messages";
import type { CustomThemeItem, Decision, RemovalScope, ThemeCard, ThemeDecision } from "../../lib/types";
import type { MenuEntry } from "../ContextMenu.svelte";

export interface DecisionChoice {
  label: string;
  value: Decision | null;
}

/** An object's own choices; having none means it follows its themes. */
export const OBJECT_CHOICES: DecisionChoice[] = [
  { label: text.followThemes, value: null },
  { label: text.keep, value: "keep" },
  { label: text.reject, value: "reject" },
  { label: text.later, value: "undecided" },
];

/** For kinds no theme can include, having no choice simply means undecided. */
export const PLAIN_CHOICES: DecisionChoice[] = [
  { label: text.noChoice, value: null },
  { label: text.keep, value: "keep" },
  { label: text.reject, value: "reject" },
];

/** The choices for one object, with its current choice marked. */
export function decisionEntries(
  own: Decision | null,
  themeable: boolean,
  decide: (decision: Decision | null) => void,
): MenuEntry[] {
  return (themeable ? OBJECT_CHOICES : PLAIN_CHOICES).map((choice) => ({
    label: choice.label,
    checked: own === choice.value,
    run: () => decide(choice.value),
  }));
}

/** Keep and reject for a theme; choosing the current one clears it, as the theme buttons do. */
export function themeDecisionEntries(theme: ThemeCard, decide: (decision: ThemeDecision) => void): MenuEntry[] {
  return [
    { label: text.keepTheme, checked: theme.decision === "keep", run: () => decide("keep") },
    { label: text.rejectTheme, checked: theme.decision === "reject", run: () => decide("reject") },
  ];
}

/** One decision for every marked card; none is checked, as the cards may differ. */
export function markedDecisionEntries(themeable: boolean, decide: (decision: Decision | null) => void): MenuEntry[] {
  return (themeable ? OBJECT_CHOICES : PLAIN_CHOICES).map((choice) => ({
    label: choice.label,
    checked: null,
    run: () => decide(choice.value),
  }));
}

/** Adding the marked cards to the theme being built, or to a new one. */
export function markedThemeEntries(theme: CustomThemeItem | null, add: () => void, start: () => void): MenuEntry[] {
  const entries: MenuEntry[] = [null];
  if (theme !== null) entries.push({ label: text.addTo(theme.name), checked: null, run: add });
  entries.push({ label: text.newThemeWithMarked, checked: null, run: start });
  return entries;
}

/** Marking or unmarking one card from its menu. */
export function markEntries(marked: boolean, toggle: () => void): MenuEntry[] {
  return [null, { label: marked ? text.unmark : text.mark, checked: null, run: toggle }];
}

/** A divider and the way out of the library, for cards that hold objects the user added. */
export function removalEntries(key: string, removable: boolean, scope: RemovalScope): MenuEntry[] {
  if (!removable) return [];
  return [null, { label: text.removeFromLibrary, checked: null, run: () => void app.requestRemoval([key], scope) }];
}

/** The way out of the library for every marked card; cards that came with the game stay. */
export function markedRemovalEntries(keys: string[], removable: boolean, scope: RemovalScope, clear: () => void): MenuEntry[] {
  const entries: MenuEntry[] = [null];
  if (removable) entries.push({ label: text.removeFromLibrary, checked: null, run: () => void app.requestRemoval(keys, scope) });
  entries.push({ label: text.clearMarks, checked: null, run: clear });
  return entries;
}

/** Removing a theme alone, and removing it with its custom objects; a built-in theme offers only its objects. */
export function themeRemovalEntries(theme: ThemeCard): MenuEntry[] {
  const entries: MenuEntry[] = [];
  if (theme.removable) {
    entries.push({ label: text.removeTheme, checked: null, run: () => void app.requestRemoval([theme.key], "object") });
  }
  if (theme.custom_members > 0) {
    entries.push({
      label: theme.removable ? text.removeThemeWithObjects : text.removeThemeObjects,
      checked: null,
      run: () => void app.requestRemoval([theme.key], "theme_and_objects"),
    });
  }
  return entries.length > 0 ? [null, ...entries] : [];
}

/** Adding to or removing from the theme being built, and starting a new theme with the object. */
export function themeBuildingEntries(
  theme: CustomThemeItem | null,
  member: boolean,
  change: (member: boolean) => void,
  start: () => void,
): MenuEntry[] {
  const entries: MenuEntry[] = [null];
  if (theme !== null) {
    const label = member ? text.removeFrom(theme.name) : text.addTo(theme.name);
    entries.push({ label, checked: null, run: () => change(member) });
  }
  entries.push({ label: text.newThemeWith, checked: null, run: start });
  return entries;
}

/** Editing and deleting a theme of yours; deleting asks first. */
export function yourThemeEntries(edit: () => void, remove: () => void): MenuEntry[] {
  return [
    null,
    { label: text.editObjects, checked: null, run: edit },
    { label: text.deleteThemeMenu, checked: null, run: remove },
  ];
}

/** A context menu open at the pointer; ``trigger`` gets the focus back once it closes. */
export interface OpenMenu {
  label: string;
  entries: MenuEntry[];
  x: number;
  y: number;
  trigger: HTMLElement;
}

/** Opens a menu where the right click happened, in place of the browser's own menu. */
export function menuAt(event: MouseEvent, label: string, entries: MenuEntry[]): OpenMenu {
  event.preventDefault();
  return { label, entries, x: event.clientX, y: event.clientY, trigger: event.currentTarget as HTMLElement };
}
