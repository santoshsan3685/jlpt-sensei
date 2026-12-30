const KEY = "jlpt-sensei-device";
let current: string | null = null;

/** Random UUID v4. crypto.randomUUID only exists on HTTPS and localhost, so build it by hand. */
export function newId(): string {
  const b = crypto.getRandomValues(new Uint8Array(16));
  b[6] = (b[6] & 0x0f) | 0x40;
  b[8] = (b[8] & 0x3f) | 0x80;
  const hex = Array.from(b, (x) => x.toString(16).padStart(2, "0")).join("");
  return hex.replace(/^(.{8})(.{4})(.{4})(.{4})(.{12})$/, "$1-$2-$3-$4-$5");
}

/** Anonymous ID that links this browser's answers together until accounts exist. */
export function deviceId(): string {
  if (current) return current;
  try {
    current = localStorage.getItem(KEY);
    if (!current) {
      current = newId();
      localStorage.setItem(KEY, current);
    }
  } catch {
    current ??= newId(); // storage blocked: progress lasts until the page is closed
  }
  return current;
}
