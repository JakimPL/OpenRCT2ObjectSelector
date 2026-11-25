<script lang="ts">
  import type { Operation } from "../../lib/types";

  interface Props {
    operation: Operation;
  }

  let { operation }: Props = $props();
  const id = $props.id();
  const FILL = "var(--accent)";
  const OUTLINE = "var(--text-soft)";

  let showFirstOnly = $derived(operation === "union" || operation === "difference" || operation === "symmetric_difference");
  let showSecondOnly = $derived(operation === "union" || operation === "symmetric_difference");
  let showBoth = $derived(operation === "union" || operation === "intersection");
</script>

<svg width="40" height="26" viewBox="0 0 40 26" aria-hidden="true">
  <defs>
    <mask id="{id}-outside-second">
      <rect width="40" height="26" fill="white" />
      <circle cx="25" cy="13" r="10" fill="black" />
    </mask>
    <mask id="{id}-outside-first">
      <rect width="40" height="26" fill="white" />
      <circle cx="15" cy="13" r="10" fill="black" />
    </mask>
    <clipPath id="{id}-inside-first"><circle cx="15" cy="13" r="10" /></clipPath>
  </defs>
  {#if showFirstOnly}<circle cx="15" cy="13" r="10" fill={FILL} mask="url(#{id}-outside-second)" />{/if}
  {#if showSecondOnly}<circle cx="25" cy="13" r="10" fill={FILL} mask="url(#{id}-outside-first)" />{/if}
  {#if showBoth}<circle cx="25" cy="13" r="10" fill={FILL} clip-path="url(#{id}-inside-first)" />{/if}
  <circle cx="15" cy="13" r="10" fill="none" stroke={OUTLINE} stroke-width="1.2" />
  <circle cx="25" cy="13" r="10" fill="none" stroke={OUTLINE} stroke-width="1.2" />
</svg>
