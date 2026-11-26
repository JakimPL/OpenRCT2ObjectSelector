import type { Action } from "svelte/action";

/**
 * Keeps a scrolling container's position while its view is hidden, and puts it back once the view shows again.
 *
 * The position is recorded only while the view is visible, since browsers may report zero for a hidden container.
 */
export const keepScroll: Action<HTMLElement, boolean> = (node, active) => {
  let shown = active;
  let saved = node.scrollTop;
  const record = (): void => {
    if (shown) saved = node.scrollTop;
  };
  node.addEventListener("scroll", record, { passive: true });
  return {
    update(next: boolean): void {
      if (next && !shown) requestAnimationFrame(() => (node.scrollTop = saved));
      shown = next;
    },
    destroy(): void {
      node.removeEventListener("scroll", record);
    },
  };
};
