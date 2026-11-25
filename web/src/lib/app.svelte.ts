import { api, ApiError } from "./api";
import { text } from "./messages";
import type { Selection, Summary } from "./types";

export type View = "themes" | "objects";

class AppState {
  selections = $state<Selection[]>([]);
  selection = $state<number | null>(null);
  view = $state<View>(location.hash === "#objects" ? "objects" : "themes");
  summary = $state<Summary | null>(null);
  error = $state<string | null>(null);
  revision = $state(0);
  exportOpen = $state(false);

  async start(): Promise<void> {
    await this.guard(async () => {
      this.selections = await api.selections();
      this.selection = this.selections[0]?.identifier ?? null;
      await this.refreshSummary();
    });
  }

  async refreshSummary(): Promise<void> {
    if (this.selection === null) return;
    this.summary = await api.summary(this.selection);
  }

  show(view: View): void {
    this.view = view;
    history.replaceState(null, "", `#${view}`);
  }

  changed(): void {
    this.revision += 1;
    void this.guard(() => this.refreshSummary());
  }

  async choose(selection: number): Promise<void> {
    this.selection = selection;
    this.changed();
  }

  async createSelection(name: string): Promise<void> {
    await this.guard(async () => {
      const created = await api.createSelection(name);
      this.selections = await api.selections();
      await this.choose(created.identifier);
    });
  }

  async renameSelection(name: string): Promise<void> {
    const selection = this.selection;
    if (selection === null) return;
    await this.guard(async () => {
      await api.renameSelection(selection, name);
      this.selections = await api.selections();
    });
  }

  async guard(action: () => Promise<void>): Promise<void> {
    try {
      this.error = null;
      await action();
    } catch (error) {
      this.error = error instanceof ApiError || error instanceof Error ? error.message : text.errorPrefix;
    }
  }
}

export const app = new AppState();
