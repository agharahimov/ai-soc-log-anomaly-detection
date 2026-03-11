import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AIMissedAttacksPage } from "./pages/AIMissedAttacks";
import { AlertDetailPage } from "./pages/AlertDetailPage";
import { AlertsPage } from "./pages/AlertsPage";
import { DashboardPage } from "./pages/DashboardPage";
import { LogsPage } from "./pages/LogsPage";
import { ModelSummaryPage } from "./pages/ModelSummaryPage";
import { SampleDataPage } from "./pages/SampleDataPage";
import { TimelinePage } from "./pages/TimelinePage";

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<DashboardPage />} />
        <Route path="/logs" element={<LogsPage />} />
        <Route path="/alerts" element={<AlertsPage />} />
        <Route path="/alerts/:alertId" element={<AlertDetailPage />} />
        <Route path="/ai-missed-attacks" element={<AIMissedAttacksPage />} />
        <Route path="/timeline" element={<TimelinePage />} />
        <Route path="/model-summary" element={<ModelSummaryPage />} />
        <Route path="/sample-data" element={<SampleDataPage />} />
      </Routes>
    </Layout>
  );
}
