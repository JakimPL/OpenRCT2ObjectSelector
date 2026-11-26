const STORAGE_PREFIX = "objectselector.";

/** Reads a value this browser remembered; browsers that block storage simply start from the default. */
export function recall<Value extends object>(name: string, fallback: Value): Value {
  try {
    const stored = localStorage.getItem(STORAGE_PREFIX + name);
    return stored === null ? fallback : { ...fallback, ...(JSON.parse(stored) as Value) };
  } catch {
    return fallback;
  }
}

export function remember(name: string, value: unknown): void {
  try {
    localStorage.setItem(STORAGE_PREFIX + name, JSON.stringify(value));
  } catch {
    // Storage can be full or disabled; the editor then starts from the defaults on reload.
  }
}
