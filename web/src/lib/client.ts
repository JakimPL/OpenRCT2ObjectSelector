export const CLIENT_HEADER = "X-Editor-Client";

/** Names this open page in every request, so live updates can tell its own changes from someone else's. */
export const CLIENT_ID = randomIdentifier();

/** ``crypto.randomUUID`` exists only on secure pages; a network address over plain HTTP still has this. */
function randomIdentifier(): string {
  const bytes = crypto.getRandomValues(new Uint8Array(16));
  return Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
}
