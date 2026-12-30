/** Units run from 1 to 50. Returns null for anything else, such as a mistyped URL. */
export function parseUnit(value: string | string[] | undefined): number | null {
  if (typeof value !== "string" || !/^\d{1,2}$/.test(value)) return null;
  const unit = Number(value);
  return unit >= 1 && unit <= 50 ? unit : null;
}
