import { recall, remember } from "./storage";

/** Whether a theme someone starts is kept at once in the selection they work on. */
export type NewThemes = "undecided" | "keep";

/** Choices each person makes for their own browser; other people on the same server keep theirs. */
export interface Options {
  /** A notice with an Undo button after each decision. Z undoes the last decision either way. */
  undoNotices: boolean;
  /** A line in the status bar when someone else changes the open selection. */
  othersChanges: boolean;
  /** How a new theme of yours starts in the open selection. */
  newThemes: NewThemes;
}

export const DEFAULT_OPTIONS: Options = { undoNotices: true, othersChanges: true, newThemes: "undecided" };

const STORAGE_NAME = "options";

class OptionsState {
  current = $state<Options>(recall(STORAGE_NAME, DEFAULT_OPTIONS));

  set<Name extends keyof Options>(name: Name, value: Options[Name]): void {
    this.current = { ...this.current, [name]: value };
    remember(STORAGE_NAME, this.current);
  }
}

export const options = new OptionsState();
