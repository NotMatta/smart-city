import { api } from "../api";
import { ErrorBox, Panel, StatCard, formatNumber } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import type { Overview, Sensor } from "../types";

export default function OverviewPage() {
  const overview = useAsync<Overview>(() => api.overview(), []);
  const sensors = useAsync<Sensor[]>(async () => (await api.sensors()).items, []);

  return (
    <div className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Smart city / environmental sensors</p>
          <h1>City overview</h1>
        </div>
      </header>

      {overview.error && <ErrorBox message={overview.error} />}
      <div className="stats-grid">
        <StatCard label="Total sensors" value={formatNumber(overview.data?.total_sensors)} />
        <StatCard label="Active sensors" value={formatNumber(overview.data?.active_sensors)} note={`Within ${overview.data?.active_within_minutes ?? 60} min`} />
        <StatCard label="Inactive sensors" value={formatNumber(overview.data?.inactive_sensors)} />
        <StatCard label="Measurements collected" value={formatNumber(overview.data?.total_measurements)} note="Cleaned records inserted" />
        <StatCard label="Average temperature" value={formatNumber(overview.data?.average_temperature, " °C")} />
        <StatCard label="Average humidity" value={formatNumber(overview.data?.average_humidity, " %")} />
        <StatCard label="Average air quality" value={formatNumber(overview.data?.average_air_quality)} note="Lower is better in this demo scale" />
        <StatCard label="Raw records" value={formatNumber(overview.data?.total_raw_measurements)} note="Before cleaning" />
      </div>

      <div className="two-col">
        <Panel title="Sensor distribution by neighborhood">
          <div className="table-wrap scroll">
            <table>
              <thead><tr><th>Neighborhood</th><th>Sensors</th></tr></thead>
              <tbody>
                {(overview.data?.sensor_distribution ?? []).map((row) => (
                  <tr key={row.neighborhood}>
                    <td>{row.neighborhood}</td>
                    <td>{row.count}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>

        <Panel title="Registered sensors" right={<span className="muted">From sensor registry</span>}>
          {sensors.error && <ErrorBox message={sensors.error} />}
          <div className="table-wrap scroll">
            <table>
              <thead><tr><th>Sensor</th><th>Neighborhood</th><th>Status</th></tr></thead>
              <tbody>
                {(sensors.data ?? []).map((s) => (
                  <tr key={s.sensor_id}>
                    <td>{s.sensor_id}</td>
                    <td>{s.neighborhood}</td>
                    <td><span className={`pill ${s.status === "active" ? "ok" : "muted-pill"}`}>{s.status}</span></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Panel>
      </div>
    </div>
  );
}
