import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Legend, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { CircleMarker, MapContainer, Popup, TileLayer } from "react-leaflet";
import { api } from "../api";
import { ErrorBox, Panel, StatCard, formatNumber } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import type { NeighborhoodAnalytics, Sensor } from "../types";

const today = "2026-12-21"; // demo dataset default

export default function GeographicPage() {
  const [day, setDay] = useState(today);
  const sensors = useAsync<Sensor[]>(async () => (await api.sensors()).items, []);
  const analytics = useAsync<NeighborhoodAnalytics[]>(async () => (await api.neighborhoodAnalytics(day)).items, [day]);

  const rows = analytics.data ?? [];
  const maxAq = rows.reduce<NeighborhoodAnalytics | null>(
    (best, cur) => (cur.avg_air_quality != null && (best?.avg_air_quality ?? -1) < cur.avg_air_quality ? cur : best),
    null,
  );
  const maxTemp = rows.reduce<NeighborhoodAnalytics | null>(
    (best, cur) => (cur.avg_temperature != null && (best?.avg_temperature ?? -999) < cur.avg_temperature ? cur : best),
    null,
  );

  const chartData = useMemo(() => rows.map((r) => ({ ...r, neighborhood: r.neighborhood })), [rows]);

  return (
    <div className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Smart city / environmental sensors</p>
          <h1>Geographic analysis</h1>
        </div>
        <div className="filters">
          <label>
            <span>Date</span>
            <input type="date" value={day} onChange={(e) => setDay(e.target.value)} />
          </label>
        </div>
      </header>

      {analytics.error && <ErrorBox message={analytics.error} />}
      {sensors.error && <ErrorBox message={sensors.error} />}

      <div className="two-col">
        <Panel title="Sensor locations in Tunis">
          <div className="map-wrap">
            <MapContainer center={[36.84, 10.23]} zoom={11} scrollWheelZoom={false} style={{ height: "360px", width: "100%" }}>
              <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
              {(sensors.data ?? []).map((s) => (
                <CircleMarker key={s.sensor_id} center={[s.latitude, s.longitude]} radius={7} pathOptions={{ color: "#1f6f78", fillColor: "#d97745", fillOpacity: 0.9 }}>
                  <Popup>
                    <strong>{s.sensor_id}</strong><br />{s.neighborhood}<br />{s.status}
                  </Popup>
                </CircleMarker>
              ))}
            </MapContainer>
          </div>
        </Panel>

        <Panel title="Neighborhood comparison" right={<span className="muted">{day}</span>}>
          <div className="stats-grid compact">
            <StatCard label="Highest pollution (AQI)" value={maxAq?.neighborhood ?? "—"} note={maxAq?.avg_air_quality != null ? `Avg AQI ${maxAq.avg_air_quality}` : undefined} />
            <StatCard label="Highest avg temperature" value={maxTemp?.neighborhood ?? "—"} note={maxTemp?.avg_temperature != null ? `${maxTemp.avg_temperature} °C` : undefined} />
          </div>
          <div className="chart-wrap" style={{ marginTop: 16 }}>
            <ResponsiveContainer width="100%" height={260}>
              <BarChart data={chartData} margin={{ top: 10, right: 10, left: 0, bottom: 20 }}>
                <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
                <XAxis dataKey="neighborhood" tick={{ fontSize: 11 }} interval={0} angle={-15} textAnchor="end" height={60} />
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
        <div className="table-wrap scroll">
          <table>
            <thead><tr><th>Neighborhood</th><th>Readings</th><th>Avg temp</th><th>Avg humidity</th><th>Avg AQI</th><th>Avg pressure</th></tr></thead>
            <tbody>
              {rows.map((r) => (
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
          {!analytics.loading && !analytics.error && rows.length === 0 && (
            <div className="empty">No analytics for this date. Load data for the selected day.</div>
          )}
        </div>
      </Panel>
    </div>
  );
}
