<script lang="ts">
  import { colorsText } from "../../lib/messages";
  import { hex, parseHex } from "../../lib/palette/model";
  import type { Color } from "../../lib/types";

  interface Props {
    colors: Color[];
    /** The position each swatch stands for, such as a shade within its ramp or a game palette index. */
    positions: number[];
    pinned: ReadonlySet<number>;
    /** Sets a shade: ``live`` while the color picker is open, then once more when it closes. */
    onPick: (position: number, color: Color, live: boolean) => void;
  }

  let { colors, positions, pinned, onPick }: Props = $props();
</script>

<div class="strip">
  {#each colors as color, place (place)}
    {@const position = positions[place] ?? place}
    {@const title = pinned.has(position) ? colorsText.shadeSet(place + 1) : colorsText.shade(place + 1)}
    <label class="shade" class:pinned={pinned.has(position)} style:background={hex(color)} {title}>
      <input
        type="color"
        value={hex(color)}
        aria-label={title}
        oninput={(event) => onPick(position, parseHex(event.currentTarget.value), true)}
        onchange={(event) => onPick(position, parseHex(event.currentTarget.value), false)}
      />
    </label>
  {/each}
</div>

<style>
  .strip {
    display: flex;
    gap: var(--pixel);
  }

  .shade {
    position: relative;
    flex: 1;
    height: calc(14 * var(--pixel));
    cursor: pointer;
    box-shadow:
      inset var(--pixel) var(--pixel) 0 rgb(255 255 255 / 0.35),
      inset calc(-1 * var(--pixel)) calc(-1 * var(--pixel)) 0 rgb(0 0 0 / 0.35);
  }

  .shade:hover {
    outline: var(--pixel) solid var(--ink);
  }

  .shade:focus-within {
    outline: var(--pixel) dotted var(--attention);
  }

  .shade.pinned::after {
    content: "";
    position: absolute;
    top: calc(2 * var(--pixel));
    right: calc(2 * var(--pixel));
    width: calc(4 * var(--pixel));
    height: calc(4 * var(--pixel));
    background: var(--attention);
    box-shadow: 0 0 0 var(--pixel) var(--ink);
  }

  input {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    opacity: 0;
    cursor: pointer;
  }
</style>
