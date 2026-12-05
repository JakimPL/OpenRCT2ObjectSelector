const FRAME_DURATION = 160;

/**
 * One clock for every animated water patch, so all of them ripple in step.
 *
 * It runs only while some patch on screen watches it.
 */
class WaterTicker {
  frame = $state(0);
  private watchers = 0;
  private timer: ReturnType<typeof setInterval> | undefined;

  /** Starts watching; the returned function stops, and the last one to stop halts the clock. */
  watch(): () => void {
    this.watchers += 1;
    if (this.watchers === 1) this.timer = setInterval(() => (this.frame += 1), FRAME_DURATION);
    return () => {
      this.watchers -= 1;
      if (this.watchers === 0) clearInterval(this.timer);
    };
  }
}

export const ticker = new WaterTicker();
