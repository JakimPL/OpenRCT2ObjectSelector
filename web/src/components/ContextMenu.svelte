<script lang="ts" module>
  export interface MenuChoice {
    label: string;
    checked: boolean | null;
    run: () => void;
  }

  /** A choice, or ``null`` for a dividing line between groups of choices. */
  export type MenuEntry = MenuChoice | null;
</script>

<script lang="ts">
  import { onMount } from "svelte";

  interface Props {
    x: number;
    y: number;
    label: string;
    entries: MenuEntry[];
    onClose: () => void;
  }

  let { x, y, label, entries, onClose }: Props = $props();
  let menu: HTMLDivElement;
  let left = $state(0);
  let top = $state(0);

  /** Opens at the pointer, moved inward when it would stick out past the window's edge. */
  onMount(() => {
    const box = menu.getBoundingClientRect();
    left = Math.max(0, Math.min(x, window.innerWidth - box.width));
    top = Math.max(0, Math.min(y, window.innerHeight - box.height));
    items()[0]?.focus();
  });

  function items(): HTMLButtonElement[] {
    return Array.from(menu.querySelectorAll<HTMLButtonElement>("button"));
  }

  function choose(choice: MenuChoice): void {
    onClose();
    choice.run();
  }

  function onKey(event: KeyboardEvent): void {
    const buttons = items();
    const current = buttons.indexOf(document.activeElement as HTMLButtonElement);
    const step = event.key === "ArrowDown" ? 1 : event.key === "ArrowUp" ? -1 : 0;
    if (event.key === "Escape" || event.key === "Tab") {
      event.preventDefault();
      event.stopPropagation();
      onClose();
    } else if (step !== 0) {
      event.preventDefault();
      buttons[(current + step + buttons.length) % buttons.length]?.focus();
    }
  }

  function onPointer(event: PointerEvent): void {
    if (!menu.contains(event.target as Node)) onClose();
  }
</script>

<svelte:window onpointerdown={onPointer} onblur={onClose} onresize={onClose} onwheel={onClose} />

<div bind:this={menu} class="menu scheme-grey raised" role="menu" aria-label={label} tabindex="-1" style:left="{left}px" style:top="{top}px" onkeydown={onKey} oncontextmenu={(event) => event.preventDefault()}>
  {#each entries as entry, index (index)}
    {#if entry === null}
      <hr />
    {:else if entry.checked === null}
      <button type="button" role="menuitem" onclick={() => choose(entry)}>{entry.label}</button>
    {:else}
      <button type="button" role="menuitemradio" aria-checked={entry.checked} class:checked={entry.checked} onclick={() => choose(entry)}>{entry.label}</button>
    {/if}
  {/each}
</div>

<style>
  .menu {
    position: fixed;
    z-index: 30;
    display: flex;
    flex-direction: column;
    min-width: 180px;
    padding: calc(2 * var(--pixel));
    box-shadow:
      var(--bevel-raised),
      calc(2 * var(--pixel)) calc(2 * var(--pixel)) 0 var(--backdrop);
  }

  button {
    display: flex;
    align-items: center;
    gap: calc(3 * var(--pixel));
    padding: calc(2 * var(--pixel)) calc(5 * var(--pixel)) calc(2 * var(--pixel)) calc(9 * var(--pixel));
    border: 0;
    background: none;
    color: inherit;
    font: inherit;
    text-align: left;
    cursor: pointer;
  }

  button:hover,
  button:focus-visible {
    outline: none;
    background: var(--shade-lighter);
  }

  .checked {
    position: relative;
  }

  .checked::before {
    content: "";
    position: absolute;
    left: calc(3 * var(--pixel));
    width: calc(3 * var(--pixel));
    height: calc(3 * var(--pixel));
    background: var(--ink);
  }

  hr {
    width: 100%;
    margin: calc(2 * var(--pixel)) 0;
    border: 0;
    border-top: var(--pixel) solid var(--shade-mid-dark);
    border-bottom: var(--pixel) solid var(--shade-lighter);
  }
</style>
