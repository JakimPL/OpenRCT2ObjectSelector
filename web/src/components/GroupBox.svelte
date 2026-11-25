<script lang="ts">
  import type { Snippet } from "svelte";

  interface Props {
    title: string;
    children: Snippet;
  }

  let { title, children }: Props = $props();
</script>

<fieldset class="group">
  <legend>{title}</legend>
  {@render children()}
</fieldset>

<style>
  fieldset {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }
</style>
