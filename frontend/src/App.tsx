import { lazy, Suspense } from "react";
import { Route, Routes } from "react-router-dom";
import { Layout } from "./components/Layout";
import { AIMissedAttacksPage } from "./pages/AIMissedAttacks";
import { AlertDetailPage } from "./pages/AlertDetailPage";
import { AlertsPage } from "./pages/AlertsPage";
import { LogsPage } from "./pages/LogsPage";
import { ModelSummaryPage } from "./pages/ModelSummaryPage";
import { SampleDataPage } from "./pages/SampleDataPage";
import { TimelinePage } from "./pages/TimelinePage";

const DashboardPage = lazy(() => import("./pages/DashboardPage").then(({ DashboardPage }) => ({ default: DashboardPage })));

export default function App() {
  return (
    <Layout>
      <Suspense fallback={<p role="status">Loading dashboard…</p>}>
        <Routes>
          <Route path="/" element={<DashboardPage />} />
          <Route path="/logs" element={<LogsPage />} />
          <Route path="/alerts" element={<AlertsPage />} />
          <Route path="/alerts/:alertId" element={<AlertDetailPage />} />
          <Route path="/ai-missed-attacks" element={<AIMissedAttacksPage />} />
          <Route path="/timeline" element={<TimelinePage />} />
          <Route path="/model-summary" element={<ModelSummaryPage />} />
          <Route path="/sample-data" element={<SampleDataPage />} />
          <Route path="*" element={<p>Page not found.</p>} />
        </Routes>
      </Suspense>
    </Layout>
  );
}
