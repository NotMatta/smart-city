import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import Layout from "./layout/Layout";
import OverviewPage from "./pages/OverviewPage";
import MonitoringPage from "./pages/MonitoringPage";
import GeographicPage from "./pages/GeographicPage";
import QualityPage from "./pages/QualityPage";
import ClusterPage from "./pages/ClusterPage";
import "./App.css";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route element={<Layout />}>
          <Route path="/" element={<OverviewPage />} />
          <Route path="/monitoring" element={<MonitoringPage />} />
          <Route path="/geographic" element={<GeographicPage />} />
          <Route path="/quality" element={<QualityPage />} />
          <Route path="/cluster" element={<ClusterPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}
