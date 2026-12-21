import { api } from "../api";
import { ErrorBox, Panel, StatCard, formatNumber } from "../components/ui";
import { useAsync } from "../hooks/useAsync";
import type { ClusterStatus } from "../types";

export default function ClusterPage() {
  const cluster = useAsync<ClusterStatus>(() => api.clusterStatus(), []);

  return (
    <div className="page">
      <header className="topbar">
        <div>
          <p className="eyebrow">Smart city / environmental sensors</p>
          <h1>Cassandra cluster monitoring</h1>
        </div>
      </header>

      {cluster.error && <ErrorBox message={cluster.error} />}
      <div className="stats-grid">
        <StatCard label="Cluster" value={cluster.data?.cluster_name ?? "—"} />
        <StatCard label="Nodes" value={formatNumber(cluster.data?.node_count)} />
        <StatCard label="Records stored" value={formatNumber(cluster.data?.record_count)} note="From cleaning run inserts" />
        <StatCard label="Replication factor" value={String(cluster.data?.replication?.replication_factor ?? "—")} note={cluster.data?.replication?.class ?? ""} />
      </div>

      <Panel title="Node status" right={<span className="muted">Live cluster metadata</span>}>
        <div className="table-wrap scroll">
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
  );
}
