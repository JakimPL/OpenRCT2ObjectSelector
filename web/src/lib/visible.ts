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
