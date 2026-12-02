import { QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Route, Routes } from "react-router-dom";

import { DashboardLayout } from "@/layouts/DashboardLayout";
import { queryClient } from "@/lib/queryClient";
import { ArrangementsPage } from "@/pages/ArrangementsPage";
import { BlocksRoomsPage } from "@/pages/BlocksRoomsPage";
import { DashboardPage } from "@/pages/DashboardPage";
import { ElectiveSeatingPage } from "@/pages/ElectiveSeatingPage";
import { ExaminationsPage } from "@/pages/ExaminationsPage";
import { NotFoundPage } from "@/pages/NotFoundPage";
import { RegularSeatingPage } from "@/pages/RegularSeatingPage";
import { ReportsPage } from "@/pages/ReportsPage";
import { SettingsPage } from "@/pages/SettingsPage";
import { StudentsPage } from "@/pages/StudentsPage";

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<DashboardPage />} />
            <Route path="/students" element={<StudentsPage />} />
            <Route path="/blocks-rooms" element={<BlocksRoomsPage />} />
            <Route path="/examinations" element={<ExaminationsPage />} />
            <Route path="/regular-seating" element={<RegularSeatingPage />} />
            <Route path="/elective-seating" element={<ElectiveSeatingPage />} />
            <Route path="/arrangements" element={<ArrangementsPage />} />
            <Route path="/reports" element={<ReportsPage />} />
            <Route path="/settings" element={<SettingsPage />} />
            <Route path="*" element={<NotFoundPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}

export default App;
