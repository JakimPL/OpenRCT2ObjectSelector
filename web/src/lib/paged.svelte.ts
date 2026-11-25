import type { Page } from "./types";

export const PAGE_SIZE = 120;

export type PageLoader<Item> = (offset: number, limit: number) => Promise<Page<Item>>;

/** A growing list fetched page by page; answers to outdated requests are ignored. */
export class PagedList<Item extends { key: string }> {
  items = $state<Item[]>([]);
  total = $state(0);
  loading = $state(false);
  private request = 0;

  constructor(private readonly load: PageLoader<Item>) {}

  get complete(): boolean {
    return this.items.length >= this.total;
  }

  /** Changes one item in place, so a decision shows before the server answers. */
  patch(key: string, changes: Partial<Item>): void {
    this.items = this.items.map((item) => (item.key === key ? { ...item, ...changes } : item));
  }

  /** Loads from the start; ``keepLength`` refreshes everything already shown instead of only the first page. */
  async reload(keepLength: boolean): Promise<void> {
    const limit = keepLength ? Math.max(PAGE_SIZE, this.items.length) : PAGE_SIZE;
    const request = ++this.request;
    this.loading = true;
    try {
      const page = await this.load(0, limit);
      if (request !== this.request) return;
      this.items = page.items;
      this.total = page.total;
    } finally {
      if (request === this.request) this.loading = false;
    }
  }

  async more(): Promise<void> {
    if (this.loading || this.complete) return;
    const request = ++this.request;
    this.loading = true;
    try {
      const page = await this.load(this.items.length, PAGE_SIZE);
      if (request !== this.request) return;
      this.items = [...this.items, ...page.items];
      this.total = page.total;
    } finally {
      if (request === this.request) this.loading = false;
    }
  }
}
