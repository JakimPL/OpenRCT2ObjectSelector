<script lang="ts" generics="Value extends string">
  interface Props {
    title: string;
    options: Record<Value, readonly string[]>;
    order: Value[];
    value: Value;
    onChange: (value: Value) => void;
  }

  let { title, options, order, value, onChange }: Props = $props();
  const name = $props.id();
</script>

<fieldset class="group">
  <legend>{title}</legend>
  {#each order as option (option)}
    <label class="option" class:chosen={value === option}>
      <input type="radio" {name} value={option} checked={value === option} onchange={() => onChange(option)} />
      <span>
        <span>{options[option][0]}</span>
        <span class="faint">{options[option][1]}</span>
      </span>
    </label>
  {/each}
</fieldset>

<style>
  fieldset {
    display: flex;
    flex-direction: column;
    gap: calc(2 * var(--pixel));
  }

  .option {
    display: flex;
    align-items: flex-start;
    gap: calc(4 * var(--pixel));
    padding: calc(3 * var(--pixel)) calc(4 * var(--pixel));
    cursor: pointer;
  }

  .option:hover,
  .option.chosen {
    background: var(--shade-lighter);
  }

  .option.chosen {
    box-shadow: inset 0 0 0 var(--pixel) var(--shade-mid-dark);
  }

  .option input {
    margin-top: calc(1 * var(--pixel));
  }

  .option > span {
    display: flex;
    flex-direction: column;
  }
</style>
