export type Sensor = {
  city: string;
  neighborhood: string;
  sensor_id: string;
  latitude: number;
  longitude: number;
  status: string;
};

export type Overview = {
  city: string;
  total_sensors: number;
  active_sensors: number;
  inactive_sensors: number;
  active_within_minutes: number;
  reference_time: string | null;
  total_measurements: number;
  total_raw_measurements: number;
  average_temperature: number | null;
  average_humidity: number | null;
  average_air_quality: number | null;
  sensor_distribution: { neighborhood: string; count: number }[];
};

export type Reading = {
  city: string;
  neighborhood: string;
  day: string;
  timestamp: string;
  sensor_id: string;
  temperature: number;
  humidity: number;
  air_quality: number;
  pressure: number;
};

export type NeighborhoodAnalytics = {
  neighborhood: string;
  readings: number;
  avg_temperature: number | null;
  avg_humidity: number | null;
  avg_air_quality: number | null;
  avg_pressure: number | null;
};

export type CleaningRun = {
  run_id: string;
  started_at: string | null;
  finished_at: string | null;
  source: string | null;
  raw_count: number;
  cleaned_count: number;
  inserted_count: number;
  duplicate_count: number;
  missing_count: number;
  invalid_count: number;
  anomaly_count: number;
  notes: string | null;
};

export type ClusterStatus = {
  cluster_name: string;
  node_count: number;
  nodes: {
    address: string;
    data_center: string;
    rack: string;
    release_version: string;
    status: string;
    type: string;
  }[];
  replication: Record<string, string>;
  record_count: number;
  note?: string;
};
