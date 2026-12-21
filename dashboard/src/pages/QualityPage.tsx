import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { api } from "../api";
import { ErrorBox, Panel, StatCard, formatNumber } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import type { CleaningRun, Overview } from "../types";

export default function QualityPage() {
  const quality = useAsync<CleaningRun[]>(async () => (await api.qualityRuns(20)).items, []);
  const overview = useAsync<Overview>(() => api.overview(), []);
  const latestRun = (quality.data ?? [])[0];
  const qualityBars = latestRun
    ? [
        { name: "Raw", value: latestRun.raw_count },
        { name: "Cleaned", value: latestRun.cleaned_count },
        { name: "Inserted", value: latestRun.inserted_count },
        { name: "Duplicates", value: latestRun.duplicate_count },
        { name: "Missing", value: latestRun.missing_count },
        { name: "Invalid", value: latestRun.invalid_count },
        { name: "Anomalies", value: latestRun.anomaly_count },
      ]
    : [];

  return (
    <div className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Smart city / environmental sensors</p>
          <h1>Data quality & sensor health</h1>
        </div>
      </header>

      {quality.error && <ErrorBox message={quality.error} />}
      {overview.error && <ErrorBox message={overview.error} />}

      <div className="stats-grid">
        <StatCard label="Raw records" value={formatNumber(latestRun?.raw_count)} />
        <StatCard label="Cleaned records" value={formatNumber(latestRun?.cleaned_count)} />
        <StatCard label="Inserted records" value={formatNumber(latestRun?.inserted_count)} />
        <StatCard label="Duplicate records" value={formatNumber(latestRun?.duplicate_count)} />
        <StatCard label="Missing values" value={formatNumber(latestRun?.missing_count)} />
        <StatCard label="Invalid measurements" value={formatNumber(latestRun?.invalid_count)} />
        <StatCard label="Anomalies" value={formatNumber(latestRun?.anomaly_count)} />
        <StatCard label="Inactive sensors" value={formatNumber(overview.data?.inactive_sensors)} note="Based on latest activity" />
      </div>

      <div className="two-col">
        <Panel title="Before vs after cleaning" right={<span className="muted">Latest run</span>}>
          <div className="chart-wrap">
            <ResponsiveContainer width="100%" height={320}>
              <BarChart data={qualityBars}>
                <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
                <XAxis dataKey="name" />
                <YAxis allowDecimals={false} />
                <Tooltip />
                <Bar dataKey="value" fill="#1f6f78" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </Panel>

        <Panel title="Cleaning runs">
          <div className="table-wrap scroll">
            <table>
              <thead><tr><th>Started</th><th>Source</th><th>Raw</th><th>Cleaned</th><th>Dupes</th><th>Invalid</th></tr></thead>
              <tbody>
                {(quality.data ?? []).map((r) => (
                  <tr key={r.run_id}>
                    <td>{r.started_at ? new Date(r.started_at).toLocaleString() : "—"}</td>
                    <td className="truncate" title={r.source ?? ""}>{r.source ?? "—"}</td>
                    <td>{r.raw_count}</td>
                    <td>{r.cleaned_count}</td>
                    <td>{r.duplicate_count}</td>
                    <td>{r.invalid_count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            {!quality.loading && (quality.data ?? []).length === 0 && <div className="empty">No cleaning runs yet. Run the pipeline loader.</div>}
          </div>
        </Panel>
      </div>
    </div>
  );
}
