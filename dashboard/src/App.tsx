import { useEffect, useMemo, useState, type ReactNode } from "react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { api } from "./api";
import type { CleaningRun, ClusterStatus, NeighborhoodAnalytics, Overview, Reading } from "./types";
import "./App.css";

type Page = "overview" | "monitoring" | "geo" | "quality" | "cluster";

const NEIGHBORHOODS = ["Centre Ville", "La Marsa", "Ariana", "Carthage", "El Manar"];
const today = new Date().toISOString().slice(0, 10);

function formatNumber(value: number | null | undefined, suffix = "") {
  if (value === null || value === undefined) return "—";
  return `${value}${suffix}`;
}

function shortTime(ts: string) {
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return ts.slice(11, 16) || ts;
  return d.toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" });
}

function useAsync<T>(fn: () => Promise<T>, deps: unknown[]) {
  const [data, setData] = useState<T | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  useEffect(() => {
    let alive = true;
    setLoading(true);
    setError(null);
    fn()
      .then((v) => alive && setData(v))
      .catch((e: unknown) => alive && setError(e instanceof Error ? e.message : String(e)))
      .finally(() => alive && setLoading(false));
    return () => {
      alive = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps);
  return { data, error, loading, setData, setError, setLoading };
}

function StatCard({ label, value, note }: { label: string; value: string; note?: string }) {
  return (
    <div className="stat-card">
      <div className="stat-label">{label}</div>
      <div className="stat-value">{value}</div>
      {note ? <div className="stat-note">{note}</div> : null}
    </div>
  );
}

function Panel({ title, children, right }: { title: string; children: ReactNode; right?: ReactNode }) {
  return (
    <section className="panel">
      <div className="panel-head">
        <h2>{title}</h2>
        {right}
      </div>
      {children}
    </section>
  );
}

export default function App() {
  const [page, setPage] = useState<Page>("overview");
  const [day, setDay] = useState(today);
  const [neighborhood, setNeighborhood] = useState<string>(NEIGHBORHOODS[0]);
  const [sensorId, setSensorId] = useState<string>("");

  const sensorsState = useAsync(async () => (await api.sensors()).items, []);
  const sensors = sensorsState.data ?? [];

  const sensorsForNeighborhood = useMemo(
    () => sensors.filter((s) => s.neighborhood === neighborhood),
    [sensors, neighborhood],
  );

  useEffect(() => {
    if (sensorId && !sensorsForNeighborhood.some((s) => s.sensor_id === sensorId)) {
      setSensorId("");
    }
  }, [sensorId, sensorsForNeighborhood]);

  const overview = useAsync<Overview>(() => api.overview(), [page === "overview" || page === "quality"]);
  const readings = useAsync<Reading[]>(
    async () => (await api.readings({ neighborhood, day, sensor_id: sensorId || undefined })).items,
    [page === "monitoring", neighborhood, day, sensorId],
  );
  const analytics = useAsync<NeighborhoodAnalytics[]>(
    async () => (await api.neighborhoodAnalytics(day)).items,
    [page === "geo", day],
  );
  const quality = useAsync<CleaningRun[]>(async () => (await api.qualityRuns(20)).items, [page === "quality"]);
  const cluster = useAsync<ClusterStatus>(() => api.clusterStatus(), [page === "cluster"]);

  const chartData = useMemo(
    () =>
      (readings.data ?? []).map((r) => ({
        ...r,
        time: shortTime(r.timestamp),
      })),
    [readings.data],
  );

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

  const maxAq = (analytics.data ?? []).reduce<NeighborhoodAnalytics | null>(
    (best, cur) => (cur.avg_air_quality != null && (best?.avg_air_quality ?? -1) < cur.avg_air_quality ? cur : best),
    null,
  );
  const maxTemp = (analytics.data ?? []).reduce<NeighborhoodAnalytics | null>(
    (best, cur) => (cur.avg_temperature != null && (best?.avg_temperature ?? -999) < cur.avg_temperature ? cur : best),
    null,
  );

  return (
    <div className="app">
      <aside className="sidebar">
        <div className="brand">
          <div className="brand-mark">TN</div>
          <div>
            <div className="brand-title">Tunis Smart City</div>
            <div className="brand-sub">IoT monitoring console</div>
          </div>
        </div>

        <nav className="nav">
          {[
            ["overview", "City overview"],
            ["monitoring", "Environmental monitoring"],
            ["geo", "Geographic analysis"],
            ["quality", "Data quality"],
            ["cluster", "Cassandra cluster"],
          ].map(([id, label]) => (
            <button
              key={id}
              className={`nav-item ${page === id ? "active" : ""}`}
              onClick={() => setPage(id as Page)}
              type="button"
            >
              <span className="nav-dot" />
              {label}
            </button>
          ))}
        </nav>

        <div className="sidebar-foot">
          <div className="foot-label">Scope</div>
          <div className="foot-value">Tunis · 5 neighborhoods</div>
          <div className="foot-small">Centre Ville, La Marsa, Ariana, Carthage, El Manar</div>
        </div>
      </aside>

      <main className="main">
        <header className="topbar">
          <div>
            <p className="eyebrow">Smart city / environmental sensors</p>
            <h1>
              {page === "overview" && "City overview"}
              {page === "monitoring" && "Environmental monitoring"}
              {page === "geo" && "Geographic analysis"}
              {page === "quality" && "Data quality & sensor health"}
              {page === "cluster" && "Cassandra cluster monitoring"}
            </h1>
          </div>
          <div className="filters">
            <label>
              <span>Date</span>
              <input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
            </label>
            <label>
              <span>Neighborhood</span>
              <select value={neighborhood} onChange={(e) => setNeighborhood(e.target.value)}>
                {NEIGHBORHOODS.map((n) => (
                  <option key={n} value={n}>{n}</option>
                ))}
              </select>
            </label>
            <label>
              <span>Sensor</span>
              <select value={sensorId} onChange={(e) => setSensorId(e.target.value)}>
                <option value="">All sensors</option>
                {sensorsForNeighborhood.map((s) => (
                  <option key={s.sensor_id} value={s.sensor_id}>{s.sensor_id}</option>
                ))}
              </select>
            </label>
          </div>
        </header>

        {page === "overview" && (
          <div className="page">
            {overview.error && <div className="error">API error: {overview.error}</div>}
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
                <div className="chart-wrap">
                  <ResponsiveContainer width="100%" height={320}>
                    <BarChart data={overview.data?.sensor_distribution ?? []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
                      <XAxis dataKey="neighborhood" tick={{ fontSize: 12 }} interval={0} angle={-10} height={50} />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#1f6f78" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
              <Panel title="Latest sensor readings" right={<span className="muted">From sensor_latest</span>}>
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>Sensor</th><th>Neighborhood</th><th>Status</th></tr></thead>
                    <tbody>
                      {(sensorsState.data ?? []).map((s) => (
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
        )}

        {page === "monitoring" && (
          <div className="page">
            {readings.error && <div className="error">API error: {readings.error}</div>}
            <Panel title="Temperature evolution" right={<span className="muted">{neighborhood} · {day}</span>}>
              <Chart data={chartData} dataKey="temperature" color="#c75d2c" unit="°C" />
            </Panel>
            <Panel title="Humidity evolution">
              <Chart data={chartData} dataKey="humidity" color="#1f6f78" unit="%" />
            </Panel>
            <Panel title="Air quality evolution">
              <Chart data={chartData} dataKey="air_quality" color="#6b7c45" unit="" />
            </Panel>
            <Panel title="Atmospheric pressure evolution">
              <Chart data={chartData} dataKey="pressure" color="#7a5c3e" unit=" hPa" />
            </Panel>
            {readings.loading && <div className="muted">Loading readings…</div>}
            {!readings.loading && chartData.length === 0 && <div className="empty">No readings for this filter. Load data for the selected day/neighborhood.</div>}
          </div>
        )}
        {page === "geo" && (
          <div className="page">
            {analytics.error && <div className="error">API error: {analytics.error}</div>}
            <div className="two-col">
              <Panel title="Sensor locations in Tunis">
                <div className="map-wrap">
                  <MapContainer center={[36.84, 10.23]} zoom={11} scrollWheelZoom={false} style={{ height: "360px", width: "100%" }}>
                    <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
                    {sensors.map((s) => (
                      <CircleMarker key={s.sensor_id} center={[s.latitude, s.longitude]} radius={7} pathOptions={{ color: "#1f6f78", fillColor: "#d97745", fillOpacity: 0.9 }}>
                        <Popup>
                          <strong>{s.sensor_id}</strong><br />{s.neighborhood}<br />{s.status}
                        </Popup>
                      </CircleMarker>
                    ))}
                  </MapContainer>
                </div>
              </Panel>
              <Panel title="Neighborhood comparison">
                <div className="stats-grid compact">
                  <StatCard label="Highest pollution (AQI)" value={maxAq?.neighborhood ?? "—"} note={maxAq?.avg_air_quality != null ? `Avg AQI ${maxAq.avg_air_quality}` : undefined} />
                  <StatCard label="Highest avg temperature" value={maxTemp?.neighborhood ?? "—"} note={maxTemp?.avg_temperature != null ? `${maxTemp.avg_temperature} °C` : undefined} />
                </div>
                <div className="chart-wrap" style={{ marginTop: 16 }}>
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={analytics.data ?? []}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
                      <XAxis dataKey="neighborhood" tick={{ fontSize: 11 }} interval={0} angle={-10} height={50} />
                      <YAxis />
                      <Tooltip />
                      <Legend />
                      <Bar dataKey="avg_temperature" fill="#c75d2c" name="Avg temp (°C)" />
                      <Bar dataKey="avg_air_quality" fill="#6b7c45" name="Avg AQI" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </Panel>
            </div>
            <Panel title="Average metrics by neighborhood">
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Neighborhood</th><th>Readings</th><th>Avg temp</th><th>Avg humidity</th><th>Avg AQI</th><th>Avg pressure</th></tr></thead>
                  <tbody>
                    {(analytics.data ?? []).map((r) => (
                      <tr key={r.neighborhood}>
                        <td>{r.neighborhood}</td>
                        <td>{r.readings}</td>
                        <td>{formatNumber(r.avg_temperature, " °C")}</td>
                        <td>{formatNumber(r.avg_humidity, " %")}</td>
                        <td>{formatNumber(r.avg_air_quality)}</td>
                        <td>{formatNumber(r.avg_pressure, " hPa")}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </Panel>
          </div>
        )}

        {page === "quality" && (
          <div className="page">
            {quality.error && <div className="error">API error: {quality.error}</div>}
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
                <div className="table-wrap">
                  <table>
                    <thead><tr><th>Started</th><th>Source</th><th>Raw</th><th>Cleaned</th><th>Dupes</th><th>Invalid</th></tr></thead>
                    <tbody>
                      {(quality.data ?? []).map((r) => (
                        <tr key={r.run_id}>
                          <td>{r.started_at ? new Date(r.started_at).toLocaleString() : "—"}</td>
                          <td className="truncate">{r.source ?? "—"}</td>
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
        )}

        {page === "cluster" && (
          <div className="page">
            {cluster.error && <div className="error">API error: {cluster.error}</div>}
            <div className="stats-grid">
              <StatCard label="Cluster" value={cluster.data?.cluster_name ?? "—"} />
              <StatCard label="Nodes" value={formatNumber(cluster.data?.node_count)} />
              <StatCard label="Records stored" value={formatNumber(cluster.data?.record_count)} note="From cleaning run inserts" />
              <StatCard label="Replication factor" value={formatNumber(cluster.data?.replication?.replication_factor as unknown as number) || String(cluster.data?.replication?.replication_factor ?? "—")} note={cluster.data?.replication?.class ?? ""} />
            </div>
            <Panel title="Node status" right={<span className="muted">Live cluster metadata</span>}>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Address</th><th>Type</th><th>Datacenter</th><th>Rack</th><th>Status</th><th>Version</th></tr></thead>
                  <tbody>
                    {(cluster.data?.nodes ?? []).map((n) => (
                      <tr key={`${n.address}-${n.type}`}>
                        <td>{n.address}</td>
                        <td>{n.type}</td>
                        <td>{n.data_center}</td>
                        <td>{n.rack}</td>
                        <td><span className={`pill ${n.status === "UP" ? "ok" : "bad"}`}>{n.status}</span></td>
                        <td>{n.release_version}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {cluster.data?.note && <p className="muted note">{cluster.data.note}</p>}
            </Panel>
            <Panel title="Scaling demo notes">
              <div className="note-block">
                <p>This page is backed by the API cluster endpoint. Phase 6 will extend it with multi-node status, storage per node, read/write timing, and a node failure/recovery demonstration.</p>
                <p className="muted">For the single-node phase, expect one local node and replication factor 1.</p>
              </div>
            </Panel>
          </div>
        )}
      </main>
    </div>
  );
}

type ChartPoint = { time: string; [key: string]: string | number };

function Chart({ data, dataKey, color, unit }: { data: ChartPoint[]; dataKey: keyof Reading; color: string; unit: string }) {
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
          <XAxis dataKey="time" minTickGap={24} />
          <YAxis />
          <Tooltip formatter={(value) => `${String(value ?? "")}${unit}`} />
          <Legend />
          <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2} dot={false} name={dataKey.replace("_", " ")} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
