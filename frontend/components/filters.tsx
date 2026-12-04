import { type Filters, type Index, quarters, periodLabel } from "@/lib/data";
export const stateName = (s: string) =>
  s === "ALL"
    ? "National"
    : s === "MISSING"
      ? "Missing geography"
      : s === "CA"
        ? "California"
        : s;
function Select({
  label,
  value,
  onChange,
  options,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  options: { value: string; label: string }[];
}) {
  return (
    <label className="field">
      <span>{label}</span>
      <span className="select-wrap">
        <select value={value} onChange={(e) => onChange(e.target.value)}>
          {options.map((o) => (
            <option key={o.value} value={o.value}>
              {o.label}
            </option>
          ))}
        </select>
        <svg width="14" height="14" viewBox="0 0 16 16" aria-hidden="true">
          <path
            d="m4 6 4 4 4-4"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.5"
          />
        </svg>
      </span>
    </label>
  );
}
export default function FiltersForm({
  index,
  draft,
  setDraft,
  busy,
  unapplied,
  onApply,
  onReset,
}: {
  index: Index;
  draft: Filters;
  setDraft: (f: Filters) => void;
  busy: boolean;
  unapplied: boolean;
  onApply: () => void;
  onReset: () => void;
}) {
  return (
    <form
      className="filter-form"
      onSubmit={(e) => {
        e.preventDefault();
        onApply();
      }}
      aria-label="Analysis filters"
    >
      <Select
        label="Geography"
        value={draft.state}
        onChange={(state) => setDraft({ ...draft, state })}
        options={index.states.map((s) => ({ value: s, label: stateName(s) }))}
      />
      <Select
        label="Company"
        value={draft.company}
        onChange={(company) => setDraft({ ...draft, company })}
        options={[
          { value: "", label: "All companies" },
          ...index.companies.map((c) => ({ value: c, label: c })),
        ]}
      />
      <Select
        label="Issue"
        value={draft.issue}
        onChange={(issue) => setDraft({ ...draft, issue })}
        options={[
          { value: "", label: "All issues" },
          ...index.issues.map((i) => ({ value: i, label: i })),
        ]}
      />
      <fieldset className="period-fields">
        <legend className="sr-only">Comparison periods</legend>
        <Select
          label="Period A"
          value={draft.a}
          onChange={(a) => setDraft({ ...draft, a })}
          options={quarters.map((q) => ({ value: q, label: periodLabel(q) }))}
        />
        <Select
          label="Period B"
          value={draft.b}
          onChange={(b) => setDraft({ ...draft, b })}
          options={quarters.map((q) => ({ value: q, label: periodLabel(q) }))}
        />
      </fieldset>
      <div className="filter-actions">
        <button className="primary" disabled={busy} type="submit">
          Apply filters
        </button>
        <button disabled={busy} type="button" onClick={onReset}>
          Reset
        </button>
      </div>
      {unapplied && (
        <p className="pending" role="status">
          Selections have not been applied.
        </p>
      )}
    </form>
  );
}
