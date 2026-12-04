import { fmt, signed } from "@/lib/data";
type IssueRow = { issue: string; a: number; b: number; difference: number };
export default function IssueRanking({
  rows,
  total,
  onSelect,
  onCalculation,
}: {
  rows: IssueRow[];
  total: number;
  onSelect: (issue: string) => void;
  onCalculation: (issue: string) => void;
}) {
  const shown = rows.slice(0, 8);
  const maximum = Math.max(1, ...shown.map((r) => Math.abs(r.difference)));
  return (
    <>
      <div className="ranking-heading" aria-hidden="true">
        <span>Original issue category</span>
        <span>Change in complaints</span>
        <span>B − A</span>
      </div>
      <ol
        className="issue-ranking"
        aria-label="Top issues ranked by absolute complaint-count change"
      >
        {shown.map((r, i) => (
          <li key={r.issue}>
            <div className="rank-label">
              <span className="rank" aria-hidden="true">
                {i + 1}.
              </span>
              <button
                className="issue-select"
                onClick={() => onSelect(r.issue)}
                aria-label={`Filter by issue: ${r.issue}`}
              >
                {r.issue}
              </button>
            </div>
            <div className="contribution-track" aria-hidden="true">
              <span className="zero-line" />
              <span
                className={`contribution-bar ${r.difference < 0 ? "negative" : "positive"}`}
                style={{ width: `${(Math.abs(r.difference) / maximum) * 46}%` }}
              />
            </div>
            <button
              className="contribution-value"
              onClick={() => onCalculation(r.issue)}
              aria-label={`See calculation for ${r.issue}: ${signed(r.difference)} complaints`}
            >
              {signed(r.difference)}
              <span>
                {r.difference < 0
                  ? "decrease"
                  : r.difference > 0
                    ? "increase"
                    : "no change"}
              </span>
            </button>
          </li>
        ))}
      </ol>
      <p className="chart-note">
        Showing {shown.length} of {rows.length} issue categories, ranked by
        absolute change. Across all categories, differences sum to{" "}
        <strong>{signed(total)}</strong> complaints. Select an issue label to
        filter; select a value to see its calculation.
      </p>
      <details className="data-table-disclosure">
        <summary>All issue counts, shares and calculations</summary>
        <div className="table-scroll">
          <table>
            <caption>
              Every original issue category in the selected comparison
            </caption>
            <thead>
              <tr>
                <th>Issue</th>
                <th>Period A</th>
                <th>Period B</th>
                <th>Change</th>
                <th>Share A</th>
                <th>Share B</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.issue}>
                  <td>
                    <button
                      className="text-button"
                      onClick={() => onSelect(r.issue)}
                    >
                      {r.issue}
                    </button>
                  </td>
                  <td>{fmt(r.a)}</td>
                  <td>{fmt(r.b)}</td>
                  <td>
                    <button
                      className="text-button"
                      onClick={() => onCalculation(r.issue)}
                    >
                      {signed(r.difference)}
                    </button>
                  </td>
                  <td>
                    {rows.reduce((s, r) => s + r.a, 0)
                      ? `${((100 * r.a) / rows.reduce((s, r) => s + r.a, 0)).toFixed(1)}%`
                      : "Not defined"}
                  </td>
                  <td>
                    {rows.reduce((s, r) => s + r.b, 0)
                      ? `${((100 * r.b) / rows.reduce((s, r) => s + r.b, 0)).toFixed(1)}%`
                      : "Not defined"}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </>
  );
}
