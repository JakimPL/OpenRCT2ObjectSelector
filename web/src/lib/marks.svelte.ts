/** Anything a grid shows as a card with a key. */
interface Keyed {
  key: string;
}

/**
 * The cards marked in one view, for an action on all of them at once.
 *
 * Each scope (a kind of object, or the whole Themes view) keeps its own marks, so switching to another kind of object
 * and back finds them again. Marks on cards the filters hide wait: they count as out of view and nothing acts on
 * them until the cards show again. Shift+click marks a run from the anchor, the card marked or unmarked last.
 */
export class Marks {
  keys = $state<ReadonlySet<string>>(new Set());
  anchor = $state<string | null>(null);
  private scope: string;
  private readonly kept = new Map<string, ReadonlySet<string>>();

  constructor(scope: string) {
    this.scope = scope;
  }

  /** Puts away the marks of the scope shown so far and brings back the ones of ``scope``. */
  switchTo(scope: string): void {
    if (scope === this.scope) return;
    this.kept.set(this.scope, this.keys);
    this.scope = scope;
    this.keys = this.kept.get(scope) ?? new Set();
    this.anchor = null;
  }

  has(key: string): boolean {
    return this.keys.has(key);
  }

  /** The marked cards among ``items``, the cards loaded that match the filters. */
  shown<Card extends Keyed>(items: readonly Card[]): Card[] {
    return items.filter((item) => this.keys.has(item.key));
  }

  /** How many marks wait on cards that ``items`` leaves out. */
  waiting(items: readonly Keyed[]): number {
    return this.keys.size - this.shown(items).length;
  }

  toggle(key: string): void {
    const next = new Set(this.keys);
    if (!next.delete(key)) next.add(key);
    this.keys = next;
    this.anchor = key;
  }

  /** Shift+click: marks every card from the anchor to ``index``, or toggles that card when there is no anchor. */
  markRun(items: readonly Keyed[], index: number): void {
    const target = items[index];
    if (target === undefined) return;
    const run = this.run(items, index);
    if (run === null) this.toggle(target.key);
    else {
      this.add(run.map((item) => item.key));
      this.anchor = target.key;
    }
  }

  /** The cards a Shift+click on ``index`` would mark, for the preview while Shift is held. */
  wouldMark(items: readonly Keyed[], index: number): ReadonlySet<string> {
    const target = items[index];
    if (target === undefined) return new Set();
    const run = this.run(items, index) ?? (this.keys.has(target.key) ? [] : [target]);
    return new Set(run.filter((item) => !this.keys.has(item.key)).map((item) => item.key));
  }

  add(keys: readonly string[]): void {
    this.keys = new Set([...this.keys, ...keys]);
  }

  /** Mark all shown: marks every card of ``items``, or unmarks them all when every one is marked already. */
  toggleAll(items: readonly Keyed[]): void {
    const keys = items.map((item) => item.key);
    if (keys.length > 0 && keys.every((key) => this.keys.has(key))) this.drop(keys);
    else this.add(keys);
  }

  /** Clears every mark of this scope, waiting ones included. */
  clear(): void {
    this.keys = new Set();
    this.anchor = null;
  }

  /** Forgets marks on cards that stopped existing, such as objects taken out of the library. */
  drop(keys: Iterable<string>): void {
    const next = new Set(this.keys);
    for (const key of keys) next.delete(key);
    if (next.size !== this.keys.size) this.keys = next;
  }

  /** The cards from the anchor to ``index``, or ``null`` when the anchor is not among ``items``. */
  private run<Card extends Keyed>(items: readonly Card[], index: number): Card[] | null {
    const start = this.anchor === null ? -1 : items.findIndex((item) => item.key === this.anchor);
    if (start < 0) return null;
    return items.slice(Math.min(start, index), Math.max(start, index) + 1);
  }
}
