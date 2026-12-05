/** Calls ``onVisible`` whenever the element scrolls into view; used to load the next page of a grid. */
export function visible(element: HTMLElement, onVisible: () => void): { destroy: () => void } {
  const observer = new IntersectionObserver(
    (entries) => {
      if (entries.some((entry) => entry.isIntersecting)) onVisible();
    },
    { rootMargin: "400px" },
  );
  observer.observe(element);
  return { destroy: () => observer.disconnect() };
}

/** Reports each time the element comes on screen or leaves it. */
export function onScreen(element: HTMLElement, onChange: (shown: boolean) => void): { destroy: () => void } {
  const observer = new IntersectionObserver((entries) => {
    const entry = entries.at(-1);
    if (entry !== undefined) onChange(entry.isIntersecting);
  });
  observer.observe(element);
  return { destroy: () => observer.disconnect() };
}
