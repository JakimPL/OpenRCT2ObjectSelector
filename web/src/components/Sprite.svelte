<script lang="ts">
  interface Props {
    source: string | null;
    width: number;
    height: number;
    maximumScale: number;
    label?: string;
  }

  let { source, width, height, maximumScale, label = "" }: Props = $props();
  let scale = $state(1);

  function fit(event: Event): void {
    const image = event.currentTarget as HTMLImageElement;
    const fitting = Math.min(width / image.naturalWidth, height / image.naturalHeight);
    scale = fitting >= 1 ? Math.min(maximumScale, Math.floor(fitting)) : fitting;
    image.style.width = `${Math.round(image.naturalWidth * scale)}px`;
  }
</script>

{#if source}
  <img class="sprite" src={source} alt={label} loading="lazy" onload={fit} />
{/if}
