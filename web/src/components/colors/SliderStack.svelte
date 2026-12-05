<script lang="ts">
  import { sliderLabels } from "../../lib/messages";
  import { HUE_LIMIT, PERCENT_LIMIT } from "../../lib/palette/model";
  import type { Adjustment, AdjustmentField } from "../../lib/types";

  interface Props {
    adjustment: Adjustment;
    /** Changes the sliders: ``live`` while one is dragged, then once more when it is let go. */
    onChange: (adjustment: Adjustment, live: boolean) => void;
  }

  let { adjustment, onChange }: Props = $props();
  const FIELDS: AdjustmentField[] = ["hue", "saturation", "lightness", "contrast", "warmth"];
  const limit = (field: AdjustmentField): number => (field === "hue" ? HUE_LIMIT : PERCENT_LIMIT);
  const shown = (value: number): string => (value > 0 ? `+${value}` : String(value));
  const uid = $props.id();
</script>

<div class="sliders">
  {#each FIELDS as field (field)}
    {@const id = `${uid}-${field}`}
    <div class="slider" class:moved={adjustment[field] !== 0}>
      <label for={id}>{sliderLabels[field]}</label>
      <input
        type="range"
        {id}
        min={-limit(field)}
        max={limit(field)}
        value={adjustment[field]}
        oninput={(event) => onChange({ ...adjustment, [field]: Number(event.currentTarget.value) }, true)}
        onchange={(event) => onChange({ ...adjustment, [field]: Number(event.currentTarget.value) }, false)}
        ondblclick={() => onChange({ ...adjustment, [field]: 0 }, false)}
      />
      <output for={id}>{shown(adjustment[field])}</output>
    </div>
  {/each}
</div>

<style>
  .sliders {
    display: flex;
    flex-direction: column;
    gap: calc(4 * var(--pixel));
  }

  .slider {
    display: grid;
    grid-template-columns: calc(52 * var(--pixel)) minmax(0, 1fr) calc(20 * var(--pixel));
    align-items: center;
    gap: calc(4 * var(--pixel));
  }

  .slider.moved label {
    color: var(--shade-bright);
    text-shadow: var(--text-outline);
  }

  output {
    font-family: var(--font-detail);
    font-variant-numeric: tabular-nums;
    text-align: right;
  }

  input[type="range"] {
    width: 100%;
    accent-color: var(--shade-dark);
  }
</style>
