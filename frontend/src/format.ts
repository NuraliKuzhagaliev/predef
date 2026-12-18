export const int = (n: number | null | undefined) => (n == null ? "–" : n.toLocaleString("en-US"));
export const pct = (n: number | null | undefined, d = 1) => (n == null ? "–" : `${(n * 100).toFixed(d)}%`);
export const num = (n: number | null | undefined, d = 4) => (n == null ? "–" : n.toFixed(d));
export const when = (iso: string | null | undefined) =>
  iso ? new Date(iso).toLocaleString("en-GB", { dateStyle: "medium", timeStyle: "medium" }) : "–";
