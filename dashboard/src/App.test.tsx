import { render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

const overview = {
  city: "Tunis",
  total_sensors: 15,
  active_sensors: 15,
  inactive_sensors: 0,
  active_within_minutes: 60,
  reference_time: "2026-12-21T10:00:00Z",
  total_measurements: 120,
  total_raw_measurements: 130,
  average_temperature: 25.4,
  average_humidity: 60.2,
  average_air_quality: 42,
  sensor_distribution: [
    { neighborhood: "Centre Ville", count: 3 },
    { neighborhood: "La Marsa", count: 3 },
    { neighborhood: "Ariana", count: 3 },
    { neighborhood: "Carthage", count: 3 },
    { neighborhood: "El Manar", count: 3 },
  ],
};

const sensors = {
  items: [
    { city: "Tunis", neighborhood: "Centre Ville", sensor_id: "CV-001", latitude: 36.8008, longitude: 10.18, status: "active" },
    { city: "Tunis", neighborhood: "La Marsa", sensor_id: "LM-001", latitude: 36.8782, longitude: 10.3247, status: "active" },
  ],
};

function mockFetch() {
  return vi.fn(async (input: RequestInfo | URL) => {
    const url = String(input);
    const body = (() => {
      if (url.includes("/stats/overview")) return overview;
      if (url.includes("/sensors")) return sensors;
      if (url.includes("/readings")) return { items: [] };
      if (url.includes("/analytics/neighborhoods")) return { items: [] };
      if (url.includes("/quality/runs")) return { items: [] };
      if (url.includes("/cluster/status")) return {
        cluster_name: "SmartCityCluster",
        node_count: 1,
        nodes: [{ address: "127.0.0.1", data_center: "dc1", rack: "rack1", release_version: "4.1.5", status: "UP", type: "local" }],
        replication: { class: "SimpleStrategy", replication_factor: "1" },
        record_count: 120,
      };
      return {};
    })();
    return {
      ok: true,
      json: async () => body,
      text: async () => JSON.stringify(body),
    } as Response;
  });
}

describe("App", () => {
  beforeEach(() => {
    window.history.pushState({}, "", "/");
    vi.stubGlobal("fetch", mockFetch());
  });

  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("renders the overview dashboard", async () => {
    render(<App />);
    expect((await screen.findAllByText("City overview")).length).toBeGreaterThan(0);
    expect(await screen.findByText("Total sensors")).toBeInTheDocument();
    expect(await screen.findByText("Measurements collected")).toBeInTheDocument();
  });
});
