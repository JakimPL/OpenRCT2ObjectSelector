<script lang="ts">
  type Name = "check" | "cross" | "search" | "warning" | "download" | "close" | "files" | "logo" | "dot";

  interface Props {
    name: Name;
    size?: number;
  }

  let { name, size = 14 }: Props = $props();
</script>

<svg width={size} height={size} viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" aria-hidden="true">
  {#if name === "check"}
    <path d="m3 8.5 3.2 3.2L13 4.5" />
  {:else if name === "cross"}
    <path d="m4 4 8 8M12 4l-8 8" />
  {:else if name === "search"}
    <circle cx="7" cy="7" r="4.5" /><path d="m10.5 10.5 3 3" />
  {:else if name === "warning"}
    <path d="M8 2 15 14H1z" /><path d="M8 6.5v3.5M8 12v.1" />
  {:else if name === "download"}
    <path d="M8 2v8M4.5 6.5 8 10l3.5-3.5M3 13.5h10" />
  {:else if name === "close"}
    <path d="m4 4 8 8M12 4l-8 8" />
  {:else if name === "files"}
    <rect x="2" y="4" width="9" height="10" rx="1.5" /><path d="M5 4V2h9v10h-3" />
  {:else if name === "logo"}
    <path d="M8 1.5 14.5 5v6L8 14.5 1.5 11V5z" /><path d="M1.5 5 8 8.5 14.5 5M8 8.5v6" />
  {:else if name === "dot"}
    <circle cx="8" cy="8" r="4" />
  {/if}
</svg>
