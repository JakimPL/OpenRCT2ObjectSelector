import type { ChangeMessage, HeartbeatMessage, LiveMessage } from "./types";

const LIVE_PATH = "/api/live";
const HEARTBEAT_SECONDS = 5;
const SILENCE_LIMIT = 2.5 * HEARTBEAT_SECONDS * 1000;
const RETRY_DELAYS = [500, 1000, 2000, 4000, 8000];
const UNKNOWN_REVISION = -1;

export interface LiveHandlers {
  /** A change saved by any page, this one included; changes arrive in the order the server saved them. */
  onChange: (change: ChangeMessage) => void;
  /** Some changes went by unheard, or the server restarted: everything shown may be out of date. */
  onMissed: () => void;
}

/**
 * Listens to the server for saved changes over a WebSocket and keeps the line open.
 *
 * The server sends a heartbeat every few seconds. A page that hears nothing for two and a half heartbeats
 * treats the line as lost and reconnects, waiting a little longer after each failed try.
 */
export class LiveConnection {
  connected = $state(true);
  private socket: WebSocket | null = null;
  private revision = UNKNOWN_REVISION;
  private instance: string | null = null;
  private attempts = 0;
  private watchdog: ReturnType<typeof setTimeout> | undefined;
  private retry: ReturnType<typeof setTimeout> | undefined;

  constructor(private readonly handlers: LiveHandlers) {}

  start(): void {
    if (this.socket === null) this.connect();
  }

  private connect(): void {
    const scheme = location.protocol === "https:" ? "wss:" : "ws:";
    const socket = new WebSocket(`${scheme}//${location.host}${LIVE_PATH}`);
    this.socket = socket;
    socket.onmessage = (event: MessageEvent<string>) => this.receive(JSON.parse(event.data) as LiveMessage);
    socket.onclose = () => this.lose(socket);
    this.watch(socket);
  }

  private receive(message: LiveMessage): void {
    if (this.socket !== null) this.watch(this.socket);
    this.attempts = 0;
    this.connected = true;
    if (message.type === "heartbeat") this.heartbeat(message);
    else this.change(message);
  }

  private heartbeat(message: HeartbeatMessage): void {
    const restarted = this.instance !== null && this.instance !== message.instance;
    const missed = this.revision !== UNKNOWN_REVISION && message.revision > this.revision;
    this.instance = message.instance;
    if (restarted || this.revision === UNKNOWN_REVISION || missed) this.revision = message.revision;
    if (restarted || missed) this.handlers.onMissed();
  }

  private change(message: ChangeMessage): void {
    const gap = this.revision !== UNKNOWN_REVISION && message.revision > this.revision + 1;
    this.revision = Math.max(this.revision, message.revision);
    if (gap) this.handlers.onMissed();
    else this.handlers.onChange(message);
  }

  /** Restarts the silence timer; when it runs out, the line counts as lost even if the browser hasn't noticed. */
  private watch(socket: WebSocket): void {
    clearTimeout(this.watchdog);
    this.watchdog = setTimeout(() => this.lose(socket), SILENCE_LIMIT);
  }

  private lose(socket: WebSocket): void {
    if (socket !== this.socket) return;
    clearTimeout(this.watchdog);
    socket.onmessage = null;
    socket.onclose = null;
    socket.close();
    this.socket = null;
    this.connected = false;
    const delay = RETRY_DELAYS[Math.min(this.attempts, RETRY_DELAYS.length - 1)];
    this.attempts += 1;
    clearTimeout(this.retry);
    this.retry = setTimeout(() => this.connect(), delay);
  }
}
