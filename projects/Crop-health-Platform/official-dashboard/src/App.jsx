import React from "react";
import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import DashboardLayout from "./routes/DashboardLayout";
import OverviewPage from "./routes/OverviewPage";
import SurveillanceMapPage from "./routes/SurveillanceMapPage";
import AlertsPage from "./routes/AlertsPage";
import ValidationQueuePage from "./routes/ValidationQueuePage";
import ObservationsPage from "./routes/ObservationsPage";
import FieldsPage from "./routes/FieldsPage";
import AnalyticsPage from "./routes/AnalyticsPage";
import { Toaster } from "./components/ui/sonner";
import "./styles.css";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/dashboard" replace />} />
        <Route path="/dashboard" element={<DashboardLayout />}>
          <Route index element={<OverviewPage />} />
          <Route path="map" element={<SurveillanceMapPage />} />
          <Route path="alerts" element={<AlertsPage />} />
          <Route path="validation" element={<ValidationQueuePage />} />
          <Route path="observations" element={<ObservationsPage />} />
          <Route path="fields" element={<FieldsPage />} />
          <Route path="analytics" element={<AnalyticsPage />} />
        </Route>
        {/* Shorthand alias routes */}
        <Route path="/map" element={<Navigate to="/dashboard/map" replace />} />
        <Route path="/alerts" element={<Navigate to="/dashboard/alerts" replace />} />
        <Route path="/validation" element={<Navigate to="/dashboard/validation" replace />} />
        <Route path="/observations" element={<Navigate to="/dashboard/observations" replace />} />
        <Route path="/fields" element={<Navigate to="/dashboard/fields" replace />} />
        <Route path="/analytics" element={<Navigate to="/dashboard/analytics" replace />} />
        <Route path="*" element={<Navigate to="/dashboard" replace />} />
      </Routes>
      <Toaster position="top-right" />
    </BrowserRouter>
  );
}
