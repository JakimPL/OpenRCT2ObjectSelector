<script lang="ts">
  import { onMount, untrack } from "svelte";

  import { text } from "../../lib/messages";

  interface Props {
    value: string;
    label: string;
    onSave: (name: string) => void;
    onCancel: () => void;
  }

  let { value, label, onSave, onCancel }: Props = $props();
  let name = $state(untrack(() => value));
  let input: HTMLInputElement;

  onMount(() => {
    input.focus();
    input.select();
  });

  /** Saves a changed name; an empty or unchanged one simply ends editing. */
  function submit(event: SubmitEvent): void {
    event.preventDefault();
    const trimmed = name.trim();
    if (trimmed === "" || trimmed === value) onCancel();
    else onSave(trimmed);
  }

  function onKey(event: KeyboardEvent): void {
    if (event.key !== "Escape") return;
    event.preventDefault();
    event.stopPropagation();
    onCancel();
  }
</script>

<form class="name-editor" onsubmit={submit}>
  <input bind:this={input} class="field" aria-label={label} bind:value={name} onkeydown={onKey} />
  <button type="submit" class="button primary">{text.save}</button>
  <button type="button" class="button" onclick={onCancel}>{text.cancel}</button>
</form>

<style>
  .name-editor {
    display: flex;
    flex-wrap: wrap;
    gap: calc(2 * var(--pixel));
    min-width: 0;
  }

  .name-editor input {
    flex: 1 1 160px;
    min-width: 0;
  }
</style>
