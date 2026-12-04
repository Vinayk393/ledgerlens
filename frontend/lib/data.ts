export type Filters = {
  state: string;
  company: string;
  issue: string;
  a: string;
  b: string;
};
export type Example = {
  complaint_id: string;
  date_received: string;
  state: string | null;
  company: string;
  issue: string;
  sub_issue: string | null;
  company_response: string | null;
  timely: string | null;
  source_url: string;
};
export type Shard = {
  snapshot_id: string;
  state: string;
  rows: number[][];
  examples: Example[];
  population_count: number;
};
export type Index = {
  snapshot: {
    snapshot_id: string;
    row_count: number;
    missing_state: number;
    narrative_status: string;
    date_start: string;
    date_end_exclusive: string;
  };
  companies: string[];
  issues: string[];
  months: string[];
  states: string[];
  shards: Record<string, { bytes: number; gzip_bytes: number; sha256: string }>;
  evidence_selection: string;
  default_filters: Filters;
};
export const quarters = [
  "2024-Q1",
  "2024-Q2",
  "2024-Q3",
  "2024-Q4",
  "2025-Q1",
  "2025-Q2",
  "2025-Q3",
  "2025-Q4",
];
export const defaults: Filters = {
  state: "CA",
  company: "",
  issue: "",
  a: "2025-Q2",
  b: "2025-Q3",
};
export function quarter(month: string) {
  return `${month.slice(0, 4)}-Q${Math.floor((Number(month.slice(5)) - 1) / 3) + 1}`;
}
export function periodLabel(p: string) {
  return p.replace("-", " ");
}
export function dateRange(p: string) {
  const [y, q] = p.split("-Q").map(Number);
  return {
    start: `${y}-${String((q - 1) * 3 + 1).padStart(2, "0")}-01`,
    end:
      q === 4
        ? `${y + 1}-01-01`
        : `${y}-${String(q * 3 + 1).padStart(2, "0")}-01`,
  };
}
export function fromURL(index: Index): Filters {
  const p = new URLSearchParams(window.location.search);
  const f = { ...defaults };
  for (const k of Object.keys(f) as (keyof Filters)[])
    if (p.has(k)) f[k] = p.get(k)!;
  if (!index.states.includes(f.state)) f.state = "CA";
  if (f.company && !index.companies.includes(f.company)) f.company = "";
  if (f.issue && !index.issues.includes(f.issue)) f.issue = "";
  if (!quarters.includes(f.a) || !quarters.includes(f.b) || f.a === f.b) {
    f.a = defaults.a;
    f.b = defaults.b;
  }
  return f;
}
export function query(f: Filters) {
  return new URLSearchParams(f).toString();
}
export function analyze(index: Index, shard: Shard, f: Filters) {
  const selected = shard.rows.filter(
    (r) =>
      (!f.company || index.companies[r[1]] === f.company) &&
      (!f.issue || index.issues[r[2]] === f.issue),
  );
  const monthly = index.months.map((m, i) => ({
    month: m,
    count: selected.filter((r) => r[0] === i).reduce((n, r) => n + r[3], 0),
  }));
  const rows = index.issues
    .map((issue, i) => {
      const cells = selected.filter((r) => r[2] === i);
      const a = cells
        .filter((r) => quarter(index.months[r[0]]) === f.a)
        .reduce((n, r) => n + r[3], 0);
      const b = cells
        .filter((r) => quarter(index.months[r[0]]) === f.b)
        .reduce((n, r) => n + r[3], 0);
      return { issue, a, b, difference: b - a };
    })
    .filter((r) => r.a || r.b)
    .sort(
      (x, y) =>
        Math.abs(y.difference) - Math.abs(x.difference) ||
        x.issue.localeCompare(y.issue),
    );
  const a = rows.reduce((s, r) => s + r.a, 0),
    b = rows.reduce((s, r) => s + r.b, 0);
  const examples = shard.examples.filter(
    (r) =>
      (!f.company || r.company === f.company) &&
      (!f.issue || r.issue === f.issue) &&
      [f.a, f.b].includes(quarter(r.date_received.slice(0, 7))),
  );
  return {
    a,
    b,
    difference: b - a,
    percentage: a ? (100 * (b - a)) / a : null,
    monthly,
    rows,
    examples,
    selected,
  };
}
export function download(name: string, text: string, type = "text/csv") {
  const u = URL.createObjectURL(new Blob([text], { type }));
  const a = document.createElement("a");
  a.href = u;
  a.download = name;
  a.click();
  setTimeout(() => URL.revokeObjectURL(u), 1000);
}
export const fmt = (n: number) => new Intl.NumberFormat("en-US").format(n);
export const signed = (n: number) => `${n > 0 ? "+" : ""}${fmt(n)}`;
