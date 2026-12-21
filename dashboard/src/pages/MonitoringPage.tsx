import { useEffect, useMemo, useState } from "react";
import {
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { api } from "../api";
import { ErrorBox, Panel, shortTime } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import type { Reading, Sensor } from "../types";

const NEIGHBORHOODS = ["Centre Ville", "La Marsa", "Ariana", "Carthage", "El Manar"];
const today = "2026-12-21"; // demo dataset default

type ChartPoint = { time: string; [key: string]: string | number };

function MetricChart({ data, dataKey, color, unit }: { data: ChartPoint[]; dataKey: keyof Reading; color: string; unit: string }) {
  return (
    <div className="chart-wrap">
      <ResponsiveContainer width="100%" height={280}>
        <LineChart data={data} margin={{ top: 10, right: 20, left: 0, bottom: 0 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#d9e2e1" />
          <XAxis dataKey="time" minTickGap={24} />
          <YAxis />
          <Tooltip formatter={(value) => `${String(value ?? "")}${unit}`} />
          <Legend />
          <Line type="monotone" dataKey={dataKey} stroke={color} strokeWidth={2} dot={false} name={String(dataKey).replace("_", " ")} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}

export default function MonitoringPage() {
  const [day, setDay] = useState(today);
  const [neighborhood, setNeighborhood] = useState<string>(NEIGHBORHOODS[0]);
  const [sensorId, setSensorId] = useState<string>("");

  const sensorsState = useAsync<Sensor[]>(async () => (await api.sensors()).items, []);
  const sensors = sensorsState.data ?? [];
  const sensorsForNeighborhood = useMemo(() => sensors.filter((s) => s.neighborhood === neighborhood), [sensors, neighborhood]);

  useEffect(() => {
    if (sensorId && !sensorsForNeighborhood.some((s) => s.sensor_id === sensorId)) {
      setSensorId("");
    }
  }, [sensorId, sensorsForNeighborhood]);

  const readings = useAsync<Reading[]>(
    async () => (await api.readings({ neighborhood, day, sensor_id: sensorId || undefined })).items,
    [neighborhood, day, sensorId],
  );

  const chartData = useMemo(
    () => (readings.data ?? []).map((r) => ({ ...r, time: shortTime(r.timestamp) })),
    [readings.data],
  );

  return (
    <div className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Smart city / environmental sensors</p>
          <h1>Environmental monitoring</h1>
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

      {readings.error && <ErrorBox message={readings.error} />}

      <Panel title="Temperature evolution" right={<span className="muted">{neighborhood} · {day}</span>}>
        <MetricChart data={chartData} dataKey="temperature" color="#c75d2c" unit=" °C" />
      </Panel>
      <Panel title="Humidity evolution">
        <MetricChart data={chartData} dataKey="humidity" color="#1f6f78" unit=" %" />
      </Panel>
      <Panel title="Air quality evolution">
        <MetricChart data={chartData} dataKey="air_quality" color="#6b7c45" unit="" />
      </Panel>
      <Panel title="Atmospheric pressure evolution">
        <MetricChart data={chartData} dataKey="pressure" color="#7a5c3e" unit=" hPa" />
      </Panel>

      {readings.loading && <div className="muted">Loading readings…</div>}
      {!readings.loading && !readings.error && chartData.length === 0 && (
        <div className="empty">No readings for this filter. Load data for the selected day/neighborhood.</div>
      )}
    </div>
  );
}
